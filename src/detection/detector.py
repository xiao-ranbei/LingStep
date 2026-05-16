import re

from langdetect import DetectorFactory, detect

DetectorFactory.seed = 0


def detect_language(text: str) -> str:
    if not isinstance(text, str) or not text.strip():
        return "other"

    # Short text: try pycld3 first
    if len(text) < 50:
        try:
            import pycld3
            result = pycld3.get_language(text)
            code = _normalize_lang_code(result.language)
            if code != "other":
                return code
        except (ImportError, Exception):
            pass

    # Long text / fallback: langdetect
    try:
        lang = detect(text)
        return _normalize_lang_code(lang)
    except Exception:
        return "other"


def enhanced_detect(text: str) -> str:
    base_lang = detect_language(text)

    if base_lang.startswith("zh") and _has_kana(text):
        return "ja"

    if base_lang == "ja" and not _has_kana(text) and _has_hanzi(text):
        return "zh-cn"

    return base_lang


def _has_kana(text: str) -> bool:
    return bool(re.search(r'[぀-ゟ゠-ヿ]', text))


def _has_hanzi(text: str) -> bool:
    return bool(re.search(r'[一-鿿]', text))


def _normalize_lang_code(code: str) -> str:
    mapping = {
        "ja": "ja",
        "zh-cn": "zh-cn",
        "zh-tw": "zh-tw",
        "zh": "zh-cn",
    }
    return mapping.get(code, "other")
