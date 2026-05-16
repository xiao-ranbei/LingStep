import asyncio

from .deepseek_client import DeepSeekClient
from .local_client import LocalLLMClient
from .router import AIRouter


class AIServiceManager:
    def __init__(self, config: dict):
        self.config = config
        self.deepseek = DeepSeekClient(
            api_key=config["deepseek"].get("api_key", ""),
            model=config["deepseek"].get("model", "deepseek-chat"),
            timeout=config["deepseek"].get("timeout", 60),
            max_tokens=config["deepseek"].get("max_tokens", 2048),
        )
        self.local = LocalLLMClient(
            base_url=config["local"].get("base_url", "http://localhost:11434/v1"),
            model=config["local"].get("model", "qwen2.5:7b"),
            timeout=config["local"].get("timeout", 30),
            max_tokens=config["local"].get("max_tokens", 1024),
        )
        self.router = AIRouter(config, self.deepseek, self.local)
        self._status = {"deepseek": None, "local": None}

    async def startup_check(self) -> dict:
        tasks = {
            "deepseek": self.deepseek.health_check(),
            "local": self.local.health_check(),
        }
        results = {}
        for name, task in tasks.items():
            try:
                results[name] = await task
            except Exception:
                results[name] = False
        self._status = results
        return results

    @property
    def is_any_available(self) -> bool:
        return any(
            v for v in self._status.values() if v is not None
        )

    @property
    def status(self) -> dict:
        return self._status

    async def shutdown(self):
        await self.deepseek.close()
        await self.local.close()
