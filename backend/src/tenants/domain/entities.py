import re
import uuid
from dataclasses import dataclass, field

from shared.domain.exceptions import ValidationError
from shared.domain.value_objects import DefaultVO

RESERVED = frozenset(
    "admin api app assets auth billing blog cdn dev docs ftp help mail media ns1 ns2 public smtp staging static "
    "status support test www".split()
)


@dataclass(slots=True, frozen=True)
class TenantSlug(DefaultVO[str]):
    """The clinic's subdomain."""

    def validate(self) -> None:
        if not re.fullmatch(r"[a-z0-9]([a-z0-9-]{1,38}[a-z0-9])", self.value):
            raise ValidationError(
                {"slug": self.value},
                msg="Адреса: 3–40 латинських літер, цифр або дефісів, без дефіса на початку й у кінці",
            )
        if self.value in RESERVED:
            raise ValidationError({"slug": self.value}, msg="Ця адреса зарезервована")


@dataclass(eq=False, kw_only=True)
class Tenant:
    tenant_id: uuid.UUID = field(default_factory=uuid.uuid4)
    slug: str
    name: str
    asr_model: str | None = None
    is_active: bool = True

    @property
    def schema(self) -> str:
        """The clinic's own part of the database and of the media folder."""
        return f"tenant_{self.slug}"


@dataclass(eq=False, kw_only=True)
class Operator:
    """Runs the platform. Not a user of any clinic."""

    operator_id: uuid.UUID = field(default_factory=uuid.uuid4)
    email: str
    hashed_password: str
