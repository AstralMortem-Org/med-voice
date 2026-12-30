import asyncio
import threading
import uuid
from datetime import UTC, datetime
from functools import partial

import httpx
import numpy as np
import pytest
from pydantic import SecretStr, ValidationError

from main import app
from shared.application.exceptions import Unavailable
from shared.infrastructure.config import Config
from speech.application.exceptions import ModelLoading, ModelNotFound
from speech.application.handlers import (
    CLOUD,
    GetStatusQuery,
    GetStatusQueryHandler,
    SelectModelCommand,
    SelectModelCommandHandler,
)
from speech.infrastructure import live
from speech.infrastructure import whisper as asr
from speech.infrastructure.langfuse_usage import LangfuseUsage
from speech.presentation.providers import get_engine
from tests.fakes import FakeEngine, FakeTenantUoW, make_doctor

RATE = asr.SAMPLE_RATE
URL = "/api/v1/asr"
REAL_CLIENT = httpx.AsyncClient


def seconds(*ranges):
    return [{"start": int(a * RATE), "end": int(b * RATE)} for a, b in ranges]


def test_find_cut():
    audio = np.ones(3 * RATE, np.float32)
    assert live.find_cut(audio, seconds((0, 3)), stopping=False) is None
    assert live.find_cut(audio, seconds((0, 3)), stopping=True) == 3 * RATE
    assert live.find_cut(audio, seconds((0, 1), (1.5, 2)), stopping=False) == 2 * RATE
    assert live.find_cut(audio, seconds((0, 1), (1.5, 3)), stopping=False) == 1 * RATE


def test_long_speech_is_split_at_the_quietest_point():
    audio = np.ones(25 * RATE, np.float32)
    audio[17 * RATE : 17 * RATE + 400] = 0
    assert live.find_cut(audio, seconds((0, 25)), stopping=False) == 17 * RATE
    assert live.find_cut(audio, seconds((0, 25)), stopping=True) == 17 * RATE


class FakeAsr(FakeEngine):
    is_busy = False

    def real_name(self, model):
        return model

    def price(self, model, seconds):
        return 0

    def __init__(self):
        super().__init__()
        self.heard = []

    async def transcribe(self, model, audio, language, context="", preview=False):
        if preview:
            return "..."
        self.heard.append(len(audio))
        return f"phrase {len(self.heard)}"


@pytest.fixture
def fake_asr(client, uow, monkeypatch):
    fake = FakeAsr()
    app.dependency_overrides[get_engine] = lambda: fake
    doctor, other = make_doctor("transcriptions:create"), make_doctor("patients:retrieve")
    uow.doctors.seed(doctor, other)
    fake.good, fake.forbidden = f"token:{doctor.doctor_id}", f"token:{other.doctor_id}"

    def loud_is_speech(audio, options):
        edges = np.flatnonzero(np.diff(np.concatenate([[0], np.abs(audio) > 0.1, [0]])))
        return [{"start": int(a), "end": int(b)} for a, b in edges.reshape(-1, 2)]

    monkeypatch.setattr(live, "get_speech_timestamps", loud_is_speech)
    return fake


def test_stream_returns_every_phrase_and_flushes_on_stop(client, fake_asr):
    speech = np.full(RATE, 8000, "<i2")
    audio = np.concatenate([speech, np.zeros(RATE, "<i2"), speech])
    with client.websocket_connect(f"{URL}/stream") as ws:
        ws.send_json({"token": fake_asr.good})
        assert ws.receive_json() == {"type": "ready"}
        for i in range(0, len(audio), 1600):
            ws.send_bytes(audio[i : i + 1600].tobytes())
        ws.send_text("stop")
        events = []
        while (message := ws.receive())["type"] == "websocket.send":
            events.append(message["text"])
    assert message["code"] == 1000
    assert "final" in events[-1]
    assert sum(fake_asr.heard) >= 2 * RATE


@pytest.mark.parametrize(
    "hello", ['{"token": "bad"}', '{"token": "FORBIDDEN"}', '{"token": "GOOD", "language": "xx"}', "{}", "junk"]
)
def test_stream_refuses_bad_start(client, fake_asr, hello):
    with client.websocket_connect(f"{URL}/stream") as ws:
        ws.send_text(hello.replace("GOOD", fake_asr.good).replace("FORBIDDEN", fake_asr.forbidden))
        assert ws.receive_json()["type"] == "error"
        assert ws.receive()["code"] == 1008


def test_stream_reports_engine_failure(client, fake_asr, monkeypatch):
    async def fail(*args, **kwargs):
        raise Unavailable(msg="cloud is down")

    monkeypatch.setattr(fake_asr, "transcribe", fail)
    with client.websocket_connect(f"{URL}/stream") as ws:
        ws.send_json({"token": fake_asr.good})
        ws.receive_json()
        ws.send_bytes(np.full(RATE, 8000, "<i2").tobytes())
        ws.send_text("stop")
        assert ws.receive_json() == {"type": "error", "message": "cloud is down"}


def test_only_administrators_manage_models(client, fake_asr):
    assert client.put(f"{URL}/", json={"name": "small"}).status_code == 401
    client.login("transcriptions:create")
    assert client.get(f"{URL}/").json()["active"] == "small"
    assert client.get(f"{URL}/models").status_code == 403
    assert client.put(f"{URL}/", json={"name": "small"}).status_code == 403
    client.login("models:update")
    assert client.put(f"{URL}/", json={"name": "../../etc"}).status_code == 404


async def test_choosing_a_model_affects_only_this_clinic(tenant):
    uow, engine = FakeTenantUoW(), FakeEngine()
    other = type(tenant)(slug="beta", name="Beta", asr_model="small")
    uow.tenants.seed(tenant, other)
    handler = SelectModelCommandHandler(uow, engine)
    await handler.handle(SelectModelCommand(tenant, CLOUD))
    assert tenant.asr_model == "small"  # until the new one is ready
    [(_, _, on_ready)] = engine.prepared
    await on_ready()
    assert (tenant.asr_model, other.asr_model, uow.commits) == (CLOUD, "small", 1)

    with pytest.raises(ModelNotFound):
        await handler.handle(SelectModelCommand(tenant, "../../etc"))
    engine.busy = "small"
    with pytest.raises(ModelLoading):
        await handler.handle(SelectModelCommand(tenant, "small"))


async def test_phrases_are_recognized_in_parallel(monkeypatch, tmp_path):
    engine = asr.WhisperEngine(Config(MODELS_DIR=tmp_path, WHISPER_WORKERS=2))
    together = threading.Barrier(2, timeout=5)  # breaks unless two phrases run at once

    class Model:
        def text(self, audio, language, context, beam_size):
            together.wait()
            return "ok"

    monkeypatch.setattr(engine, "_load", lambda name: Model())
    phrase = np.zeros(RATE, np.float32)
    tasks = [asyncio.create_task(engine.transcribe("small", phrase, "uk")) for _ in range(4)]
    assert await asyncio.gather(*tasks) == ["ok"] * 4
    assert not engine.is_busy


async def test_usage_report_is_per_clinic(monkeypatch):
    def row(tags, level, count, cost):
        return {
            "tags": tags, "name": "transcription", "providedModelName": "small", "level": level,
            "count_count": str(count), "sum_inputTokens": 60, "sum_outputTokens": None, "sum_totalCost": cost,
        }  # fmt: skip

    data = [row(["clinic:a"], "DEFAULT", 2, 0.5), row(["clinic:a"], "ERROR", 1, None), row([], "DEFAULT", 9, 9)]
    mock_http(monkeypatch, lambda request: httpx.Response(200, json={"data": data}))
    usage = LangfuseUsage(Config(LANGFUSE_URL=""))
    usage._url = "http://langfuse"
    [item] = await usage.report(datetime.now(UTC))
    assert (item.clinic, item.requests, item.failed, item.input, item.cost) == ("a", 3, 1, 120, 0.5)
    with usage.track("a", "summary", "m") as used:  # switched off: does nothing
        used.input = 1


async def test_model_that_is_no_longer_offered_is_not_active(tenant):
    tenant.asr_model = "removed"
    assert (await GetStatusQueryHandler(FakeEngine()).handle(GetStatusQuery(tenant))).active is None


async def test_clinics_share_one_download_and_failures_stay_separate(monkeypatch, tmp_path):
    engine = asr.WhisperEngine(Config(MODELS_DIR=tmp_path))
    loads, ready = [], []

    def load(name):
        loads.append(name)
        if name == "base":
            raise OSError("no internet")
        return object()

    async def on_ready():
        ready.append(1)

    monkeypatch.setattr(engine, "_load", load)
    a, b, c = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    for tenant_id, name in ((a, "small"), (b, "small"), (c, "base")):
        engine.prepare(tenant_id, name, on_ready)
    assert engine.pending(a) == "small"
    await asyncio.gather(*engine._tasks)
    assert sorted(loads) == ["base", "small"] and len(ready) == 2
    assert engine.error(a) is None and "no internet" in engine.error(c)
    assert engine.pending(a) is engine.pending(c) is None


def mock_http(monkeypatch, handler):
    monkeypatch.setattr(httpx, "AsyncClient", partial(REAL_CLIENT, transport=httpx.MockTransport(handler)))


async def test_cloud_retries_and_sends_wav(monkeypatch):
    requests = []

    def handler(request):
        requests.append(request)
        return httpx.Response(503) if len(requests) == 1 else httpx.Response(200, json={"text": " Добрий день "})

    async def no_sleep(_):
        pass

    mock_http(monkeypatch, handler)
    monkeypatch.setattr(asr.asyncio, "sleep", no_sleep)
    service = asr.WhisperEngine(Config(CLOUD_ASR_URL="https://asr.example.com/v1/", CLOUD_ASR_API_KEY=SecretStr("key")))
    assert await service.transcribe(CLOUD, np.zeros(RATE, np.float32), "uk") == "Добрий день"
    assert len(requests) == 2
    assert str(requests[1].url) == "https://asr.example.com/v1/audio/transcriptions"
    assert requests[1].headers["authorization"] == "Bearer key"
    assert b"RIFF" in requests[1].content


def test_cloud_must_use_https_and_key_is_not_printed():
    with pytest.raises(ValidationError):
        Config(CLOUD_ASR_URL="http://asr.example.com")
    assert "hidden" not in str(Config(CLOUD_ASR_API_KEY="hidden").model_dump())


def test_summary_streams_and_reports_errors(client, monkeypatch):
    client.login("transcriptions:create")
    mock_http(monkeypatch, lambda r: httpx.Response(200, text='{"response":"Скар"}\n{"response":"ги"}\n'))
    assert client.post(f"{URL}/summary", json={"text": "діалог"}).text == "Скарги"
    mock_http(monkeypatch, lambda r: httpx.Response(404, json={"error": "model not found"}))
    response = client.post(f"{URL}/summary", json={"text": "діалог"})
    assert response.status_code == 502 and "model not found" in response.json()["error"]["extra"]["extra_msg"]


def test_annotations_are_not_text():
    assert asr.is_annotation("[музика]") and asr.is_annotation("*кашель*")
    assert not asr.is_annotation("Болить (сильно) голова")
