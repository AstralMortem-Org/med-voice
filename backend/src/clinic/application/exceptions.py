from enum import StrEnum, auto

from shared.application.exceptions import ApplicationError, NotFound, Unauthorized


class ClinicErrorCode(StrEnum):
    ITEM_NOT_FOUND = auto()
    INVALID_CREDENTIALS = auto()
    INVALID_TOKEN = auto()
    UNKNOWN_PERMISSION = auto()
    INVALID_FILE_PATH = auto()


class ItemNotFound(NotFound):
    code: StrEnum = ClinicErrorCode.ITEM_NOT_FOUND


class InvalidCredentials(Unauthorized):
    code: StrEnum = ClinicErrorCode.INVALID_CREDENTIALS


class InvalidToken(Unauthorized):
    code: StrEnum = ClinicErrorCode.INVALID_TOKEN


class UnknownPermission(ApplicationError):
    code: StrEnum = ClinicErrorCode.UNKNOWN_PERMISSION


class InvalidFilePath(ApplicationError):
    code: StrEnum = ClinicErrorCode.INVALID_FILE_PATH
