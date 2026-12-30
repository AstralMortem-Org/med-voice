import asyncio
import logging

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, status
from fastapi.responses import StreamingResponse
from pydantic import ValidationError

from clinic.application.handlers.auth import AuthenticateQuery, AuthenticateQueryHandler
from clinic.presentation.providers import TokensDep, UOWDep
from clinic.presentation.security import allow, check_permission
from shared.application.exceptions import ApplicationError
from speech.application.exceptions import ModelNotSelected
from speech.application.handlers import (
    GetStatusQuery,
    GetStatusQueryHandler,
    ListModelsQuery,
    ListModelsQueryHandler,
    SelectModelCommand,
    SelectModelCommandHandler,
    SummarizeQuery,
    SummarizeQueryHandler,
)
from speech.infrastructure.live import LiveTranscriber
from speech.infrastructure.whisper import SAMPLE_RATE
from speech.presentation.providers import EngineDep, SummarizerDep, UsageDep
from speech.presentation.schemas import AsrModelRead, AsrSelect, AsrStatus, StreamStart, SummaryCreate
from tenants.presentation.security import TenantDep, TenantUOWDep

router = APIRouter(prefix="/asr", tags=["Speech"])


@router.get("/", response_model=AsrStatus, dependencies=[allow("transcriptions:create", "models:update")])
async def get_status(tenant: TenantDep, engine: EngineDep):
    return await GetStatusQueryHandler(engine).handle(GetStatusQuery(tenant))


@router.get("/models", response_model=list[AsrModelRead], dependencies=[allow("models:update")])
async def list_models(engine: EngineDep):
    return await ListModelsQueryHandler(engine).handle(ListModelsQuery())


@router.put("/", response_model=AsrStatus, dependencies=[allow("models:update")])
async def select_model(body: AsrSelect, tenant: TenantDep, uow: TenantUOWDep, engine: EngineDep):
    """Download the model if needed and use it for the whole clinic."""
    await SelectModelCommandHandler(uow, engine).handle(SelectModelCommand(tenant, body.name))
    return await GetStatusQueryHandler(engine).handle(GetStatusQuery(tenant))


@router.post("/summary", dependencies=[allow("transcriptions:create")])
async def create_summary(body: SummaryCreate, summarizer: SummarizerDep) -> StreamingResponse:
    parts = await SummarizeQueryHandler(summarizer).handle(SummarizeQuery(body.text))
    return StreamingResponse(parts, media_type="text/plain; charset=utf-8")


@router.websocket("/stream")
async def stream(ws: WebSocket, tenant: TenantDep, uow: UOWDep, tokens: TokensDep, engine: EngineDep, usage: UsageDep):
    """
    Client: {"token", "language"}, 16 kHz mono 16-bit samples..., "stop".
    Server: "ready", "partial" and "final" events, closes when the last words are sent.
    """
    await ws.accept()
    # Read here, not from the URL: URLs end up in logs.
    try:
        start = StreamStart.model_validate_json(await asyncio.wait_for(ws.receive_text(), 10))
        doctor = await AuthenticateQueryHandler(uow, tokens).handle(AuthenticateQuery(start.token))
        check_permission(doctor, "transcriptions:create")
        model = (await GetStatusQueryHandler(engine).handle(GetStatusQuery(tenant))).active
        if model is None:
            raise ModelNotSelected(msg="Модель розпізнавання не вибрана")
    except WebSocketDisconnect:
        return
    except (ApplicationError, ValidationError, TimeoutError, KeyError) as e:
        await ws.send_json({"type": "error", "message": _message(e) or "Некоректний запит"})
        await ws.close(status.WS_1008_POLICY_VIOLATION)
        return

    # 10 minutes of audio; when full, the client keeps the rest until the server catches up.
    chunks: asyncio.Queue[bytes | None] = asyncio.Queue(6000)

    async def receive() -> None:
        while True:
            message = await ws.receive()
            if message["type"] == "websocket.disconnect":
                raise WebSocketDisconnect
            if message.get("text") == "stop":
                return await chunks.put(None)
            if data := message.get("bytes"):
                await chunks.put(data)

    await ws.send_json({"type": "ready"})
    transcriber = LiveTranscriber(engine, model, start.language, ws.send_json)
    is_connected = True
    try:
        with usage.track(tenant.slug, "transcription", engine.real_name(model)) as used:
            try:
                async with asyncio.TaskGroup() as group:
                    group.create_task(receive())
                    group.create_task(transcriber.run(chunks))
            except* WebSocketDisconnect:  # a closed page is not a failure
                is_connected = False
            finally:
                used.input = round(transcriber.recognized / SAMPLE_RATE)
                used.cost = engine.price(model, transcriber.recognized / SAMPLE_RATE)
        if is_connected:
            await ws.close()
    except* Exception as errors:
        error = errors.exceptions[0]
        logging.getLogger("uvicorn.error").error("Live transcription failed", exc_info=error)
        await ws.send_json({"type": "error", "message": _message(error) or "Збій під час розпізнавання"})
        await ws.close(status.WS_1011_INTERNAL_ERROR)


def _message(error: Exception) -> str | None:
    return error.extra.get("extra_msg") if isinstance(error, ApplicationError) else None
