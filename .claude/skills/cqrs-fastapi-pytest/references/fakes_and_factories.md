# Fakes and factories

Two support packages carry every test. **Fakes** (`tests/fakes/`) are
hand-written in-memory implementations of the port `Protocol`s, so a test
exercises the real contract. **Factories** (`tests/factories/`) are the single
source of truth for test data. Import them as namespaces:

```python
from tests import factories as f
from tests.fakes import FakeUnitOfWork, fake_digest
```

`unittest.mock` is reserved for un-owned boundaries (a raw `AsyncSession`, httpx,
boto3, redis, PyJWT) — and even there a tiny hand-written stand-in is preferred
(see the `_Session` in `tests/shared/infrastructure/test_repository.py`).
Everything the app defines a Protocol for gets a fake.

## The fakes (`tests/fakes/`, re-exported from `tests.fakes`)

| Fake | Implements | Key behaviour |
|---|---|---|
| `FakeUnitOfWork` | `IUserUnitOfWork` (`users/application/ports/uow.py`) | counts `entered`/`commits`/`flushes`/`rollbacks`; `users` property; rolls back on exception in `__aexit__` |
| `FakeUserRepository` | `IUserRepository` | in-memory dict; `seed(*users)`, `get`, `get_by_email`, `add`, `update`, `delete` |
| `FakeHasher` | `IHasher` (async) | `hash`/`verify` via `fake_digest`; `verify(plain, None)` → `False`; records `hash_calls`/`verify_calls` |
| `FakeTokens` | `ITokens` | deterministic tokens; `register(token, payload)`; unknown token → `InvalidToken` |
| `FakeRefreshTokenDenylist` | `IRefreshTokenDenylist` | observable `revoked` (token → ttl) and `user_cutoffs` (UserID → cutoff); TTL recorded, never expired; seed via `await revoke(...)`/`await revoke_user_tokens_before(...)` |
| `FakeEmailSender` | `IEmailSender` (`shared/application/ports/email.py`) | appends `SentEmail(to, subject, body)` to `.sent` |
| `FakeCacheClient` | `ICacheClient` | dict-backed; **ignores TTL on purpose** |
| `FakeStorage` | `IStorage` | deterministic `https://fake-storage.local/<key>` URLs; `objects` bytes map |
| `FakeHealthProbe` | `IHealthProbe` (`health/application/ports.py`) | `FakeHealthProbe(database=False)` / `(cache=False)` flips a check |

### `FakeUnitOfWork` — the write-side contract in one object

```python
class FakeUnitOfWork(IUserUnitOfWork):
    def __init__(self) -> None:
        self._users = FakeUserRepository()
        self.entered = 0
        self.commits = 0
        self.flushes = 0
        self.rollbacks = 0

    @property
    def users(self) -> FakeUserRepository:
        return self._users

    async def __aenter__(self) -> Self:
        self.entered += 1
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        if exc_type is not None:
            await self.rollback()  # mirrors SAUnitOfWork

    # commit/flush/rollback just bump their counters
```

This is what replaces event assertions. Read it as: the handler *entered* the
transaction (`entered == 1`), and either *committed* (`commits == 1`) or, on an
exception inside the context, *rolled back* (`rollbacks == 1`).

**Seed through the public helper**, never internals:

```python
uow.users.seed(f.make_user(is_active=False))  # good
uow.users._rows[...] = ...  # never
```

### `FakeHasher` / `fake_digest` — round-trips without bcrypt

```python
_PREFIX = "fakehash::"


def fake_digest(plain: str) -> HashedPassword:
    return HashedPassword(f"{_PREFIX}{plain}")


class FakeHasher(IHasher):
    async def hash(self, plain: str) -> HashedPassword: ...  # fake_digest(plain)
    async def verify(self, plain: str, hashed: HashedPassword | None) -> bool:
        ...  # hashed is not None and fake_digest(plain) == hashed
```

Both methods are **async** like the real port — `await` them. The user factory
hashes with the same `fake_digest`, so `f.make_user(password="pw")` verifies
against `"pw"`. Pass `f.make_user(hashed_password=…)` to control the stored
digest directly (e.g. to force a verify mismatch). `verify_calls` lets you assert
the timing-safe dummy check ran: `assert hasher.verify_calls == [("guess", None)]`.

### `FakeTokens` — plant a decode result

`create_access_token`/`create_refresh_token`/`create_email_token`/
`create_password_reset_token` mint deterministic strings and register a matching
`TokenPayload` (issued at `shared.domain.clock.now()`). To drive a specific
`decode` branch (wrong type, unknown), plant it:

```python
payload = f.make_token_payload(token_type=TokenType.ACCESS)  # wrong type for refresh
tokens.register("some-refresh-token", payload)
```

`decode` of an unregistered token raises `InvalidToken` (mirrors `JWTTokens`).

## The factories (`tests/factories/`, re-exported from `tests.factories`)

`from tests import factories as f` exposes builders **and** canonical constants:

- Builders: `make_user`, `make_token_payload`, and one per command/query —
  `make_register_command`, `make_login_command`, `make_refresh_command`,
  `make_logout_command`, `make_update_profile_command`,
  `make_change_password_command`, `make_request_email_verification_command`,
  `make_confirm_email_command`, `make_request_password_reset_command`,
  `make_confirm_password_reset_command`, `make_current_user_query`.
- Constants: `USER_ID`, `OTHER_USER_ID`, `EMAIL`, `PASSWORD`, `FIRST_NAME`,
  `LAST_NAME`.

There is **no frozen-time constant** — control time by monkeypatching
`shared.domain.clock.now` (see `domain_tests.md`), and add builders as you add
modules.

Override only the field under test:

```python
user = f.make_user(is_active=False)
cmd = f.make_login_command(email=f.EMAIL, password=f.PASSWORD)
query = f.make_current_user_query(user_id=f.OTHER_USER_ID)
```

`make_user` (`tests/factories/users.py`, the shape to copy for a new module's
factory):

```python
def make_user(
    *,
    id: UserID | None = None,
    first_name: str = FIRST_NAME,
    last_name: str = LAST_NAME,
    email: str = EMAIL,
    password: str = PASSWORD,
    hashed_password: HashedPassword | None = None,
    role: UserRole = UserRole.USER,
    is_active: bool = True,
    is_email_verified: bool = False,
) -> User:
    return User(
        id=id if id is not None else USER_ID,
        first_name=first_name,
        last_name=last_name,
        email=Email(email),
        password=hashed_password
        if hashed_password is not None
        else fake_digest(password),
        role=role,
        is_active=is_active,
        is_email_verified=is_email_verified,
    )
```

When a field's shape changes, you edit the builder once instead of every test.

## Extending for a new module

Each module has its **own** UoW port (`I<Module>UnitOfWork`), so it gets its own
UoW fake rather than growing `FakeUnitOfWork`:

1. Add `tests/fakes/<module>.py` with a `Fake<Agg>Repository` (dict + `seed`)
   and a `Fake<Module>UnitOfWork(I<Module>UnitOfWork)` with the same counters and
   `__aexit__` rollback as `FakeUnitOfWork` (copy it); re-export both from
   `tests/fakes/__init__.py`. Add fakes for any new service ports beside them.
2. Add a fixture per new fake in `tests/conftest.py` (e.g. `orders_uow`) — the
   existing `uow` fixture stays the `users` one.
3. Add `tests/factories/<module>.py` with `make_<agg>` + canonical ids/constants
   and `make_<agg>_command`/`make_<agg>_query`; re-export from
   `tests/factories/__init__.py`.
4. A new repository on an **existing** module's UoW instead becomes another
   property on that module's UoW fake, matching the port.
