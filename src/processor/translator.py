from src.ai.prompts import TRANSLATION_PROMPT
from src.ai.parser import TranslationParser
from src.ai.router import TaskType
from src.models.state import ProcessResult


async def translate(content: str, service_manager) -> ProcessResult:
    client = await service_manager.router.get_client(TaskType.TRANSLATION)
    response = await client.chat_completion(
        messages=[
            {"role": "system", "content": TRANSLATION_PROMPT},
            {"role": "user", "content": f"请翻译以下中文：\n{content}"},
        ],
        temperature=0.2,
    )
    raw = response["choices"][0]["message"]["content"]
    result = TranslationParser.parse(raw)
    result.task_type = "translation"
    result.backend = "deepseek" if "DeepSeek" in type(client).__name__ else "local"
    return result
