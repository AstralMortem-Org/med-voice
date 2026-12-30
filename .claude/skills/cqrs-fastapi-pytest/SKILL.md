---
name: cqrs-fastapi-pytest
description: Write production-ready pytest tests for THIS repo — the domain-first clean-architecture + CQRS FastAPI backend under src/ (src/shared kernel + modules such as src/users, src/health). Covers domain entities, value objects and domain DTOs (pure unit tests), command/query handlers (the use cases) with hand-written fakes for the ports and factories as the single source of test data, plus the thin outer-layer tests — HTTP endpoints via create_app + dependency_overrides, SQLAlchemy repository mapping with a fake session, infra adapters (hasher, engine config, observability). Use whenever the user asks to write, add, review, or fix tests for a handler, use case, entity, value object, domain DTO, repository, adapter or endpoint here. Trigger on "write tests for this handler", "test my command/query", "test this entity/value object", "test this endpoint", "test the repository", "add pytest for this", or "set up conftest/fakes/factories".
---

# Production-ready pytest for this repo

Write tests a reviewer here would approve: fast, isolated, deterministic, and
covering the failure paths — not just the happy path. This skill is tuned to
**this repository's actual code and conventions**; where it and the live code
ever disagree, the live code wins — read it first. `tests/README.md` is the
short, authoritative statement of the same conventions.

## What this repo tests

The suite mirrors `src/` **module by module, layer by layer** — but only where
behaviour lives:

1. **Domain** — every method on entities, value objects, and domain DTOs. Pure
   `def` tests: construct and assert, no fakes.
2. **Application handlers** — the command and query use cases. `async def` tests
   that inject fakes for the ports. **This is where most of the effort goes.**
3. **Thin outer-layer tests**, one or two per behaviour that the handlers can't
   prove:
   - **infrastructure** — a repository's ORM↔entity mapping / statement with a
     fake session (`tests/shared/infrastructure/test_repository.py`), an adapter
     against its real cheap backend (`tests/users/infrastructure/test_hasher.py`
     runs real bcrypt at 4 rounds), config/engine wiring
     (`tests/shared/infrastructure/test_conn.py`, `test_config.py`),
     observability (`test_observability.py`);
   - **presentation** — exception mapping + the boot guard
     (`tests/shared/presentation/test_exceptions.py`), middleware via a tiny app
     + `TestClient` (`test_middleware.py`), and HTTP endpoints through
     `create_app(...)` + `app.dependency_overrides` (see `references/api_tests.md`).

Business rules are **not** re-tested in outer layers — those tests prove wiring
(status codes, mapping, auth, overrides). No real Postgres/Redis: there is no
integration suite, and `aiosqlite`/`testcontainers` are not installed. Adding one
is a deliberate infra decision — flag it, don't slip it in.

## Facts about THIS repo you must not get wrong

Load-bearing and easy to assume wrong (a generic CQRS template gets these
backwards):

- **One import root, module-first.** `pythonpath = ["src"]`, so imports are
  `from users.application.handlers.login import LoginCommandHandler`,
  `from shared.domain.exceptions import ValidationError` — no `src.`/`app.`
  prefix. Test helpers import as `from tests import factories as f` /
  `from tests.fakes import …`.
- **No mediator/bus.** Endpoints and tests call the handler directly.
- **One entrypoint name for both.** `CommandHandler` and `QueryHandler`
  (`shared/application/handlers.py`) both expose **`async def handle(cmd|query)`**
  — call `await h.handle(...)` on either.
- **No domain events, no event publisher.** The write-side contract is: state
  change + the UoW counters (`entered`/`commits`/`flushes`/`rollbacks`) + external
  side effects + raised exception. Never write event-emission assertions.
- **Per-module UoW.** The shared `IUnitOfWork` has no repositories; `users`
  handlers take `IUserUnitOfWork` (adds `.users`). `FakeUnitOfWork` implements
  `IUserUnitOfWork`. Reads and writes go through the same UoW.
- **Not every handler commits.** `register`, `update_profile`, `change_password`,
  `confirm_email`, `confirm_password_reset` commit; `login`, `refresh`,
  `request_email_verification`, `request_password_reset` and the
  `GetCurrentUser` query open the UoW but **never commit** — assert
  `commits == 0` on their happy paths too. `logout` takes no UoW at all. Read
  the handler before asserting.
- **`IHasher` is async.** `await hasher.hash(...)` / `await hasher.verify(...)`;
  `verify(plain, None)` is the dummy timing check and returns `False`.
  `FakeHasher` records `verify_calls`, so you can assert the dummy check ran.
- **Fakes, not mocks, at owned ports.** The in-memory fakes live in
  `tests/fakes/` (`FakeUnitOfWork` + `FakeUserRepository`, `FakeHasher` +
  `fake_digest`, `FakeTokens`, `FakeRefreshTokenDenylist`, `FakeEmailSender`,
  `FakeCacheClient`, `FakeStorage`, `FakeHealthProbe`) and are exposed as
  fixtures in `tests/conftest.py`. `unittest.mock` is reserved for un-owned
  boundaries only — prefer a tiny hand-written stand-in (like the `_Session` in
  `test_repository.py`) over `MagicMock`.
- **Test data has one source of truth: `tests/factories/`.** Build every
  entity/DTO/command with a `make_*` (`from tests import factories as f`); never
  inline a field list or copy a builder. Canonical constants live there too
  (`f.USER_ID`, `f.OTHER_USER_ID`, `f.EMAIL`, `f.PASSWORD`, `f.FIRST_NAME`,
  `f.LAST_NAME`). `factory-boy` is **not** used — don't introduce it.
- **`asyncio_mode = "auto"`** — write `async def test_…`, never
  `@pytest.mark.asyncio`, never spin your own loop.
- **The password fakery round-trips.** `FakeHasher.hash`/`verify` use
  `fake_digest` (a trivial prefix scheme), and `f.make_user(password=…)` hashes
  with the same `fake_digest`, so a seeded user verifies against its plaintext
  without bcrypt. Pass `hashed_password=` to control the stored digest directly.
- **Every dir is a package** (`__init__.py`). Keep it that way when you add
  subdirectories; test files mirror the source path
  (`src/users/domain/entities.py` → `tests/users/domain/test_entities.py`;
  `src/users/application/handlers/login.py` →
  `tests/users/application/handlers/test_login.py`).

## Step 0 — Read before you write

Never generate tests from a file name. Read the actual code first.

1. Read the unit under test in full (handler, entity, value object, DTO,
   adapter, endpoint).
2. Read its collaborators: the `Command`/`Query` (+ its `*ResultDTO`) in
   `<module>/application/{commands,queries}.py`, the entities/VOs it touches,
   the repository **Protocol** (`<module>/domain/repository.py`), the ports it
   depends on (`<module>/application/ports/`, `shared/application/ports/`), and
   the exceptions it raises (`shared/domain/exceptions.py`,
   `shared/application/exceptions.py`, `<module>/application/exceptions.py`).
3. Find how dependencies reach the unit — always **constructor injection typed as
   a Protocol**. That tells you exactly which fake to inject. For an endpoint,
   find the provider in `<module>/presentation/providers.py` to override.
4. Read the nearest existing sibling test and match its style.

## Step 1 — Pick the test type by layer

Map the unit to exactly one primary test type. Don't push a rule up a layer (no
handler test for a rule that belongs in an entity/VO; no API test for a rule that
belongs in a handler).

| Unit under test | Test type | Substitute collaborators with | Lives in | Reference |
|---|---|---|---|---|
| Domain entity / value object / domain DTO | Pure unit (`def`) | nothing — construct & assert | `tests/<module>/domain/` (`tests/shared/domain/` for kernel types) | `domain_tests.md` |
| Command handler (write side) | Unit (`async def`) | `FakeUnitOfWork` (+ `FakeHasher`, `FakeTokens`, `FakeRefreshTokenDenylist`, `FakeEmailSender`, `FakeCacheClient`, `FakeStorage` as needed) | `tests/<module>/application/handlers/` | `command_handler_tests.md` |
| Query handler (read side) | Unit (`async def`) | `FakeUnitOfWork` / the module's port fake (`FakeHealthProbe`) | `tests/<module>/application/…` | `query_handler_tests.md` |
| SQLAlchemy repository | Unit, fake session | a tiny `_Session` stand-in recording statements; ORM instances or `SimpleNamespace` rows | `tests/<module>/infrastructure/` (base repo: `tests/shared/infrastructure/`) | below + `api_tests.md` §2 |
| Infra adapter / facade (hasher, JWT, denylist, cache, storage, engine) | Unit | the real cheap backend (bcrypt at 4 rounds, `DBConfig`) or a stand-in for the un-owned client (redis, boto3, httpx transport) | `tests/<module>/infrastructure/` | below |
| HTTP endpoint / auth deps / error mapping | App-level (`def`, sync `TestClient`) | `app.dependency_overrides` on the module's `providers.py` adapter factories → fakes | `tests/<module>/presentation/` (`tests/shared/presentation/` for plumbing) | `api_tests.md` |

The **command-handler unit test is the highest-value test here** — it's where the
use-case rules live. Spend the most care there, and also test the private methods
directly as the existing handler tests do (e.g. `test_login.py` exercises
`_get_user`, `_verify_user`, `_issue_tokens` in their own `Test…` classes).

### Repository and adapter tests — keep them small

- **Repositories**: assert what the code you wrote decides — ORM→entity mapping
  (VOs rewrapped), entity→ORM mapping, the filter a finder builds — not that
  Postgres works. Feed a hand-written session stand-in exposing just the awaited
  methods the repo calls (`scalar`, `scalars`, `add`, `flush`, …) and record the
  statements; inspect them with `stmt.compile().params`. The base-repo pattern is
  `tests/shared/infrastructure/test_repository.py`. `map_to_entity`/`map_to_model`
  are plain methods — call them with an ORM instance (`UserORM(...)`) directly.
- **Adapters**: if the backend is cheap and local, use it for real
  (`PasslibHasher(rounds=4)` in `test_hasher.py`; `new_engine(DBConfig(...))`
  never connects, so `test_conn.py` inspects the pool). Otherwise put a stand-in
  at the un-owned edge (a fake redis client object, an `httpx.MockTransport`) and
  assert the adapter's translation — keys built, TTLs passed, errors mapped to
  the port's contract (`JWTTokens.decode` → `InvalidToken`/`ExpiredToken`).
- Use `# type: ignore[arg-type]` only where a stand-in is passed for a typed
  client (as the existing infra tests do) — never in production code.

## Step 2 — Apply the conventions

- **AAA structure**, blank line between sections. No assertions in Arrange.
- **Behavioral names.** `test_<condition>_<expected>` (e.g.
  `test_wrong_password_raises_invalid_credentials`,
  `test_valid_credentials_returns_tokens_without_committing`). Group cases in
  `class Test<Method>:`; methods are `async def` for handlers, plain `def` for
  domain and `TestClient` tests.
- **`asyncio_mode = "auto"`** — no `@pytest.mark.asyncio`.
- **Build data with the factories** — `f.make_user(is_active=False)`,
  `f.make_login_command(email=f.EMAIL)`, canonical ids like `f.USER_ID`. Override
  only the field under test.
- **Seed through the fake's public API** (`uow.users.seed(...)`,
  `tokens.register(...)`, `await denylist.revoke(...)`, `await cache.set(...)`) —
  never poke `._rows`/`._store`.
- **Cover the failure modes.** For every handler: not-found (`UserNotFound`),
  auth (`InvalidCredentials`, `InvalidToken`), domain-rule violation — and on
  every failure assert **nothing persisted and `uow.commits == 0`** (and
  `uow.rollbacks == 1` when the handler raised *inside* the context).
- **Assert the transaction.** It entered its context → `uow.entered == 1`. A
  committing success → `uow.commits == 1` (usually `flushes == 0`). A
  read/verify-only handler → `uow.commits == 0` even on success.
- **Deterministic.** Fixed ids from the factories; mint tokens via
  `FakeTokens.register`/the `create_*` methods; control time by monkeypatching
  `shared.domain.clock.now` where a test asserts on time.
  `FakeCacheClient` ignores TTLs deliberately.
- **Parametrize edge cases** with `pytest.param(..., id=...)` (see the `Email`
  tests); don't copy-paste near-identical tests. Use `pytest.approx` for floats
  and identity (`is`) for enums.

## Step 3 — Write the tests

Read the reference for the layer, then follow its template. Each contains
complete, copy-adaptable code grounded in this repo's real code:

- `references/conftest.md` — the pytest config, the `tests/` package layout, and
  the `conftest.py` fixtures. **Read first for any new test module.**
- `references/fakes_and_factories.md` — the existing `tests/fakes/` fakes and
  `tests/factories/` builders: what each exposes, how the factories are the
  single source of truth, and how to extend both when you add a module.
- `references/domain_tests.md` — pure entity / value-object / DTO tests:
  invariants, raise paths, normalization, `create()`/mutator behaviour.
- `references/command_handler_tests.md` — write-side: state change,
  `commit`/`flush` counts, side effects (tokens/denylist/email/cache/storage),
  exceptions, clean failure paths, testing private methods directly.
- `references/query_handler_tests.md` — read-side: the `.handle(query)` method,
  result/`Page` shape, not-found short-circuit, no-commit contract.
- `references/api_tests.md` — outer layers: endpoint tests through `create_app`
  + `dependency_overrides`, auth deps, error→HTTP mapping and the boot guard,
  middleware with a tiny app, repository mapping with a fake session.

## Step 4 — Self-review before finishing

- [ ] Right layer; the rule isn't pushed up a layer.
- [ ] Every async test is `async def` (no stray `@pytest.mark.asyncio`); every
      `handle(...)` and every async port call (`hasher.verify`, …) is awaited,
      and **both command and query handlers are invoked via `.handle(...)`**.
- [ ] Each command-handler test asserts the state change AND the UoW counters,
      with sibling tests for the failure modes (each asserting `commits == 0` and
      nothing persisted, unless the handler deliberately commits on failure).
- [ ] Read/verify-only handlers assert `commits == 0` on success.
- [ ] No event-publisher/bus assertions (this repo has none).
- [ ] Fakes come from `tests/fakes/` and implement the real Protocol; data is
      built via `tests/factories/` and seeded via public helpers. No `factory_boy`.
- [ ] API tests override provider factories (never handler internals) and clear
      `app.dependency_overrides` in teardown; no real DB/Redis touched.
- [ ] Ids, tokens, and time are controlled where asserted.
- [ ] The test lives at the mirroring `tests/<module>/<layer>/…` path (every dir
      a package) and matches sibling style.

Then run them: `uv run pytest -q path/to/new_tests.py` (or `uv run pytest` for
everything). Report which cases you covered and any behaviour you deliberately
left untested.
