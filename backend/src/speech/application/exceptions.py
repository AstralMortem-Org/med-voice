from enum import StrEnum, auto

from shared.application.exceptions import ApplicationError, Conflict, NotFound


class SpeechErrorCode(StrEnum):
    MODEL_NOT_FOUND = auto()
    MODEL_LOADING = auto()
    MODEL_NOT_SELECTED = auto()


class ModelNotFound(NotFound):
    code: StrEnum = SpeechErrorCode.MODEL_NOT_FOUND


class ModelLoading(ApplicationError):
    code: StrEnum = SpeechErrorCode.MODEL_LOADING


class ModelNotSelected(Conflict):
    code: StrEnum = SpeechErrorCode.MODEL_NOT_SELECTED
