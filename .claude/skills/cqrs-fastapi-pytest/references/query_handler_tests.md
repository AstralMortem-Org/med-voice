# Query handler tests — the read side

Query handlers read through the module's UoW port (or another read port) and
return a result DTO (or a `Page[DTO]`). They open `async with self._uow:` but
**do not commit** — the read-side contract is `entered == 1`, `commits == 0`.
Live in `tests/<module>/application/…` mirroring the handler file.

The worked example is `GetCurrentUserQueryHandler`
(`users/application/handlers/get_current_user.py`): it loads the user by id,
raises `UserNotFound` if missing, and returns `UserResultDTO.from_entity(user)`.

## Shape

`tests/users/application/handlers/test_get_current_user.py`:

```python
import pytest

from tests import factories as f
from users.application.exceptions import UserNotFound
from users.application.handlers.get_current_user import GetCurrentUserQueryHandler
from users.application.queries import UserResultDTO


@pytest.fixture
def handler(uow) -> GetCurrentUserQueryHandler:
    return GetCurrentUserQueryHandler(uow)


class TestHandle:
    async def test_returns_result_dto_for_existing_user(self, handler, uow):
        user = f.make_user(id=f.USER_ID, email=f.EMAIL)
        uow.users.seed(user)

        result = await handler.handle(f.make_current_user_query(user_id=f.USER_ID))

        assert isinstance(result, UserResultDTO)
        assert result.id == f.USER_ID
        assert result.email == f.EMAIL
        assert uow.entered == 1
        assert uow.commits == 0  # read side never commits

    async def test_missing_user_raises_user_not_found(self, handler, uow):
        with pytest.raises(UserNotFound):
            await handler.handle(f.make_current_user_query(user_id=f.OTHER_USER_ID))

        assert uow.commits == 0


class TestGetUser:
    async def test_returns_user_by_id(self, handler, uow):
        user = f.make_user(id=f.USER_ID)
        uow.users.seed(user)

        assert await handler._get_user(f.USER_ID) == user

    async def test_missing_user_raises_with_user_id_in_extra(self, handler):
        with pytest.raises(UserNotFound) as exc:
            await handler._get_user(f.OTHER_USER_ID)

        assert exc.value.extra == {"user_id": str(f.OTHER_USER_ID.value)}
```

## A query over a non-UoW port

`health/application/handlers.py`'s `CheckReadinessQueryHandler` takes only an
`IHealthProbe`. Construct it with `FakeHealthProbe(...)` and flip a check per
case (`tests/health/application/test_handlers.py`):

```python
class TestHandle:
    async def test_database_down_reports_not_ready(self) -> None:
        handler = CheckReadinessQueryHandler(FakeHealthProbe(database=False))

        result = await handler.handle(CheckReadinessQuery())

        assert result.database is False
        assert result.ready is False
```

## Result DTO ↔ entity

The result DTO owns the `from_entity` convertor; assert the mapping is faithful
(entity VOs become primitives where the DTO exposes primitives — `email` is a
`str` — and stay VOs where it keeps them — `id` is a `UserID`). Prefer asserting
through the handler's returned DTO rather than calling `from_entity` in
isolation, unless the mapping itself is non-trivial.

## Lists and pagination

There is no list query yet. When you add one, it returns a domain `Page[DTO]`.
Seed several rows, request a page, and assert both the window and the envelope:

```python
async def test_second_page_returns_expected_window(self, handler, uow):
    for i in range(25):
        uow.users.seed(f.make_user(id=UserID(), email=f"u{i}@example.com"))

    page = await handler.handle(ListUsersQuery(page=PageParams(page=2, page_size=20)))

    assert page.page == 2
    assert page.page_size == 20
    assert page.total == 25
    assert page.pages == 2
    assert len(page.items) == 5
    assert uow.commits == 0
```

Adapt to the real repo finder — a `Fake<Agg>Repository.list_*` you add must apply
`params.offset`/`params.limit` the same way `BaseSARepository.paginate` does, so
the window assertions mean something.

## Checklist

- [ ] Handler built from the `uow` fixture (or the module's port fake);
      `.handle(query)` awaited (same method name as commands).
- [ ] Happy path asserts the DTO/`Page` shape **and** `entered == 1`,
      `commits == 0`.
- [ ] Not-found short-circuit raises the right `ApplicationError` (`UserNotFound`,
      …) with `commits == 0`, and its `extra` where it carries context.
- [ ] Private read helpers covered directly where the handler has them.
- [ ] Pagination window + envelope asserted against a seeded set.
