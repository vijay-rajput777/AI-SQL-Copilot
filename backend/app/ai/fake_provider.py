"""Deterministic provider for tests and keyless local runs."""

from collections.abc import Sequence


class FakeProvider:
    name = "fake"

    def __init__(self, replies: Sequence[str] | None = None, model: str = "fake-1") -> None:
        self.model = model
        self._replies = list(replies) if replies else None
        self.calls: list[tuple[str, str]] = []

    def complete(self, system: str, user: str) -> str:
        self.calls.append((system, user))
        if self._replies is None:
            return (
                '{"sql": "SELECT 1", "explanation": "Fake reply.", "tables_used": [],'
                ' "assumptions": [], "confidence": 0.5}'
            )
        if len(self._replies) > 1:
            return self._replies.pop(0)
        return self._replies[0]
