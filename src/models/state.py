from dataclasses import dataclass, field
from enum import Enum


class ProcessingState(Enum):
    IDLE = "idle"
    DETECTING = "detecting"
    TRANSLATING = "translating"
    GRAMMAR_CHECKING = "grammar_checking"
    JAPANESE_PROCESSING = "japanese_processing"
    PARSING = "parsing"
    WRITING_BACK = "writing_back"
    ERROR = "error"


class AIBackend(Enum):
    DEEPSEEK = "deepseek"
    LOCAL = "local"


@dataclass
class ProcessStep:
    step: int
    description: str
    grammar_point: str


@dataclass
class ProcessResult:
    original: str = ""
    translation: str = ""
    furigana: str = ""   # Japanese text with furigana annotations
    steps: list[ProcessStep] = field(default_factory=list)
    task_type: str = ""  # "translation", "grammar_check", "japanese"
    backend: str = ""    # "deepseek" or "local"
    error: str = ""


@dataclass
class AppState:
    clipboard_content: str = ""
    detected_lang: str = ""
    last_result: ProcessResult | None = None
    processing_state: ProcessingState = ProcessingState.IDLE
    is_processing: bool = False
    deepseek_online: bool | None = None
    local_online: bool | None = None
