from src.config import get_settings
from src.integrations.llm.base import LLMProvider
from src.integrations.llm.claude_provider import ClaudeProvider
from src.integrations.llm.mock_provider import MockLLMProvider
from src.integrations.llm.openai_provider import OpenAIProvider


def get_llm_provider() -> LLMProvider:
    provider = get_settings().llm_provider.lower()
    if provider == "openai":
        return OpenAIProvider()
    if provider == "claude":
        return ClaudeProvider()
    return MockLLMProvider()
