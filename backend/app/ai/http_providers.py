"""OpenAI and Gemini providers over plain HTTPS (no vendor SDKs)."""

import httpx
from pydantic import SecretStr

from app.core.errors import LlmProviderError

_TIMEOUT = httpx.Timeout(60.0, connect=10.0)


def _post(url: str, headers: dict[str, str], payload: dict[str, object], provider: str) -> dict:  # type: ignore[type-arg]
    try:
        resp = httpx.post(url, headers=headers, json=payload, timeout=_TIMEOUT)
        resp.raise_for_status()
        return resp.json()  # type: ignore[no-any-return]
    except httpx.HTTPStatusError as exc:
        # Report status only; the body/URL may echo credentials.
        raise LlmProviderError(
            f"{provider} request failed", {"status": exc.response.status_code}
        ) from None
    except (httpx.HTTPError, ValueError):
        raise LlmProviderError(f"{provider} is unreachable or returned invalid data") from None


class OpenAIProvider:
    name = "openai"

    def __init__(self, api_key: SecretStr, model: str) -> None:
        self._key = api_key
        self.model = model

    def complete(self, system: str, user: str) -> str:
        data = _post(
            "https://api.openai.com/v1/chat/completions",
            {"Authorization": f"Bearer {self._key.get_secret_value()}"},
            {
                "model": self.model,
                "temperature": 0,
                "response_format": {"type": "json_object"},
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
            },
            "openai",
        )
        try:
            return str(data["choices"][0]["message"]["content"])
        except (KeyError, IndexError, TypeError):
            raise LlmProviderError("openai returned an unexpected response shape") from None


class GeminiProvider:
    name = "gemini"

    def __init__(self, api_key: SecretStr, model: str) -> None:
        self._key = api_key
        self.model = model

    def complete(self, system: str, user: str) -> str:
        data = _post(
            f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent",
            {"x-goog-api-key": self._key.get_secret_value()},
            {
                "systemInstruction": {"parts": [{"text": system}]},
                "contents": [{"role": "user", "parts": [{"text": user}]}],
                "generationConfig": {"temperature": 0, "responseMimeType": "application/json"},
            },
            "gemini",
        )
        try:
            return str(data["candidates"][0]["content"]["parts"][0]["text"])
        except (KeyError, IndexError, TypeError):
            raise LlmProviderError("gemini returned an unexpected response shape") from None
