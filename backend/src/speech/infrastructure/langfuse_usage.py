import json
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime

import httpx
from langfuse import Langfuse, propagate_attributes
from opentelemetry.sdk.trace import TracerProvider

from shared.application.exceptions import Unavailable
from shared.infrastructure.config import Config
from speech.application.ports import IUsage, UsageRow, Used

TAG = "clinic:"


class LangfuseUsage(IUsage):
    def __init__(self, config: Config):
        self._url = config.LANGFUSE_URL.rstrip("/")
        self._auth = (config.LANGFUSE_PUBLIC_KEY, config.LANGFUSE_SECRET_KEY.get_secret_value())
        # Sends in the background: a slow or stopped Langfuse does not delay doctors.
        self._client = (
            Langfuse(
                public_key=self._auth[0],
                secret_key=self._auth[1],
                base_url=self._url,
                tracer_provider=TracerProvider(),  # its own, so that traces of requests never go to Langfuse
            )
            if self._url
            else None
        )

    @property
    def is_enabled(self) -> bool:
        return self._client is not None

    @contextmanager
    def track(self, clinic: str, name: str, model: str) -> Iterator[Used]:
        used = Used()
        if self._client is None:
            yield used
            return
        with propagate_attributes(user_id=clinic, tags=[TAG + clinic], trace_name=name):
            observation = self._client.start_observation(name=name, as_type="generation", model=model)
        try:
            yield used
        except Exception:
            used.failed = True
            raise
        finally:
            observation.update(
                usage_details={"input": used.input, "output": used.output},
                cost_details={"total": used.cost},
                level="ERROR" if used.failed else "DEFAULT",
            )
            observation.end()

    async def report(self, since: datetime) -> list[UsageRow]:
        # shortcut: Langfuse returns at most 1000 rows, ask per clinic when there are about 200 clinics
        query = {
            "view": "observations",
            "dimensions": [{"field": field} for field in ("tags", "name", "providedModelName", "level")],
            "metrics": [
                {"measure": "count", "aggregation": "count"},
                {"measure": "inputTokens", "aggregation": "sum"},
                {"measure": "outputTokens", "aggregation": "sum"},
                {"measure": "totalCost", "aggregation": "sum"},
            ],
            "filters": [],
            "fromTimestamp": since.isoformat().replace("+00:00", "Z"),
            "toTimestamp": datetime.now(UTC).isoformat().replace("+00:00", "Z"),
            "config": {"row_limit": 1000},
        }
        try:
            async with httpx.AsyncClient(timeout=15, auth=self._auth) as client:
                response = await client.get(f"{self._url}/api/public/v2/metrics", params={"query": json.dumps(query)})
                response.raise_for_status()
                data = response.json()["data"]
        except httpx.HTTPError as e:
            raise Unavailable(msg="Статистика Langfuse тимчасово недоступна") from e

        rows: dict[tuple[str, str, str], UsageRow] = {}
        for item in data:
            tags = item["tags"] if isinstance(item["tags"], list) else [item["tags"] or ""]
            clinic = next((tag.removeprefix(TAG) for tag in tags if tag.startswith(TAG)), None)
            if clinic is None:
                continue
            key = (clinic, item["name"], item["providedModelName"] or "")
            row = rows.setdefault(key, UsageRow(*key))
            count = int(item["count_count"])
            row.requests += count
            row.failed += count if item["level"] == "ERROR" else 0
            row.input += int(item["sum_inputTokens"] or 0)
            row.output += int(item["sum_outputTokens"] or 0)
            row.cost += float(item["sum_totalCost"] or 0)
        return list(rows.values())
