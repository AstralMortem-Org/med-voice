from enum import StrEnum

from fastapi import status

from tenants.application.exceptions import TenantErrorCode

ERROR_STATUS: dict[StrEnum, int] = {
    TenantErrorCode.TENANT_NOT_FOUND: status.HTTP_404_NOT_FOUND,
    TenantErrorCode.TENANT_SUSPENDED: status.HTTP_403_FORBIDDEN,
    TenantErrorCode.OPERATOR_UNAUTHORIZED: status.HTTP_401_UNAUTHORIZED,
}
