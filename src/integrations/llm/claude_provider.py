from src.config import get_settings
from src.integrations.llm.base import LLMProvider
from src.integrations.llm.mock_provider import MockLLMProvider


class ClaudeProvider(LLMProvider):
    def __init__(self):
        self.settings = get_settings()
        self._fallback = MockLLMProvider()

    def generate(self, system_prompt: str, user_prompt: str) -> str:
        if not self.settings.anthropic_api_key:
            return self._fallback.generate(system_prompt, user_prompt)
        try:
            import httpx

            response = httpx.post(
                "https://api.anthropic.com/v1/messages",
                headers={
                    "x-api-key": self.settings.anthropic_api_key,
                    "anthropic-version": "2023-06-01",
                    "content-type": "application/json",
                },
                json={
                    "model": "claude-3-5-haiku-20241022",
                    "max_tokens": 1024,
                    "system": system_prompt,
                    "messages": [{"role": "user", "content": user_prompt}],
                },
                timeout=30.0,
            )
            response.raise_for_status()
            data = response.json()
            return data["content"][0]["text"]
        except Exception:
            return self._fallback.generate(system_prompt, user_prompt)
