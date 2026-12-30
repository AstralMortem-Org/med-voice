from datetime import datetime
from functools import lru_cache
from types import TracebackType
from typing import Any, Self

from sqlalchemy import Column, DateTime, Select, func, select
from sqlalchemy.exc import DBAPIError, IntegrityError, InternalError, OperationalError, ProgrammingError
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine
from sqlalchemy.orm import registry

from shared.application.exceptions import ApplicationError, Conflict
from shared.application.uow import IUnitOfWork
from shared.domain.pagination import Page, PageParams
from shared.infrastructure.config import get_config

mapper_registry = registry()


def timestamps() -> tuple[Column, Column]:
    # Local time of the server, like examination_date; the database may run in another timezone.
    return (
        Column("created_at", DateTime, default=datetime.now, server_default=func.now(), nullable=False),
        Column(
            "updated_at",
            DateTime,
            default=datetime.now,
            server_default=func.now(),
            onupdate=datetime.now,
            nullable=False,
        ),
    )


@lru_cache
def get_engine() -> AsyncEngine:
    config = get_config()
    return create_async_engine(
        config.DATABASE_URL,
        echo=config.DEBUG,
        hide_parameters=not config.DEBUG,  # errors end up in logs, and the values are patient data
        pool_pre_ping=True,
    )


class SAUnitOfWork(IUnitOfWork):
    """One transaction. Tables without a schema belong to `schema`, the clinic's own part of the database."""

    def __init__(self, engine: AsyncEngine, schema: str | None = None):
        if schema:
            # In every statement, not in the connection's search_path, so a pooled connection cannot
            # carry one clinic into another clinic's request.
            engine = engine.execution_options(schema_translate_map={None: schema})
        self._engine = engine
        self.session: AsyncSession

    async def __aenter__(self) -> Self:
        self.session = AsyncSession(self._engine, autoflush=False, expire_on_commit=False)
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        await self.session.close()  # rolls back whatever was not committed
        if isinstance(exc_val, IntegrityError):
            raise Conflict(msg="The data already exists or other records depend on it") from exc_val
        # What is left are values the column cannot hold, for example a phone number that is too long.
        if isinstance(exc_val, DBAPIError) and not isinstance(
            exc_val, (ProgrammingError, OperationalError, InternalError)
        ):
            raise ApplicationError(msg="Invalid value") from exc_val

    async def commit(self) -> None:
        await self.session.commit()


class SARepository[E, ID]:
    entity: type[E]
    options: tuple[Any, ...] = ()  # what get() loads in addition to list()

    def __init__(self, session: AsyncSession):
        self._session = session

    async def get(self, id: ID) -> E | None:
        return await self._session.get(self.entity, id, options=self.options, populate_existing=True)

    async def add(self, entity: E) -> None:
        self._session.add(entity)
        await self._session.flush()  # assigns database-generated ids

    async def delete(self, entity: E) -> None:
        await self._session.delete(entity)

    async def paginate(self, stmt: Select, params: PageParams) -> Page[E]:
        total = await self._session.scalar(select(func.count()).select_from(stmt.order_by(None).subquery()))
        rows = await self._session.scalars(stmt.limit(params.size).offset((params.page - 1) * params.size))
        return Page(items=list(rows.unique()), total=total or 0, page=params.page, size=params.size)
