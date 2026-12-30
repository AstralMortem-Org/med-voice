# Domain tests — entities, value objects, DTOs

The innermost ring has no I/O, so its tests are the simplest: **plain `def`,
construct and assert, no fakes.** Cover every method and every invariant. Live in
`tests/<module>/domain/` (one file per source file: `test_entities.py`,
`test_value_objects.py`, `test_ids.py`), and `tests/shared/domain/` for the
kernel types (`test_pagination.py`, `test_storage.py`).

## Value objects — normalization and the raise path

VOs extend `DefaultVO[T]`/`ValueObject` (`shared/domain/value_objects.py`);
`__post_init__` calls `validate()` and **re-wraps any `ValueError`/`TypeError`
into `shared.domain.exceptions.ValidationError`**. So a test asserts on
`ValidationError`, not the raw `ValueError` the `validate()` body raises. Cover
normalization, equality after normalization, and a parametrized table of invalid
inputs (`tests/users/domain/test_value_objects.py`):

```python
import pytest

from shared.domain.exceptions import ValidationError
from users.domain.value_objects import Email, HashedPassword


class TestEmail:
    def test_normalizes_case_and_surrounding_whitespace(self):
        email = Email("  User@Example.COM  ")

        assert email.value == "user@example.com"

    def test_equal_after_normalization(self):
        assert Email("USER@example.com") == Email("user@example.com")

    @pytest.mark.parametrize(
        "raw",
        [
            pytest.param("not-an-email", id="no-at"),
            pytest.param("a@b", id="no-dot"),
            pytest.param("a b@c.com", id="internal-space"),
            pytest.param("@example.com", id="no-local-part"),
            pytest.param("", id="empty"),
        ],
    )
    def test_invalid_email_raises_validation_error(self, raw):
        with pytest.raises(ValidationError):
            Email(raw)


class TestHashedPassword:
    def test_wraps_non_empty_digest(self):
        assert HashedPassword("abc").value == "abc"

    def test_empty_digest_raises_validation_error(self):
        with pytest.raises(ValidationError):
            HashedPassword("")
```

Id VOs (`UserID` in `users/domain/ids.py`, on `UuidVO`) default their `value` to
a fresh `uuid4`, so `UserID()` mints a new id and `UserID(existing_uuid)` wraps
one. `tests/users/domain/test_ids.py` pins defaulting, wrapping, value equality +
hashing, and `str`. A new bare `class XID(UuidVO): pass` needs only that much.

## Entities — `create()`, mutators, derived properties

Entities are `@dataclass(slots=True)` extending `IDEntity[<X>ID]`, built via
`create()` and mutated only through named methods. **Timestamps are not on the
entity** (they live on the ORM row), so don't assert `created_at`/`updated_at`.
Assert defaults, the derived properties, and that each mutator flips exactly what
it names (`tests/users/domain/test_entities.py`):

```python
from tests import factories as f
from users.domain.entities import User
from users.domain.enums import UserRole


class TestUserCreate:
    def test_defaults_are_user_role_active_and_unverified(self):
        user = User.create(
            first_name="Ada",
            last_name="Lovelace",
            email=f.make_user().email,
            password=f.make_user().password,
        )

        assert user.role is UserRole.USER
        assert user.is_active is True
        assert user.is_email_verified is False


class TestUserBehaviour:
    def test_verify_email_sets_flag(self):
        user = f.make_user(is_email_verified=False)

        user.verify_email()

        assert user.is_email_verified is True

    def test_activate_and_deactivate_toggle_is_active(self):
        user = f.make_user(is_active=True)

        user.deactivate()
        assert user.is_active is False

        user.activate()
        assert user.is_active is True

    def test_full_name_joins_and_strips(self):
        assert (
            f.make_user(first_name="Ada", last_name="Lovelace").full_name
            == "Ada Lovelace"
        )
```

**Equality is by id.** Entities are `@dataclass(slots=True, eq=False)`, so
`IDEntity`'s `__eq__`/`__hash__` apply. `TestUserEquality` pins it: same id ⇒
equal and same hash even with different fields; different ids ⇒ not equal. So
`assert updated == user` only proves identity — assert the changed fields
explicitly. Mirror these tests for a new entity. Enum comparisons use `is` (`role is UserRole.USER`).

## Domain DTOs — the pagination math

`PageParams`/`Page` (`shared/domain/pagination.py`) carry real logic worth
pinning (`tests/shared/domain/test_pagination.py`). `PageParams` raises
`InvalidPageParam` (a `ValidationError` subclass) on a bad page/size, and exposes
`limit`/`offset`; `Page.pages` is the ceil-division:

```python
import pytest

from shared.domain.exceptions import InvalidPageParam
from shared.domain.pagination import Page, PageParams


class TestPageParams:
    def test_offset_and_limit(self):
        params = PageParams(page=3, page_size=20)

        assert params.limit == 20
        assert params.offset == 40

    @pytest.mark.parametrize(
        "page,page_size",
        [
            pytest.param(0, 20, id="page-below-1"),
            pytest.param(1, 0, id="size-below-1"),
        ],
    )
    def test_invalid_params_raise(self, page, page_size):
        with pytest.raises(InvalidPageParam):
            PageParams(page=page, page_size=page_size)


class TestPage:
    def test_pages_is_ceil_division(self):
        page = Page.create(items=[], total=45, params=PageParams(page=1, page_size=20))

        assert page.pages == 3  # ceil(45 / 20)
```

`MediaKey` (`shared/domain/storage.py`) gets the same treatment in
`tests/shared/domain/test_storage.py` (derived `path`/`filename`/`extension`/
`parent`, `join`, the `//` rejection).

## Controlling time

Nothing in the domain stamps the clock, but where a unit (or `FakeTokens`, or a
token payload builder) calls `shared.domain.clock.now`, freeze it by
monkeypatching:

```python
from datetime import UTC, datetime

from shared.domain import clock


def test_something_time_sensitive(monkeypatch):
    fixed = datetime(2026, 1, 1, tzinfo=UTC)
    monkeypatch.setattr(clock, "now", lambda: fixed)
    ...
```

This works because callers import the module (`from shared.domain import clock`)
and call `clock.now()` at runtime.

## Checklist

- [ ] Pure `def` (no fakes, no `async`).
- [ ] VO: normalization + equality-after-normalization + a parametrized table of
      invalid inputs asserting `ValidationError`.
- [ ] Entity: `create()` defaults, each mutator, derived `@property`, the actual
      equality/hash behaviour. No timestamp assertions.
- [ ] DTO: the actual math/raise paths (`InvalidPageParam`, `offset`/`pages`).
- [ ] Data from `tests/factories/`; time frozen via monkeypatching `clock.now`.
