# pytest config, layout, and conftest

## What's already configured (`pyproject.toml`)

```toml
[tool.pytest.ini_options]
pythonpath = ["src"]
testpaths = ["tests"]
asyncio_mode = "auto"
addopts = "-q"
```

Consequences you must respect:

- **`pythonpath = ["src"]`** — import module-first:
  `from users.application.handlers.login import LoginCommandHandler`,
  `from shared.domain.pagination import PageParams`, `from main import app`.
  There is **no `src.`/`app.` prefix**.
- **`asyncio_mode = "auto"`** — write `async def test_…`; never add
  `@pytest.mark.asyncio`, never create your own event loop or call `asyncio.run`
  inside a test.
- **`testpaths = ["tests"]`** — run `uv run pytest` from `backend/` so this config
  applies.

That is the whole config. There is **no** `python_files` override, **no**
`asyncio_default_fixture_loop_scope` / `asyncio_default_test_loop_scope`, no
markers, and no session-loop pinning — don't claim or rely on any of them.

Dev dependencies (the `dev` group): `coverage`, `import-linter`, `mypy`,
`pytest`, `pytest-asyncio`, `pytest-cov`, `ruff`. `httpx` is a runtime
dependency, so `fastapi.testclient.TestClient` works out of the box. There is
**no `factory-boy`, no `pytest-unordered`, no `aiosqlite`, no `testcontainers`,
no `faker`** — don't introduce them; use fixed literals and the factories.

## The layout (already in place)

One test world that mirrors `src/` **module → layer**, only where behaviour lives.

```
tests/
  __init__.py
  conftest.py                 # fixtures that hand out fresh fakes per test
  fakes/                      # in-memory Protocol impls (owned boundaries)
    __init__.py               #   re-exports every fake + fake_digest
    uow.py                    #   FakeUnitOfWork (IUserUnitOfWork) + FakeUserRepository
    hasher.py                 #   FakeHasher (+ fake_digest, the shared scheme)
    tokens.py                 #   FakeTokens (deterministic, round-trips decode)
    token_denylist.py         #   FakeRefreshTokenDenylist
    email.py                  #   FakeEmailSender (+ SentEmail)
    health.py                 #   FakeHealthProbe
    cache.py  storage.py      #   FakeCacheClient / FakeStorage
  factories/                  # SINGLE SOURCE OF TRUTH for test data
    __init__.py               #   re-exports every make_* + the canonical constants
    users.py                  #   make_user + USER_ID/OTHER_USER_ID/EMAIL/PASSWORD/…
    commands.py               #   make_*_command / make_current_user_query
    tokens.py                 #   make_token_payload
  shared/
    domain/                   # pagination, storage VOs — plain `def`
    infrastructure/           # config, engine (conn), base repository, observability
    presentation/             # exception map + boot guard, middleware
  users/
    domain/                   # entities, value_objects, ids — plain `def`
    application/handlers/     # one test file per handler — async
    infrastructure/           # hasher (real bcrypt, 4 rounds)
  health/
    application/              # readiness query handler — async
```

Every directory is a package (`__init__.py`) so `from tests.fakes import …` and
`from tests import factories as f` resolve and test-file basenames can repeat
across modules. **Keep adding `__init__.py`** to any subdirectory you create
(e.g. `tests/users/presentation/__init__.py` when you add the first endpoint
test). A new test goes at the path mirroring its target:
`src/users/application/handlers/login.py` →
`tests/users/application/handlers/test_login.py`;
`src/orders/domain/entities.py` → `tests/orders/domain/test_entities.py`.

## `tests/conftest.py` (already provides these fixtures)

The fakes exist as fixtures — request them by name. Each returns a **fresh** fake
per test:

| Fixture | Returns |
|---|---|
| `uow` | `FakeUnitOfWork()` |
| `hasher` | `FakeHasher()` |
| `tokens` | `FakeTokens()` |
| `denylist` | `FakeRefreshTokenDenylist()` |
| `email_sender` | `FakeEmailSender()` |
| `cache` | `FakeCacheClient()` |
| `storage` | `FakeStorage()` |
| `health_probe` | `FakeHealthProbe()` |

```python
@pytest.fixture
def uow() -> FakeUnitOfWork:
    return FakeUnitOfWork()


@pytest.fixture
def denylist() -> FakeRefreshTokenDenylist:
    return FakeRefreshTokenDenylist()
```

Keep **handler assembly in the test**, or in a small per-module `handler` fixture
when several tests reuse the same wiring (this is exactly what
`tests/users/application/handlers/test_login.py` does):

```python
@pytest.fixture
def handler(uow, hasher, tokens) -> LoginCommandHandler:
    return LoginCommandHandler(uow, hasher, tokens)
```

Constructor wiring stays visible, which is the whole point of constructor
injection typed to Protocols — the test decides what to inject. Fixtures that
only one module needs (an `api` client fixture, a module's handler fixture) go in
that test file, or in a `conftest.py` under that module's test dir
(`tests/users/presentation/conftest.py`) — not in the root conftest.

## Outer-layer tests — keep them thin, never real infra

Repository, adapter and endpoint tests exist in this repo but stay small and
fake-backed:

- **Repository**: a hand-written session stand-in recording the statements the
  repo awaits (`tests/shared/infrastructure/test_repository.py`) — not a real DB.
- **Adapter**: the real thing when it's cheap and local
  (`tests/users/infrastructure/test_hasher.py`: `PasslibHasher(rounds=4)`;
  `tests/shared/infrastructure/test_conn.py`: `new_engine(DBConfig(...))` never
  connects), else a stand-in at the un-owned client.
- **Endpoint**: `TestClient` over `main.app` or a fresh `create_app(...)`, with
  the module's adapter providers overridden to the fakes above — see
  `api_tests.md`.

A real-DB integration suite (adding `aiosqlite` or `testcontainers`, schema
creation, a rollback-per-test fixture) is a deliberate infra decision: **flag it
explicitly and get buy-in**, don't slip it in.
