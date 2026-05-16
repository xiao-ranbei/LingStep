from enum import Enum, auto


class AppEvent(Enum):
    CLIPBOARD_CHANGED = auto()
    LANGUAGE_DETECTED = auto()
    AI_REQUEST_START = auto()
    AI_RESPONSE_RECEIVED = auto()
    RESULT_PARSED = auto()
    UI_UPDATE = auto()
    CLIPBOARD_WRITTEN = auto()
    ERROR_OCCURRED = auto()
    BACKEND_STATUS = auto()
