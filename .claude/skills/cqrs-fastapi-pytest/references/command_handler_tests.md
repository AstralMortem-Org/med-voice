# Command handler tests — the write side

The highest-value tests in the repo. A command handler orchestrates ports behind
`async def handle`, and the test injects fakes and asserts three things: the
**result**, the **transaction contract** (the `FakeUnitOfWork` counters), and the
**failure paths**. One test file per handler in
`tests/<module>/application/handlers/` (`test_register.py`, `test_login.py`, …).

## Shape — a per-module `handler` fixture, `Test<Method>` classes

This is the real `tests/users/application/handlers/test_login.py` structure.
Assemble the handler from fakes in a fixture; group cases by the method under
test. Note the class that tests `handle` end-to-end **and** the classes that test
each private method directly — that per-method coverage is the Rule-12 bar this
repo holds.

```python
import pytest

from tests import factories as f
from users.application.commands import AuthTokensResultDTO
from users.application.exceptions import InvalidCredentials
from users.application.handlers.login import LoginCommandHandler
from users.domain.value_objects import Email


@pytest.fixture
def handler(uow, hasher, tokens) -> LoginCommandHandler:
    return LoginCommandHandler(uow, hasher, tokens)


class TestHandle:
    async def test_valid_credentials_returns_tokens_without_committing(
        self, handler, uow
    ):
        uow.users.seed(f.make_user(email=f.EMAIL, password=f.PASSWORD))
        cmd = f.make_login_command(email=f.EMAIL, password=f.PASSWORD)

        result = await handler.handle(cmd)

        assert result.access_token
        assert result.refresh_token
        assert uow.entered == 1
        assert uow.commits == 0  # login is verify-only — it never commits

    async def test_unknown_email_raises_invalid_credentials(self, handler, uow):
        cmd = f.make_login_command(email="ghost@example.com")

        with pytest.raises(InvalidCredentials):
            await handler.handle(cmd)

        assert uow.commits == 0

    async def test_unknown_email_still_pays_for_a_hash_check(self, handler, hasher):
        cmd = f.make_login_command(email="ghost@example.com", password="guess")

        with pytest.raises(InvalidCredentials):
            await handler.handle(cmd)

        assert hasher.verify_calls == [("guess", None)]  # timing-safe dummy check

    async def test_inactive_user_cannot_log_in(self, handler, uow):
        uow.users.seed(f.make_user(email=f.EMAIL, password=f.PASSWORD, is_active=False))

        with pytest.raises(InvalidCredentials):
            await handler.handle(
                f.make_login_command(email=f.EMAIL, password=f.PASSWORD)
            )

        assert uow.commits == 0


class TestGetUser:
    async def test_returns_user_matching_email(self, handler, uow):
        user = f.make_user(email=f.EMAIL)
        uow.users.seed(user)

        assert await handler._get_user(Email(f.EMAIL), f.PASSWORD) == user

    async def test_missing_user_raises_invalid_credentials(self, handler):
        with pytest.raises(InvalidCredentials):
            await handler._get_user(Email("ghost@example.com"), f.PASSWORD)


class TestIssueTokens:
    def test_returns_bearer_dto_with_both_tokens(self, handler):
        result = handler._issue_tokens(f.make_user())

        assert isinstance(result, AuthTokensResultDTO)
        assert result.token_type == "bearer"
```

(`_verify_user` gets its own `class TestVerifyUser` in the same style —
active+correct passes, wrong password raises, inactive raises even with the
correct password. `_issue_tokens` is sync, so its test method is a plain `def`.)

## The transaction contract — assert per handler

Not every handler commits. Read the handler and assert accordingly:

| Handler (`users/application/handlers/`) | On success | On failure inside the context |
|---|---|---|
| `register`, `update_profile`, `change_password`, `confirm_email`, `confirm_password_reset` (mutate) | `entered == 1`, `commits == 1` (`flushes == 0`) | `commits == 0`, `rollbacks == 1`, nothing persisted |
| `login`, `refresh`, `request_email_verification`, `request_password_reset` (read/verify-only) | `entered == 1`, `commits == 0` | `commits == 0` |
| `logout` (no UoW) | assert the denylist state instead | — |

A `register` happy path therefore differs from `login`
(`tests/users/application/handlers/test_register.py`):

```python
@pytest.fixture
def handler(uow, hasher, tokens) -> RegisterCommandHandler:
    return RegisterCommandHandler(uow, hasher, tokens)


class TestHandle:
    async def test_creates_user_commits_and_returns_tokens(self, handler, uow):
        cmd = f.make_register_command(email="new@example.com")

        result = await handler.handle(cmd)

        assert result.access_token
        assert uow.entered == 1
        assert uow.commits == 1

    async def test_persists_user_with_hashed_password(self, handler, uow, hasher):
        cmd = f.make_register_command(email="new@example.com")

        await handler.handle(cmd)

        stored = await uow.users.get_by_email(Email("new@example.com"))
        assert stored is not None
        assert stored.password == fake_digest(cmd.password)
        assert hasher.hash_calls == [cmd.password]

    async def test_duplicate_email_raises_and_does_not_commit(self, handler, uow):
        uow.users.seed(f.make_user(email="taken@example.com"))

        with pytest.raises(UserAlreadyExists):
            await handler.handle(f.make_register_command(email="taken@example.com"))

        assert uow.commits == 0
        assert uow.rollbacks == 1  # raised inside `async with self._uow`
```

## Side effects — drive them through the fakes

- **Tokens** — handlers call `tokens.create_*`; assert the returned DTO carries
  non-empty tokens, or `tokens.decode(tok).token_type is TokenType.…`. To
  exercise a `decode` branch (e.g. `refresh` rejecting a non-refresh token →
  `InvalidToken`), plant the payload with
  `tokens.register("tok", f.make_token_payload(token_type=TokenType.ACCESS))` and
  pass `"tok"` in the command.
- **Denylist** — `refresh` rejects revoked tokens and tokens issued before a
  user's logout cutoff: arrange with `await denylist.revoke(tok, ttl)` /
  `await denylist.revoke_user_tokens_before(user.id, cutoff, ttl)`. `logout`
  asserts `await denylist.is_revoked(refresh)` and the per-user cutoff
  (`test_logout.py`).
- **Email** — inject `email_sender`; assert `email_sender.sent` (a list of
  `SentEmail(to, subject, body)`), including that an unknown/inactive email sends
  **nothing** (enumeration defense, `test_request_password_reset.py`).
- **Cache / storage** — inject the `cache`/`storage` fixtures only when the
  handler uses them; assert via their public surface (`await cache.get(key)`,
  `storage.objects[...]`), never internals. `FakeCacheClient` ignores TTL, so
  don't assert on expiry.
- **Hasher** — `FakeHasher` records `hash_calls`/`verify_calls`; assert a call
  happened (or that the `None` dummy check ran).
- **Time** — `FakeTokens` stamps `issued_at` with `shared.domain.clock.now()`;
  build "older/newer" instants off `clock.now()` or monkeypatch it.

## Checklist

- [ ] Handler built from fakes (fixture or inline); ports typed as Protocols.
- [ ] `handle` happy path asserts the result **and** the right UoW counters for
      *this* handler (commit vs no-commit vs no UoW).
- [ ] A sibling test per failure mode (not-found, invalid-credentials, invalid
      token, conflict, domain-rule) — each asserting `commits == 0` and nothing
      persisted, plus `rollbacks == 1` when the raise happens inside the context.
- [ ] Private methods (`_verb`) covered directly in their own `Test…` classes.
- [ ] Side effects asserted through the fakes' public API.
- [ ] `async def` throughout (sync private helpers get `def`); no
      `@pytest.mark.asyncio`; every `handle(...)` and async port call awaited.
