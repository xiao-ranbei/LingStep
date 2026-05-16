from .base_client import BaseAIClient


class LocalLLMClient(BaseAIClient):
    DEFAULT_BASE_URL = "http://localhost:11434/v1"
    DEFAULT_MODEL = "qwen2.5:7b"

    def __init__(
        self,
        base_url: str | None = None,
        model: str | None = None,
        api_key: str = "not-needed",
        **kwargs,
    ):
        super().__init__(
            base_url=base_url or self.DEFAULT_BASE_URL,
            model=model or self.DEFAULT_MODEL,
            api_key=api_key,
            **kwargs,
        )

    async def health_check(self) -> bool:
        try:
            client = await self._get_client()
            url = f"{self.base_url}/models"
            response = await client.get(url)
            return response.status_code == 200
        except Exception:
            try:
                client = await self._get_client()
                response = await client.get(self.base_url)
                return response.status_code < 500
            except Exception:
                return False

    async def grammar_check(self, japanese_text: str, system_prompt: str) -> dict:
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"请检查以下日语的语法：\n{japanese_text}"},
        ]
        return await self.chat_completion(messages, temperature=0.0)
