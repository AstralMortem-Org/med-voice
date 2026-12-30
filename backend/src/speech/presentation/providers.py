from functools import lru_cache
from typing import Annotated

from fastapi import Depends

from shared.infrastructure.config import get_config
from speech.application.ports import ISummarizer, IUsage
from speech.infrastructure.langfuse_usage import LangfuseUsage
from speech.infrastructure.ollama import OllamaSummarizer
from speech.infrastructure.whisper import WhisperEngine
from tenants.presentation.security import TenantDep, get_tenant_uow


@lru_cache
def get_engine() -> WhisperEngine:
    return WhisperEngine(get_config())


@lru_cache
def get_usage() -> IUsage:
    return LangfuseUsage(get_config())


UsageDep = Annotated[IUsage, Depends(get_usage)]


async def get_summarizer(tenant: TenantDep, usage: UsageDep) -> ISummarizer:
    return OllamaSummarizer(get_config(), usage, tenant.slug)


EngineDep = Annotated[WhisperEngine, Depends(get_engine)]
SummarizerDep = Annotated[ISummarizer, Depends(get_summarizer)]


async def warm_up() -> None:
    async with await get_tenant_uow() as uow:
        tenants = await uow.tenants.list()
    get_engine().warm_up({tenant.asr_model for tenant in tenants if tenant.asr_model and tenant.is_active})
