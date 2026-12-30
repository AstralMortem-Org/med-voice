from enum import StrEnum, auto
from typing import Any


class ApplicationErrorCode(StrEnum):
    APPLICATION_ERROR = auto()
    NOT_FOUND = auto()
    FORBIDDEN = auto()
    CONFLICT = auto()
    UNAUTHORIZED = auto()
    TOO_MANY_REQUESTS = auto()
    UNAVAILABLE = auto()


class ApplicationError(Exception):
    code: StrEnum = ApplicationErrorCode.APPLICATION_ERROR

    def __init__(self, extra: dict[str, Any] | None = None, msg: str | None = None):
        self.extra = dict(extra or {})
        if msg is not None:
            self.extra["extra_msg"] = msg


class NotFound(ApplicationError):
    code: StrEnum = ApplicationErrorCode.NOT_FOUND


class Forbidden(ApplicationError):
    code: StrEnum = ApplicationErrorCode.FORBIDDEN


class Conflict(ApplicationError):
    code: StrEnum = ApplicationErrorCode.CONFLICT


class Unauthorized(ApplicationError):
    code: StrEnum = ApplicationErrorCode.UNAUTHORIZED


class TooManyRequests(ApplicationError):
    code: StrEnum = ApplicationErrorCode.TOO_MANY_REQUESTS


class Unavailable(ApplicationError):
    """An external service (cloud speech recognition, Ollama) failed."""

    code: StrEnum = ApplicationErrorCode.UNAVAILABLE
