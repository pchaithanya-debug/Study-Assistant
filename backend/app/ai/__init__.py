from ..core.config import settings
from .provider import AIProvider
from .llm_providers import GeminiProvider, OllamaProvider
from .rule_provider import RuleBasedProvider

_PROVIDER: AIProvider | None = None


def get_ai_provider() -> AIProvider:
    global _PROVIDER
    if _PROVIDER is None:
        _PROVIDER = _create_provider()
    return _PROVIDER


def _create_provider() -> AIProvider:
    choice = (settings.AI_PROVIDER or "gemini").strip().lower()
    if choice == "ollama":
        return OllamaProvider()
    if choice == "gemini":
        return GeminiProvider()
    if choice == "mock":
        return RuleBasedProvider()
    return GeminiProvider()


def reset_provider():
    global _PROVIDER
    _PROVIDER = None


def ai_available() -> bool:
    p = get_ai_provider()
    return p.name != "mock"
