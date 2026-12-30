import json
import logging
from collections.abc import AsyncIterator

import httpx

from shared.application.exceptions import Unavailable
from shared.infrastructure.config import Config
from speech.application.ports import ISummarizer, IUsage

PROMPT = '''Ти — медичний асистент. На основі транскрибованого діалогу між лікарем і пацієнтом, структуруй інформацію у вигляді медичного звіту. Витягни ключову інформацію та запиши її в наступному форматі:

- Скарги: {{основні скарги пацієнта}}
- Анамнез: {{історія хвороби або симптомів}}
- Об'єктивні дані: {{вимірювання, спостереження лікаря}}
- Діагноз (попередній): {{якщо згадано}}
- Рекомендації: {{лікування, обстеження, поради}}

Текст діалогу:
"""{text}"""

Сформуй відповідь у вигляді структурованого звіту українською мовою. Не додавай зайвих пояснень.'''  # noqa: E501


class OllamaSummarizer(ISummarizer):
    def __init__(self, config: Config, usage: IUsage, clinic: str):
        self._config = config
        self._usage = usage
        self._clinic = clinic

    async def summarize(self, text: str) -> AsyncIterator[str]:
        body = {
            "model": self._config.OLLAMA_MODEL,
            "prompt": PROMPT.format(text=text),
            # Ollama silently drops the start of a text that does not fit; Ukrainian needs about a token per 2 letters.
            "options": {"num_ctx": len(text) // 2 + 4096},
        }
        try:
            with self._usage.track(self._clinic, "summary", self._config.OLLAMA_MODEL) as used:
                async with (
                    httpx.AsyncClient(timeout=httpx.Timeout(300, connect=5)) as client,
                    client.stream("POST", f"{self._config.OLLAMA_URL}/api/generate", json=body) as response,
                ):
                    if response.is_error:
                        await response.aread()
                        raise Unavailable(msg=f"Ollama: {response.json().get('error')}")
                    async for line in response.aiter_lines():
                        part = json.loads(line)
                        if "error" in part:
                            raise Unavailable(msg=part["error"])
                        # Only the last part has them.
                        used.input = part.get("prompt_eval_count", 0)
                        used.output = part.get("eval_count", 0)
                        yield part["response"]
        except httpx.HTTPError as e:
            logging.getLogger("uvicorn.error").error("Ollama failed: %r", e)
            raise Unavailable(msg="Сервіс підсумовування (Ollama) недоступний") from e
