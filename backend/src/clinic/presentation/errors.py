from enum import StrEnum

from fastapi import status

from clinic.application.exceptions import ClinicErrorCode
from clinic.domain.exceptions import ClinicRuleCode

ERROR_STATUS: dict[StrEnum, int] = {
    ClinicErrorCode.ITEM_NOT_FOUND: status.HTTP_404_NOT_FOUND,
    ClinicErrorCode.INVALID_CREDENTIALS: status.HTTP_401_UNAUTHORIZED,
    ClinicErrorCode.INVALID_TOKEN: status.HTTP_401_UNAUTHORIZED,
    ClinicErrorCode.UNKNOWN_PERMISSION: status.HTTP_400_BAD_REQUEST,
    ClinicErrorCode.INVALID_FILE_PATH: status.HTTP_400_BAD_REQUEST,
    ClinicRuleCode.BUILTIN_ROLE_LOCKED: status.HTTP_403_FORBIDDEN,
    ClinicRuleCode.DOCTOR_FORBIDDEN: status.HTTP_403_FORBIDDEN,
}
