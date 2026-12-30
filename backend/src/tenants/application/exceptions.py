from enum import StrEnum, auto

from shared.application.exceptions import Forbidden, NotFound, Unauthorized


class TenantErrorCode(StrEnum):
    TENANT_NOT_FOUND = auto()
    TENANT_SUSPENDED = auto()
    OPERATOR_UNAUTHORIZED = auto()


class TenantNotFound(NotFound):
    code: StrEnum = TenantErrorCode.TENANT_NOT_FOUND


class TenantSuspended(Forbidden):
    code: StrEnum = TenantErrorCode.TENANT_SUSPENDED


class OperatorUnauthorized(Unauthorized):
    code: StrEnum = TenantErrorCode.OPERATOR_UNAUTHORIZED
