from src.config import get_settings
from src.integrations.llm.base import LLMProvider
from src.integrations.llm.mock_provider import MockLLMProvider


class OpenAIProvider(LLMProvider):
    def __init__(self):
        self.settings = get_settings()
        self._fallback = MockLLMProvider()

    def generate(self, system_prompt: str, user_prompt: str) -> str:
        if not self.settings.openai_api_key:
            return self._fallback.generate(system_prompt, user_prompt)
        try:
            import httpx

            response = httpx.post(
                "https://api.openai.com/v1/chat/completions",
                headers={"Authorization": f"Bearer {self.settings.openai_api_key}"},
                json={
                    "model": "gpt-4o-mini",
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    "temperature": 0.2,
                },
                timeout=30.0,
            )
            response.raise_for_status()
            return response.json()["choices"][0]["message"]["content"]
        except Exception:
            return self._fallback.generate(system_prompt, user_prompt)
