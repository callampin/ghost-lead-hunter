from abc import ABC, abstractmethod
from typing import Optional

from src.models.lead import GeminiAnalysisResult


class LLMProvider(ABC):
    @abstractmethod
    def analyze_intent(self, text: str) -> GeminiAnalysisResult:
        pass
    
    @property
    @abstractmethod
    def provider_name(self) -> str:
        pass


def get_llm_provider() -> LLMProvider:
    from os import getenv
    
    provider = getenv("LLM_PROVIDER", "gemini").lower()
    
    if provider == "openai":
        from src.brain.providers.openai_provider import OpenAIProvider
        return OpenAIProvider()
    elif provider == "claude":
        from src.brain.providers.claude_provider import ClaudeProvider
        return ClaudeProvider()
    elif provider == "minimax":
        from src.brain.providers.minimax_provider import MiniMaxProvider
        return MiniMaxProvider()
    else:
        from src.brain.providers.gemini_provider import GeminiProvider
        return GeminiProvider()
