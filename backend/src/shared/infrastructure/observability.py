"""Logs, traces and errors for AutoDeploy. It sets OTEL_* and SENTRY_*; without them only the logs remain.

Patient data must not get in here: names appear in addresses (?search=...), so query strings are cut everywhere.
"""

import json
import logging
import os
import sys
from datetime import UTC, datetime
from typing import Any

import sentry_sdk
from fastapi import FastAPI
from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor
from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from sqlalchemy.ext.asyncio import AsyncEngine


def _trace_ids() -> dict[str, str]:
    context = trace.get_current_span().get_span_context()
    if not context.is_valid:
        return {}
    return {"trace_id": trace.format_trace_id(context.trace_id), "span_id": trace.format_span_id(context.span_id)}


class JsonFormatter(logging.Formatter):
    """One object per line, with the names that AutoDeploy reads."""

    def format(self, record: logging.LogRecord) -> str:
        line = {
            "timestamp": datetime.fromtimestamp(record.created, UTC).isoformat(),
            "level": record.levelname.lower(),
            "logger": record.name,
            "message": record.getMessage(),
            **_trace_ids(),
        }
        if record.exc_info:
            line["exception"] = self.formatException(record.exc_info)
        return json.dumps(line, ensure_ascii=False)


def _cut_query(record: logging.LogRecord) -> bool:
    if isinstance(record.args, tuple):
        record.args = tuple(arg.split("?")[0] if isinstance(arg, str) else arg for arg in record.args)
    return True


def configure_logging() -> None:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    logging.basicConfig(handlers=[handler], level=logging.WARNING, force=True)
    logging.getLogger("uvicorn").setLevel(logging.INFO)
    logging.getLogger("uvicorn.access").addFilter(_cut_query)


def clean_event(event: Any, hint: Any = None) -> Any:
    if request := event.get("request"):
        event["request"] = {key: request[key] for key in ("method", "url") if key in request}
    event.setdefault("contexts", {}).setdefault("trace", {}).update(_trace_ids())
    return event


def configure_errors() -> None:
    if os.getenv("SENTRY_DSN"):
        sentry_sdk.init(before_send=clean_event, include_local_variables=False, max_request_body_size="never")


def _hide_query(span: trace.Span, scope: dict[str, Any]) -> None:
    for name in ("http.url", "http.target"):
        span.set_attribute(name, scope["path"])


def instrument(app: FastAPI, engine: AsyncEngine, provider: TracerProvider) -> None:
    FastAPIInstrumentor.instrument_app(
        app,
        tracer_provider=provider,
        server_request_hook=_hide_query,
        excluded_urls="api/health",
        exclude_spans=["receive", "send"],  # live transcription has thousands of messages
    )
    HTTPXClientInstrumentor().instrument(tracer_provider=provider)
    SQLAlchemyInstrumentor().instrument(engine=engine.sync_engine, tracer_provider=provider)


def configure_tracing(app: FastAPI, engine: AsyncEngine) -> None:
    if os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT"):
        provider = TracerProvider()
        provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter()))
        instrument(app, engine, provider)
