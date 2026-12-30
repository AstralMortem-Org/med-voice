import uuid
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import AbstractContextManager
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol


@dataclass(slots=True, frozen=True)
class SpeechModel:
    name: str
    label: str
    description: str
    size: int
    is_downloaded: bool
    progress: int | None = None


class ISpeechEngine(Protocol):
    """Shared by all clinics; each clinic chooses its own model."""

    def offers(self, name: str | None) -> bool: ...
    async def models(self) -> list[SpeechModel]: ...
    def pending(self, tenant_id: uuid.UUID) -> str | None: ...
    def error(self, tenant_id: uuid.UUID) -> str | None: ...

    def prepare(self, tenant_id: uuid.UUID, name: str, on_ready: Callable[[], Awaitable[None]]) -> None:
        """Download and load the model in the background, then call `on_ready`."""
        ...


class ISummarizer(Protocol):
    def summarize(self, text: str) -> AsyncIterator[str]: ...


@dataclass(slots=True)
class Used:
    """Filled in while the request runs."""

    input: int = 0  # tokens, for transcription seconds of audio
    output: int = 0
    cost: float = 0  # USD
    failed: bool = False


@dataclass(slots=True)
class UsageRow:
    clinic: str
    name: str
    model: str
    requests: int = 0
    failed: int = 0
    input: int = 0
    output: int = 0
    cost: float = 0


class IUsage(Protocol):
    """Requests and costs of every clinic. Never receives what patients or doctors said."""

    @property
    def is_enabled(self) -> bool: ...

    def track(self, clinic: str, name: str, model: str) -> AbstractContextManager[Used]: ...
    async def report(self, since: datetime) -> list[UsageRow]: ...
