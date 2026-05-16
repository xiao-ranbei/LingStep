import sys

import pyperclip


def read_clipboard() -> str:
    try:
        return pyperclip.paste()
    except Exception:
        return ""


def read_clipboard_platform() -> str:
    if sys.platform == "win32":
        try:
            import win32clipboard
            win32clipboard.OpenClipboard()
            if win32clipboard.IsClipboardFormatAvailable(win32clipboard.CF_UNICODETEXT):
                data = win32clipboard.GetClipboardData(win32clipboard.CF_UNICODETEXT)
            else:
                data = ""
            win32clipboard.CloseClipboard()
            return data
        except Exception:
            return read_clipboard()
    return read_clipboard()
