from enum import StrEnum

from fastapi import status

from speech.application.exceptions import SpeechErrorCode

ERROR_STATUS: dict[StrEnum, int] = {
    SpeechErrorCode.MODEL_NOT_FOUND: status.HTTP_404_NOT_FOUND,
    SpeechErrorCode.MODEL_LOADING: status.HTTP_400_BAD_REQUEST,
    SpeechErrorCode.MODEL_NOT_SELECTED: status.HTTP_409_CONFLICT,
}
