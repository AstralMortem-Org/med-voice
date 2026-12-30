from enum import StrEnum, auto
from typing import Any


class DomainErrorCode(StrEnum):
    DOMAIN_ERROR = auto()
    VALIDATION_ERROR = auto()


class DomainError(Exception):
    code: StrEnum = DomainErrorCode.DOMAIN_ERROR

    def __init__(self, extra: dict[str, Any] | None = None, msg: str | None = None):
        self.extra = dict(extra or {})
        if msg is not None:
            self.extra["extra_msg"] = msg


class ValidationError(DomainError):
    code: StrEnum = DomainErrorCode.VALIDATION_ERROR
