import asyncio
from collections.abc import AsyncIterator
from pathlib import Path
from typing import Annotated

import typer
import uvicorn
from prometheus_client import start_http_server
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.pool import NullPool
from sqlalchemy.schema import CreateSchema

import clinic.infrastructure.orm  # noqa: F401
from clinic.infrastructure.hasher import PwdlibHasher
from clinic.infrastructure.media import EncryptedMediaStorage
from shared.application.exceptions import ApplicationError
from shared.domain.exceptions import DomainError
from shared.infrastructure.config import get_config
from shared.infrastructure.migrate import upgrade
from shared.infrastructure.observability import configure_errors, configure_logging
from tenants.application.handlers import AdoptClinicCommand, AdoptClinicCommandHandler
from tenants.application.operators import SaveOperatorCommand, SaveOperatorCommandHandler
from tenants.domain.entities import TenantSlug
from tenants.infrastructure.orm import SCHEMA
from tenants.infrastructure.uow import SATenantUnitOfWork

app = typer.Typer()


@app.command()
def runserver(host: str = "0.0.0.0", port: int = 8000) -> None:
    config = get_config()
    configure_errors()
    if config.METRICS_PORT:
        start_http_server(config.METRICS_PORT)
    options = {}
    if not config.DEBUG:
        configure_logging()
        options["log_config"] = None  # uvicorn would replace it with its own
    # One worker: see WhisperEngine. Only the web server can connect, so its X-Forwarded-For is trusted.
    uvicorn.run("main:app", host=host, port=port, workers=1, forwarded_allow_ips="*", **options)


async def _migrate() -> None:
    engine = create_async_engine(get_config().DATABASE_URL, poolclass=NullPool)
    async with engine.begin() as connection:
        await connection.execute(CreateSchema(SCHEMA, if_not_exists=True))
        await connection.run_sync(upgrade, "platform", SCHEMA)
    async with SATenantUnitOfWork(engine) as uow:
        tenants = await uow.tenants.list()
    for tenant in tenants:
        async with engine.begin() as connection:
            await connection.run_sync(upgrade, "clinic", tenant.schema)
        typer.echo(f"{tenant.slug}: ok")
    async with engine.connect() as connection:
        if await connection.scalar(text("SELECT to_regclass('public.doctors') IS NOT NULL")):
            typer.secho("The data of a single clinic is in the public schema, run: adopt-clinic SLUG NAME", fg="yellow")


@app.command()
def migrate() -> None:
    """Update the database of the platform and of every clinic."""
    asyncio.run(_migrate())


async def _encrypt(folder: Path) -> None:
    storage = EncryptedMediaStorage(folder, get_config().DATA_ENCRYPTION_KEY)
    for path in [path for path in folder.rglob("*") if path.is_file()]:

        async def content(data: bytes = path.read_bytes()) -> AsyncIterator[bytes]:
            yield data

        # The original is replaced only by a complete encrypted copy.
        copy = path.with_name(path.name + ".encrypting")
        await storage.save(str(path.parent.relative_to(folder)), copy.name, content())
        copy.replace(path)


@app.command()
def create_operator(
    email: str, password: Annotated[str, typer.Option(prompt=True, hide_input=True, confirmation_prompt=True)]
) -> None:
    """Give access to the admin panel, or set a new password."""
    if len(password) < 12:
        raise typer.BadParameter("The password must have at least 12 characters")
    uow = SATenantUnitOfWork(create_async_engine(get_config().DATABASE_URL, poolclass=NullPool))
    asyncio.run(SaveOperatorCommandHandler(uow, PwdlibHasher()).handle(SaveOperatorCommand(email, password)))
    typer.echo(f"Done: https://{get_config().admin_domain}")


@app.command()
def adopt_clinic(slug: str, name: str) -> None:
    """Turn the data of a single-clinic installation into the first tenant."""
    config = get_config()
    active = config.MODELS_DIR / "active"
    try:
        command = AdoptClinicCommand(TenantSlug(slug), name, active.read_text() if active.exists() else None)
        uow = SATenantUnitOfWork(create_async_engine(config.DATABASE_URL, poolclass=NullPool))
        tenant = asyncio.run(AdoptClinicCommandHandler(uow).handle(command))
    except (ApplicationError, DomainError) as e:
        typer.secho(f"Error: {e.extra.get('extra_msg') or e.code}", fg="red", err=True)
        raise typer.Exit(1) from e
    if config.MEDIA_DIR.exists():
        old = [path for path in config.MEDIA_DIR.iterdir() if not path.name.startswith("tenant_")]
        folder = config.MEDIA_DIR / tenant.schema
        folder.mkdir(exist_ok=True)
        for path in old:
            path.rename(folder / path.name)
        asyncio.run(_encrypt(folder))
    typer.echo(f"Done: https://{tenant.slug}.{config.BASE_DOMAIN}")


if __name__ == "__main__":
    app()
