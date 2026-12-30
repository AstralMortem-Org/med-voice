from typing import Literal

from pydantic import Field

from shared.presentation.schemas import Schema


class AsrModelRead(Schema):
    name: str
    label: str
    description: str
    size: int
    is_downloaded: bool
    progress: int | None = None


class AsrStatus(Schema):
    active: str | None
    pending: str | None
    error: str | None
    is_cloud: bool


class UsageRead(Schema):
    clinic: str
    name: str
    model: str
    requests: int
    failed: int
    input: int
    output: int
    cost: float


class UsageReport(Schema):
    is_enabled: bool
    items: list[UsageRead]


class AsrSelect(Schema):
    name: str


class StreamStart(Schema):
    token: str
    language: Literal["uk", "en"] = "uk"


class SummaryCreate(Schema):
    text: str = Field(min_length=1, max_length=60_000)
