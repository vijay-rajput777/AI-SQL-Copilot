"""Provider-agnostic LLM interface. Providers return raw text; parsing lives in the service."""

from typing import Protocol


class LlmProvider(Protocol):
    name: str
    model: str

    def complete(self, system: str, user: str) -> str:
        """Send one prompt and return the model's raw text reply."""
        ...
