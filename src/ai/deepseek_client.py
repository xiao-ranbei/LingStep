from .base_client import BaseAIClient


class DeepSeekClient(BaseAIClient):
    DEFAULT_BASE_URL = "https://api.deepseek.com"
    DEFAULT_MODEL = "deepseek-chat"

    def __init__(self, api_key: str, model: str | None = None, **kwargs):
        super().__init__(
            base_url=self.DEFAULT_BASE_URL,
            model=model or self.DEFAULT_MODEL,
            api_key=api_key,
            **kwargs,
        )

    async def health_check(self) -> bool:
        try:
            client = await self._get_client()
            url = f"{self.base_url}/models"
            headers = {"Authorization": f"Bearer {self.api_key}"}
            response = await client.get(url, headers=headers)
            return response.status_code == 200
        except Exception:
            return False

    async def translate(self, chinese_text: str, system_prompt: str) -> dict:
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"请翻译以下中文：\n{chinese_text}"},
        ]
        return await self.chat_completion(messages, temperature=0.2)
