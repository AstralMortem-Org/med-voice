import asyncio
import io
import logging
import os
import threading
import uuid
import wave
from collections.abc import Awaitable, Callable, Iterable
from functools import partial
from pathlib import Path

import httpx
import numpy as np
from faster_whisper import WhisperModel
from huggingface_hub import snapshot_download
from prometheus_client import Histogram

from shared.application.exceptions import Unavailable
from shared.infrastructure.config import Config
from speech.application.handlers import CLOUD
from speech.application.ports import ISpeechEngine, SpeechModel

SAMPLE_RATE = 16_000
logger = logging.getLogger("uvicorn.error")
PHRASE_SECONDS = Histogram(
    "medvoice_phrase_seconds",
    "Recognition of one phrase, with the wait for a free worker",
    ["model"],
    buckets=(0.25, 0.5, 1, 2, 4, 8, 15, 30, 60),
)

# name: (label, description, repository, size in bytes)
MODELS = {
    "base": (
        "Base",
        "Лише для перевірки: в українській дуже багато помилок",
        "Systran/faster-whisper-base",
        148_000_000,
    ),
    "small": (
        "Small",
        "Для слабкого сервера, помітні помилки в українській",
        "Systran/faster-whisper-small",
        486_000_000,
    ),
    "medium": ("Medium", "Точніша, потрібен швидкий процесор", "Systran/faster-whisper-medium", 1_530_000_000),
    "large-v3-turbo": (
        "Large V3 Turbo",
        "Точна, потрібен швидкий процесор",
        "mobiuslabsgmbh/faster-whisper-large-v3-turbo",
        1_620_000_000,
    ),
    "large-v3": ("Large V3", "Найточніша, дуже повільна", "Systran/faster-whisper-large-v3", 3_090_000_000),
}


class _Whisper(WhisperModel):
    _phrase = threading.local()  # one model recognizes several phrases at once

    def encode(self, features):
        # Whisper pads every phrase to 30 s; encoding only the real length is 3-4 times faster.
        return super().encode(features[..., : self._phrase.frames])

    def text(self, audio: np.ndarray, language: str, context: str, beam_size: int) -> str:
        self._phrase.frames = min(3000, max(1024, len(audio) // 160 // 2 * 2 + 256))
        segments, _ = self.transcribe(
            audio,
            language=language,
            beam_size=beam_size,
            initial_prompt=context or None,
            condition_on_previous_text=False,
            without_timestamps=True,
        )
        return "".join(segment.text for segment in segments).strip()


def is_annotation(text: str) -> bool:
    """Whisper labels non-speech as "[музика]", "(сміх)" or "*кашель*"."""
    return text[:1] + text[-1:] in ("[]", "()", "**")


def to_wav(audio: np.ndarray) -> bytes:
    file = io.BytesIO()
    with wave.open(file, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(SAMPLE_RATE)
        wav.writeframes((audio.clip(-1, 1) * 32767).astype("<i2").tobytes())
    return file.getvalue()


class WhisperEngine(ISpeechEngine):
    # Phrases run in parallel native threads that share one copy of the model. Separate processes were
    # 20% slower and needed 2.5 times the memory.
    # shortcut: models and downloads live in this process, so the server must run one uvicorn worker;
    # move transcription to separate servers when one is not enough
    def __init__(self, config: Config):
        self._config = config
        self._loaded: dict[str, _Whisper] = {}  # every chosen model stays in memory
        self._loading: dict[str, asyncio.Task[None]] = {}
        self._pending: dict[uuid.UUID, str] = {}
        self._errors: dict[uuid.UUID, str] = {}
        self._tasks: set[asyncio.Task] = set()
        processors = os.process_cpu_count() or 2
        self._workers = config.WHISPER_WORKERS or max(2, processors // 4)
        self._threads = config.WHISPER_THREADS or max(1, processors // self._workers)
        self._free = asyncio.Semaphore(self._workers)

    @property
    def is_busy(self) -> bool:
        return self._free.locked()

    def offers(self, name: str | None) -> bool:
        return name in MODELS or (name == CLOUD and bool(self._config.CLOUD_ASR_URL))

    def real_name(self, model: str) -> str:
        return self._config.CLOUD_ASR_MODEL if model == CLOUD else model

    def price(self, model: str, seconds: float) -> float:
        return seconds / 60 * self._config.CLOUD_ASR_PRICE_PER_MINUTE if model == CLOUD else 0

    def pending(self, tenant_id: uuid.UUID) -> str | None:
        return self._pending.get(tenant_id)

    def error(self, tenant_id: uuid.UUID) -> str | None:
        return self._errors.get(tenant_id)

    async def models(self) -> list[SpeechModel]:
        return await asyncio.to_thread(self._models)

    def _models(self) -> list[SpeechModel]:
        result = []
        for name, (label, description, repository, size) in MODELS.items():
            progress = None
            if name in self._loading:
                blobs = self._config.MODELS_DIR / f"models--{repository.replace('/', '--')}" / "blobs"
                done = sum(f.stat().st_size for f in blobs.glob("*")) if blobs.exists() else 0
                progress = min(99, done * 100 // size)
            is_downloaded = progress is None and self._find(name) is not None
            result.append(SpeechModel(name, label, description, size, is_downloaded, progress))
        if self.offers(CLOUD):
            host = httpx.URL(self._config.CLOUD_ASR_URL).host
            result.append(
                SpeechModel(
                    name=CLOUD,
                    label=f"Хмарний сервіс ({self._config.CLOUD_ASR_MODEL})",
                    description=f"Аудіо пацієнтів надсилається за межі клініки: {host}",
                    size=0,
                    is_downloaded=True,
                )
            )
        return result

    def prepare(self, tenant_id: uuid.UUID, name: str, on_ready: Callable[[], Awaitable[None]]) -> None:
        self._pending[tenant_id] = name
        self._errors.pop(tenant_id, None)
        self._run(self._prepare(tenant_id, name, on_ready))

    async def _prepare(self, tenant_id: uuid.UUID, name: str, on_ready: Callable[[], Awaitable[None]]) -> None:
        try:
            await self._ensure_loaded(name)
            await on_ready()
        except Exception as e:
            logger.exception("Cannot prepare speech model %s", name)
            self._errors[tenant_id] = f"Не вдалося підготувати модель: {e}"
        finally:
            del self._pending[tenant_id]

    def warm_up(self, names: Iterable[str]) -> None:
        """Loads the models used before the restart, so the first doctor does not wait."""
        for name in names:
            if self.offers(name):
                self._run(self._warm_up(name))

    async def _warm_up(self, name: str) -> None:
        try:
            await self._ensure_loaded(name)
        except Exception:
            logger.exception("Cannot load speech model %s", name)

    def _run(self, coroutine) -> None:
        # asyncio forgets tasks that nobody references.
        task = asyncio.create_task(coroutine)
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)

    async def _ensure_loaded(self, name: str) -> None:
        if name == CLOUD or name in self._loaded:
            return
        if name not in self._loading:
            self._loading[name] = asyncio.create_task(self._load_once(name))
        await asyncio.shield(self._loading[name])  # other clinics may wait for the same model

    async def _load_once(self, name: str) -> None:
        try:
            self._loaded[name] = await asyncio.to_thread(self._load, name)
        finally:
            del self._loading[name]

    def _find(self, name: str) -> Path | None:
        try:
            path = Path(snapshot_download(MODELS[name][2], cache_dir=self._config.MODELS_DIR, local_files_only=True))
        except FileNotFoundError:
            return None
        # An interrupted download leaves the folder without some of the files.
        return path if all((path / f).exists() for f in ("model.bin", "config.json", "tokenizer.json")) else None

    def _load(self, name: str) -> _Whisper:
        path = self._find(name) or snapshot_download(
            MODELS[name][2],
            cache_dir=self._config.MODELS_DIR,
            allow_patterns=["config.json", "preprocessor_config.json", "model.bin", "tokenizer.json", "vocabulary.*"],
        )
        # shortcut: CPU only, a server with an NVIDIA card needs a CUDA image and device="cuda"
        return _Whisper(
            str(path), device="cpu", compute_type="int8", cpu_threads=self._threads, num_workers=self._workers
        )

    async def transcribe(
        self, model: str, audio: np.ndarray, language: str, context: str = "", preview: bool = False
    ) -> str:
        with PHRASE_SECONDS.labels(model).time():
            if model == CLOUD:
                text = await self._transcribe_in_cloud(audio, language)
            else:
                await self._ensure_loaded(model)
                async with self._free:
                    run = partial(self._loaded[model].text, audio, language, context, 1 if preview else 5)
                    text = await asyncio.to_thread(run)
        return "" if is_annotation(text) else text

    async def _transcribe_in_cloud(self, audio: np.ndarray, language: str) -> str:
        """Any service with the OpenAI transcription API."""
        async with httpx.AsyncClient(timeout=30) as client:
            for attempt in range(3):
                try:
                    response = await client.post(
                        f"{self._config.CLOUD_ASR_URL.rstrip('/')}/audio/transcriptions",
                        headers={"Authorization": f"Bearer {self._config.CLOUD_ASR_API_KEY.get_secret_value()}"},
                        data={"model": self._config.CLOUD_ASR_MODEL, "language": language},
                        files={"file": ("phrase.wav", to_wav(audio), "audio/wav")},
                    )
                    response.raise_for_status()
                    return response.json()["text"].strip()
                except httpx.HTTPError as e:
                    code = e.response.status_code if isinstance(e, httpx.HTTPStatusError) else None
                    if attempt == 2 or (code and code < 500 and code != 429):
                        logger.error("Cloud transcription failed: %r", e)
                        raise Unavailable(
                            msg=f"Хмарний сервіс розпізнавання недоступний ({code or 'немає зв’язку'})"
                        ) from e
                    await asyncio.sleep(attempt + 1)
