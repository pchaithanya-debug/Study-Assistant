from abc import ABC, abstractmethod


class AIProvider(ABC):
    name: str = "base"

    @abstractmethod
    def chat(self, system: str, user: str, max_tokens: int = 1500) -> str:
        """Return a plain text assistant reply."""

    @abstractmethod
    def generate_json(self, system: str, user: str, schema_hint: str) -> dict | None:
        """Return structured JSON (a dict) or None if the provider cannot produce valid output."""
