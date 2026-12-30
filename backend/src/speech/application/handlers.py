from collections.abc import AsyncIterator
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from shared.application.messages import Command, CommandHandler, Query, QueryHandler
from speech.application.exceptions import ModelLoading, ModelNotFound
from speech.application.ports import ISpeechEngine, ISummarizer, IUsage, SpeechModel, UsageRow
from tenants.application.ports import ITenantUnitOfWork
from tenants.domain.entities import Tenant

CLOUD = "cloud"


@dataclass(slots=True, frozen=True)
class SpeechStatus:
    active: str | None
    pending: str | None
    error: str | None
    is_cloud: bool


@dataclass(slots=True, frozen=True)
class GetStatusQuery(Query):
    tenant: Tenant


class GetStatusQueryHandler(QueryHandler[GetStatusQuery, SpeechStatus]):
    def __init__(self, engine: ISpeechEngine):
        self._engine = engine

    async def handle(self, query: GetStatusQuery) -> SpeechStatus:
        tenant = query.tenant
        # The server may have stopped offering the model since it was chosen.
        active = tenant.asr_model if self._engine.offers(tenant.asr_model) else None
        return SpeechStatus(
            active=active,
            pending=self._engine.pending(tenant.tenant_id),
            error=self._engine.error(tenant.tenant_id),
            is_cloud=active == CLOUD,
        )


@dataclass(slots=True, frozen=True)
class ListModelsQuery(Query):
    pass


class ListModelsQueryHandler(QueryHandler[ListModelsQuery, list[SpeechModel]]):
    def __init__(self, engine: ISpeechEngine):
        self._engine = engine

    async def handle(self, query: ListModelsQuery) -> list[SpeechModel]:
        return await self._engine.models()


@dataclass(slots=True, frozen=True)
class SelectModelCommand(Command):
    tenant: Tenant
    name: str


class SelectModelCommandHandler(CommandHandler[SelectModelCommand, None]):
    """The clinic keeps its old model until the new one is ready."""

    def __init__(self, uow: ITenantUnitOfWork, engine: ISpeechEngine):
        self._uow = uow
        self._engine = engine

    async def handle(self, cmd: SelectModelCommand) -> None:
        if not self._engine.offers(cmd.name):
            raise ModelNotFound({"name": cmd.name}, msg=f"Модель {cmd.name} недоступна")
        if self._engine.pending(cmd.tenant.tenant_id):
            raise ModelLoading(msg="Інша модель ще завантажується")
        self._engine.prepare(cmd.tenant.tenant_id, cmd.name, lambda: self._save(cmd))

    async def _save(self, cmd: SelectModelCommand) -> None:
        async with self._uow:
            tenant = await self._uow.tenants.get(cmd.tenant.tenant_id)
            if tenant is not None:
                tenant.asr_model = cmd.name
                await self._uow.commit()


@dataclass(slots=True, frozen=True)
class SummarizeQuery(Query):
    text: str


class SummarizeQueryHandler(QueryHandler[SummarizeQuery, AsyncIterator[str]]):
    def __init__(self, summarizer: ISummarizer):
        self._summarizer = summarizer

    async def handle(self, query: SummarizeQuery) -> AsyncIterator[str]:
        parts = self._summarizer.summarize(query.text)
        # Wait for the first part, so that errors still get a proper status code.
        first = await anext(parts, "")

        async def body() -> AsyncIterator[str]:
            yield first
            async for part in parts:
                yield part

        return body()


@dataclass(slots=True, frozen=True)
class GetUsageQuery(Query):
    days: int


class GetUsageQueryHandler(QueryHandler[GetUsageQuery, list[UsageRow]]):
    def __init__(self, usage: IUsage):
        self._usage = usage

    async def handle(self, query: GetUsageQuery) -> list[UsageRow]:
        if not self._usage.is_enabled:
            return []
        return await self._usage.report(datetime.now(UTC) - timedelta(days=query.days))
