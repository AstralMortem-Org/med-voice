import json
import logging

import httpx
from fastapi import FastAPI
from fastapi.testclient import TestClient
from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from sqlalchemy.ext.asyncio import create_async_engine

from shared.infrastructure.observability import JsonFormatter, _cut_query, clean_event, instrument


def record(*args):
    return logging.LogRecord("uvicorn.access", logging.INFO, "", 0, '%s - "%s %s"', args, None)


def test_the_patients_name_is_not_in_traces_and_logs_carry_the_trace():
    app, exporter, provider = FastAPI(), InMemorySpanExporter(), TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(exporter))
    lines = []

    @app.get("/patients")
    async def patients(search: str):
        lines.append(json.loads(JsonFormatter().format(record("ip", "GET", "/patients"))))

    instrument(app, create_async_engine("postgresql+asyncpg://nobody@localhost/none"), provider)
    try:
        assert TestClient(app).get("/patients?search=Shevchenko").status_code == 200
    finally:
        HTTPXClientInstrumentor().uninstrument()
    server = next(span for span in exporter.get_finished_spans() if span.name == "GET /patients")
    assert "Shevchenko" not in server.to_json()
    assert lines[0]["trace_id"] == f"{server.context.trace_id:032x}"
    assert lines[0]["level"] == "info"


def test_the_access_log_has_no_query():
    entry = record("ip", "GET", "/patients?search=Shevchenko")
    assert _cut_query(entry)
    assert json.loads(JsonFormatter().format(entry))["message"] == 'ip - "GET /patients"'


def test_an_error_keeps_only_the_address_of_the_request():
    request = {"method": "GET", "url": "http://a/patients", "query_string": "search=Shevchenko", "headers": {"a": "b"}}
    assert clean_event({"request": request})["request"] == {"method": "GET", "url": "http://a/patients"}


def test_metrics_know_the_route_not_the_address(client):
    from prometheus_client import generate_latest

    client.get("/api/v1/patients/?search=Shevchenko")
    text = generate_latest().decode()
    assert 'http_requests_total{handler="/api/v1/patients/"' in text
    assert "http_request_duration_highr_seconds_bucket" in text
    assert "Shevchenko" not in text
    assert httpx.codes.NOT_FOUND == client.get("/metrics").status_code  # only on its own port
