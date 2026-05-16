from .filter import is_text_content


def validate_detection(text: str, lang: str) -> bool:
    if not is_text_content(text):
        return False
    if lang not in ("zh-cn", "zh-tw", "ja"):
        return False
    return True
