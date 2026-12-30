from enum import StrEnum, auto

from shared.domain.exceptions import DomainError


class ClinicRuleCode(StrEnum):
    BUILTIN_ROLE_LOCKED = auto()
    DOCTOR_FORBIDDEN = auto()


class BuiltinRoleLocked(DomainError):
    code: StrEnum = ClinicRuleCode.BUILTIN_ROLE_LOCKED


class DoctorForbidden(DomainError):
    code: StrEnum = ClinicRuleCode.DOCTOR_FORBIDDEN
