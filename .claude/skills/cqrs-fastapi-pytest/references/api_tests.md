# Presentation, repository & app-level tests

The outer-layer tests. Business rules are **not** re-tested here — those live in
handler and domain unit tests. These verify **wiring**: routes reach the right
handler, request validation, auth dependencies, error→HTTP mapping and the boot
guard, middleware, and ORM↔entity mapping. Keep each suite thin: one
representative case per outcome. No real Postgres or Redis — every test here
either overrides the dependency that would reach them or never touches it.

Test files live under the module's presentation/infrastructure mirror:
`tests/users/presentation/test_endpoints.py` (no endpoint tests exist yet — the
first one creates that package),
`tests/shared/presentation/test_exceptions.py`,
`tests/shared/infrastructure/test_repository.py`. Every new dir needs an
`__init__.py`.

## 1. Endpoint tests — `TestClient` + `dependency_overrides`

### How the app is built

`src/main.py` is the composition root:
`app = create_app(api_routers=[users_router], root_routers=[health_router], error_statuses=[USERS_ERROR_STATUS])`.
`create_app` (`shared/presentation/http/app.py`) mounts `api_routers` under
`/api/v1` (so `users` routes are `/api/v1/auth/...`), `root_routers` unprefixed
(`/health`, `/ready`), registers the exception handlers + boot guard, CORS,
`RequestIDMiddleware`, and observability.

The container is created by the **lifespan**, and `TestClient(app)` used
**without** `with` does not run the lifespan. That is what you want — no
DB/Redis connections — but it means `get_container()` raises
`RuntimeError("Application container is not initialized")` for any dependency
that isn't overridden. So **override every provider the route reaches that
depends on `ContainerDep` or `ConfigDep`**:

| Module | Override (in `providers.py`) | With |
|---|---|---|
| `users` | `get_uow` | `FakeUnitOfWork` (the `uow` fixture) |
| `users` | `get_tokens` | `FakeTokens` |
| `users` | `get_hasher` (depends on `ConfigDep`) | `FakeHasher` |
| `users` | `get_refresh_token_denylist` | `FakeRefreshTokenDenylist` |
| `users` | `logout_command_handler` (reads `ConfigDep` for the refresh lifetime) | `lambda: LogoutCommandHandler(tokens, denylist, 3600)` |
| `health` | `health.presentation.providers.get_health_probe` | `FakeHealthProbe(...)` |

`get_email_sender` (`shared/presentation/http/wiring.py`) needs no container —
override it with `FakeEmailSender` only when you want to assert what was sent.

**Override the adapter factories, not the handler factories**, wherever you can:
the real `providers.*_command_handler` then builds the real handler on top of
your fakes, so the test also proves the provider wiring. The auth chain
(`users/presentation/security.py`) resolves `TokensDep`/`RefreshTokenDenylistDep`
through the same overrides, so a token minted by the `tokens` fake authenticates.

### The fixture

```python
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from main import app
from tests import factories as f
from users.presentation import providers


@pytest.fixture
def api(uow, hasher, tokens, denylist) -> Iterator[TestClient]:
    app.dependency_overrides[providers.get_uow] = lambda: uow
    app.dependency_overrides[providers.get_hasher] = lambda: hasher
    app.dependency_overrides[providers.get_tokens] = lambda: tokens
    app.dependency_overrides[providers.get_refresh_token_denylist] = lambda: denylist
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()  # never leak overrides between tests


def _bearer(tokens, user) -> dict[str, str]:
    return {"Authorization": f"Bearer {tokens.create_access_token(user.id, user.role)}"}
```

`main.app` is a module-level singleton, so the `clear()` in teardown is
mandatory. If you want per-test isolation (or to test one module without the
others), build a fresh app from the module's parts instead — `create_app` can be
called repeatedly:

```python
from shared.presentation.http.app import create_app
from users.presentation.endpoints import router as users_router
from users.presentation.errors import ERROR_STATUS as USERS_ERROR_STATUS

app = create_app(api_routers=[users_router], error_statuses=[USERS_ERROR_STATUS])
```

Testing against `main.app` additionally proves the module is registered in
`main.py`; prefer it for the first endpoint test of a new module.

### The cases

```python
class TestLogin:
    def test_valid_credentials_return_200_with_tokens(self, api, uow):
        uow.users.seed(f.make_user(email=f.EMAIL, password=f.PASSWORD))

        resp = api.post(
            "/api/v1/auth/login", json={"email": f.EMAIL, "password": f.PASSWORD}
        )

        assert resp.status_code == 200
        assert resp.json()["token_type"] == "bearer"

    def test_wrong_password_maps_to_401_with_error_code(self, api):
        resp = api.post(
            "/api/v1/auth/login", json={"email": f.EMAIL, "password": "wrong"}
        )

        assert resp.status_code == 401
        assert resp.json()["error"]["code"] == "invalid_credentials"
        assert resp.headers["www-authenticate"] == "Bearer"

    def test_unknown_field_is_rejected_with_422(self, api):
        resp = api.post(
            "/api/v1/auth/login",
            json={"email": f.EMAIL, "password": "x", "extra": 1},
        )

        assert resp.status_code == 422  # Schema uses extra="forbid"


class TestMe:
    def test_missing_bearer_returns_401(self, api):
        assert api.get("/api/v1/auth/me").status_code == 401

    def test_returns_current_user(self, api, uow, tokens):
        user = f.make_user()
        uow.users.seed(user)

        resp = api.get("/api/v1/auth/me", headers=_bearer(tokens, user))

        assert resp.status_code == 200
        assert resp.json()["email"] == f.EMAIL
```

A root-router example (`/ready` returns 503 when a dependency is down):

```python
from health.presentation import providers as health_providers


def test_ready_returns_503_when_cache_is_down():
    app.dependency_overrides[health_providers.get_health_probe] = (
        lambda: FakeHealthProbe(cache=False)
    )
    try:
        resp = TestClient(app).get("/ready")
    finally:
        app.dependency_overrides.clear()

    assert resp.status_code == 503
    assert resp.json()["cache"] is False
```

What an endpoint suite should cover, per route: the success status (**201** for
`/register`, **204** for no-body commands — `/change-password`, `/logout`,
`/password-reset/*` — **200** for reads), request validation → **422**, auth →
**401** (missing / non-access / revoked bearer), and **one representative mapped
error** (`UserAlreadyExists` → 409, `UserNotFound` → 404) so an exception leaking
as a 500 is caught. The error body is always
`{"error": {"code": <code value>, "extra": {...}}}`. Exhaustive rule coverage
stays in the handler tests. You can also assert that the command reached the
fakes (`uow.commits == 1`, `email_sender.sent`) to prove the wiring end to end.

Tests are plain `def` — `TestClient` is synchronous. Don't add
`httpx.AsyncClient` + `ASGITransport`; the repo uses `TestClient` everywhere.

## 2. Auth dependencies — call the function directly with fakes

`users/presentation/security.py`'s dependencies are plain async functions. Test
each branch by calling it with fakes — no app, no overrides:

```python
from datetime import timedelta

import pytest
from fastapi.security import HTTPAuthorizationCredentials

from shared.application.exceptions import Unauthorized
from shared.domain import clock
from tests import factories as f
from users.application.exceptions import InvalidToken
from users.domain.enums import TokenType
from users.presentation import security


def _creds(token: str) -> HTTPAuthorizationCredentials:
    return HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)


class TestGetTokenPayload:
    async def test_missing_credentials_raise_unauthorized(self, tokens, denylist):
        with pytest.raises(Unauthorized):
            await security.get_token_payload(None, tokens, denylist)

    async def test_refresh_token_is_rejected(self, tokens, denylist):
        token = tokens.register("t", f.make_token_payload(token_type=TokenType.REFRESH))

        with pytest.raises(InvalidToken):
            await security.get_token_payload(_creds(token), tokens, denylist)

    async def test_token_issued_before_logout_is_rejected(self, tokens, denylist):
        user = f.make_user()
        token = tokens.create_access_token(user.id, user.role)
        await denylist.revoke_user_tokens_before(
            user.id, clock.now() + timedelta(seconds=1), 60
        )

        with pytest.raises(InvalidToken):
            await security.get_token_payload(_creds(token), tokens, denylist)
```

`require_roles(*roles)` returns a guard — call `await guard(payload)` with a
`f.make_token_payload(role=…)` and assert `Forbidden` / pass-through.

## 3. Error mapping and the boot guard

`tests/shared/presentation/test_exceptions.py` is the pattern. It calls
`register_exception_handlers(FastAPI(), USERS_ERROR_STATUS)` directly:

- `test_all_shipped_codes_are_mapped` — every code of every imported
  `ApplicationError`/`DomainError` subclass is mapped (fails the moment a new code
  lacks a row in its module's `presentation/errors.py`). When you add a module,
  pass its `ERROR_STATUS` here too.
- `test_boot_fails_when_an_error_code_is_unmapped` — defines a throwaway
  `ApplicationError` subclass with a new `StrEnum` code, asserts `RuntimeError`,
  then `del`s it and runs `gc.collect()` so it drops out of `__subclasses__()`
  and can't poison later tests.

## 4. Middleware / ASGI plumbing — a tiny app

When the unit under test *is* ASGI plumbing, build a minimal `FastAPI()` with
just that middleware and one trivial route, and drive it with `TestClient`
(`tests/shared/presentation/test_middleware.py` does this for
`RequestIDMiddleware`: inbound `X-Request-ID` echoed, a 32-char id minted when
absent). Don't pull in `main.app` for this.

## 5. Repository mapping — a fake session, no DB

SQLAlchemy repositories are unit-tested for the code you wrote — the
ORM↔entity mapping and the statements a finder builds — with a hand-written
session stand-in exposing only the awaited methods the repo calls.
`tests/shared/infrastructure/test_repository.py`:

```python
class _Session:
    def __init__(self) -> None:
        self.statements: list[Any] = []

    async def scalar(self, stmt: Any) -> None:
        self.statements.append(stmt)


async def test_get_by_id_filters_on_the_primary_key():
    session = _Session()
    uid = UserID()

    assert await SAUserRepository(session).get(uid) is None  # type: ignore[arg-type]

    (stmt,) = session.statements
    assert stmt.compile().params["id_1"] == uid.value
```

- Return a row from the stand-in (`async def scalar(...) -> UserORM`) to test the
  read mapping: VOs rewrapped (`Email`, `HashedPassword`, `UserRole`).
- `map_to_entity`/`map_to_model`/`update_model` are plain methods — call them
  with a `UserORM(...)` / `f.make_user()` and assert field by field (round-trip
  `map_to_entity(map_to_model(user))` is a cheap, strong check).
- For writes, record `add`/`flush`/`refresh` calls on the stand-in.
- Prefer this explicit stand-in over `MagicMock(spec=AsyncSession)`; the
  `# type: ignore[arg-type]` on the constructor is the one allowed escape hatch.

Adapters follow the same spirit: real when cheap
(`tests/users/infrastructure/test_hasher.py` — `PasslibHasher(rounds=4)`, round
trip + `verify(plain, None) is False`; `tests/shared/infrastructure/test_conn.py`
— `new_engine(DBConfig(...))` pool sizing without connecting), a stand-in at the
un-owned client otherwise.

## Notes

- Override the **provider function** (`providers.get_uow`, `providers.get_tokens`,
  …) — the exact callable used in `Depends(...)` — never the handler's
  internals; always `app.dependency_overrides.clear()` in teardown.
- If a route 500s with "Application container is not initialized", a provider
  that reaches `ContainerDep`/`ConfigDep` is still un-overridden.
- Don't use `with TestClient(app)`: that runs the lifespan and tries to build the
  real container (Postgres/Redis).
- There is no real-DB `integration` marker or suite; adding one is a deliberate
  infra decision — flag it first.
