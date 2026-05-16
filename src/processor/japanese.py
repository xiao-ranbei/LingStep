from src.ai.prompts import JAPANESE_PROCESS_PROMPT
from src.ai.parser import TranslationParser
from src.ai.router import TaskType
from src.models.state import ProcessResult


async def process_japanese(content: str, service_manager) -> ProcessResult:
    client = await service_manager.router.get_client(TaskType.TRANSLATION)
    response = await client.chat_completion(
        messages=[
            {"role": "system", "content": JAPANESE_PROCESS_PROMPT},
            {"role": "user", "content": f"请处理以下日语文本：\n{content}"},
        ],
        temperature=0.2,
    )
    raw = response["choices"][0]["message"]["content"]
    result = TranslationParser.parse(raw)
    result.task_type = "japanese"
    result.backend = "deepseek" if "DeepSeek" in type(client).__name__ else "local"
    return result
