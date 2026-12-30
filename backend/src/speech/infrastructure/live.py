import asyncio
import time
from collections.abc import Awaitable, Callable

import numpy as np
from faster_whisper.vad import VadOptions, get_speech_timestamps

from speech.application.handlers import CLOUD
from speech.infrastructure.whisper import SAMPLE_RATE, WhisperEngine

# A 500 ms pause ends a phrase; the padding keeps quiet word edges.
VAD = VadOptions(min_silence_duration_ms=500, speech_pad_ms=200, min_speech_duration_ms=200)
CHECK_EVERY = SAMPLE_RATE * 3 // 10
KEEP_SILENCE = SAMPLE_RATE // 2
# A phrase without pauses is split at 20 s; Whisper's own limit is 30 s.
MAX_PHRASE = SAMPLE_RATE * 20
FRAME = SAMPLE_RATE // 50


def find_cut(audio: np.ndarray, speech: list[dict], stopping: bool) -> int | None:
    """Sample where the finished phrase ends, or None if the speaker is mid-phrase."""
    limit = speech[0]["start"] + MAX_PHRASE
    # Take the last pause: when the server is busy, several phrases go in one pass.
    ends = [s["end"] for s in speech if (s["end"] < len(audio) or stopping) and s["end"] <= limit]
    if ends:
        return ends[-1]
    if len(audio) < limit:
        return None
    tail = audio[limit - MAX_PHRASE // 4 : limit].reshape(-1, FRAME)
    return limit - MAX_PHRASE // 4 + int(np.square(tail).sum(axis=1).argmin()) * FRAME


class LiveTranscriber:
    """Turns one microphone stream into final phrases and previews of the current phrase."""

    def __init__(self, engine: WhisperEngine, model: str, language: str, send: Callable[[dict], Awaitable[None]]):
        self.engine = engine
        self.model = model
        self.language = language
        self.send = send
        self.audio = np.empty(0, np.float32)
        self.context = ""
        self.recognized = 0  # samples, without previews
        self.previewed = 0
        self.preview_after = SAMPLE_RATE

    async def run(self, chunks: asyncio.Queue[bytes | None]) -> None:
        """Reads 16-bit samples until None, then finishes the remaining audio."""
        stopping = False
        while not stopping:
            new = [await chunks.get()]
            while not chunks.empty() or (new[-1] is not None and sum(map(len, new)) < CHECK_EVERY * 2):
                new.append(await chunks.get())
            stopping = new[-1] is None
            samples = np.frombuffer(b"".join(c for c in new if c), "<i2").astype(np.float32) / 32768
            self.audio = np.concatenate([self.audio, samples])
            while await self._step(stopping):
                pass

    async def _step(self, stopping: bool) -> bool:
        """Returns True if a phrase was finished, so more may follow."""
        speech = await asyncio.to_thread(get_speech_timestamps, self.audio, VAD)
        if not speech:
            self._drop(max(0, len(self.audio) - KEEP_SILENCE))
            return False
        self._drop(speech[0]["start"])
        speech = [{k: s[k] - speech[0]["start"] for k in ("start", "end")} for s in speech]

        cut = find_cut(self.audio, speech, stopping)
        if cut is not None:
            text = await self.engine.transcribe(self.model, self.audio[:cut], self.language, self.context)
            self.recognized += cut
            self._drop(cut)
            self.context = text or self.context
            await self.send({"type": "final", "text": text})
            return True

        # Previews only use spare capacity: they never delay another doctor's final text and are not worth paying for.
        if self.model != CLOUD and not self.engine.is_busy and len(self.audio) - self.previewed >= self.preview_after:
            started = time.monotonic()
            text = await self.engine.transcribe(self.model, self.audio, self.language, preview=True)
            self.previewed = len(self.audio)
            self.preview_after = max(SAMPLE_RATE, int((time.monotonic() - started) * 2 * SAMPLE_RATE))
            await self.send({"type": "partial", "text": text})
        return False

    def _drop(self, samples: int) -> None:
        if samples:
            self.audio = self.audio[samples:]
            self.previewed = 0
