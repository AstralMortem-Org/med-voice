# Backend

Domain-first clean architecture + CQRS, as in the skills in `.claude/skills` (`clean-backend`, `cqrs-fastapi-pytest`). The skills describe a template; where they differ, this file wins.

- `src/shared`: kernel. `src/tenants`: clinics and registration. `src/clinic`: staff, roles, patients, records, files. `src/speech`: transcription, summaries and usage (Langfuse). `main.py` and `cli.py` compose them.
- Handlers of one aggregate share a file. Entities are plain dataclasses mapped imperatively in `infrastructure/orm.py`; ids are plain `uuid`/`int`; handlers return entities and response schemas read them.
- No Redis, Celery or S3. Langfuse gets counters only: never send it text, audio or names.

## Observability

`shared/infrastructure/observability.py`: JSON logs, traces and errors for AutoDeploy, on when it sets `OTEL_*` and `SENTRY_DSN`; metrics on `METRICS_PORT`. Plain `logging`, no structlog. No patient data in log messages, metric labels or span attributes: ids and counts only.

## Tenant isolation

- One PostgreSQL schema per clinic (`tenant_<slug>`); `platform.tenants` lists them. The host name chooses the clinic.
- Clinic tables have no schema in the metadata: the unit of work adds it with `schema_translate_map`. Raw SQL does not get it, so do not use `text()` in the clinic module.
- Tokens carry the clinic id as audience; media lives in `MEDIA_DIR/<schema>/`.
- New clinic tables need a migration in `migrations/clinic`, which `cli migrate` runs for every clinic.

## Admin panel

- `/api/v1/platform/*` exists only on `admin.BASE_DOMAIN` and only for operators (`platform.operators`): use `OPERATORS_ONLY`. Operators see totals, not medical data.
- Recordings are encrypted by `EncryptedMediaStorage`; never write to `MEDIA_DIR` directly.

## Commands

```bash
uv run ruff check && uv run ruff format --check
PYTHONPATH=src uv run lint-imports
TEST_DATABASE_URL=postgresql+asyncpg://... uv run pytest   # the database is ERASED
# After API changes:
PYTHONPATH=src uv run python -c "import json, main; print(json.dumps(main.app.openapi(), ensure_ascii=False, indent=2))" > ../gui/src/openapi.json
```
