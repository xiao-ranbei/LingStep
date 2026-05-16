import pyperclip


def write_clipboard(text: str):
    try:
        pyperclip.copy(text)
    except Exception as e:
        raise RuntimeError(f"Failed to write to clipboard: {e}")
