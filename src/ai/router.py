from enum import Enum

from .base_client import BaseAIClient
from .deepseek_client import DeepSeekClient
from .local_client import LocalLLMClient


class TaskType(Enum):
    TRANSLATION = "translation"
    GRAMMAR_CHECK = "grammar_check"


class AIRouter:
    def __init__(
        self,
        config: dict,
        deepseek_client: DeepSeekClient,
        local_client: LocalLLMClient,
    ):
        self.config = config
        self.deepseek = deepseek_client
        self.local = local_client
        self.routing = config.get("routing", {})
        self.fallback_enabled = self.routing.get("fallback_enabled", True)

    async def get_client(self, task: TaskType) -> BaseAIClient:
        preferred = self.routing.get(
            task.value,
            "deepseek" if task == TaskType.TRANSLATION else "local",
        )
        primary = self.deepseek if preferred == "deepseek" else self.local

        if await primary.health_check():
            return primary

        if self.fallback_enabled:
            fallback = self.local if preferred == "deepseek" else self.deepseek
            if await fallback.health_check():
                return fallback

        raise RuntimeError(f"All AI backends unavailable for task: {task.value}")

    def get_backend_name(self, task: TaskType) -> str:
        preferred = self.routing.get(
            task.value,
            "deepseek" if task == TaskType.TRANSLATION else "local",
        )
        return preferred
