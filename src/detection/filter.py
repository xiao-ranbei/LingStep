import re


def is_text_content(content: object) -> bool:
    if not isinstance(content, str):
        return False
    if not content.strip():
        return False
    if len(content) > 10000:
        return False
    if not any(c.isprintable() for c in content):
        return False
    has_cjk = bool(re.search(r'[一-鿿぀-ゟ゠-ヿ]', content))
    return has_cjk


def has_cjk_chars(text: str) -> bool:
    return bool(re.search(r'[一-鿿぀-ゟ゠-ヿ]', text))
