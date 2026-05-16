from src.ai.prompts import GRAMMAR_CHECK_PROMPT
from src.ai.parser import TranslationParser
from src.ai.router import TaskType
from src.models.state import ProcessResult


async def grammar_check(content: str, service_manager) -> ProcessResult:
    client = await service_manager.router.get_client(TaskType.GRAMMAR_CHECK)
    response = await client.chat_completion(
        messages=[
            {"role": "system", "content": GRAMMAR_CHECK_PROMPT},
            {"role": "user", "content": f"请检查以下日语的语法：\n{content}"},
        ],
        temperature=0.0,
    )
    raw = response["choices"][0]["message"]["content"]
    result = TranslationParser.parse(raw)
    result.task_type = "grammar_check"
    result.backend = "local" if "Local" in type(client).__name__ else "deepseek"
    return result
