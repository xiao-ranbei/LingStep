import hashlib
import sys
from typing import Callable

from PySide6.QtCore import QTimer, QObject

from .reader import read_clipboard

if sys.platform == "win32":
    import ctypes
    from ctypes import wintypes


class ClipboardMonitor(QObject):
    def __init__(self, interval_ms: int = 500):
        super().__init__()
        self._last_hash: str = ""
        self._callback: Callable[[str], None] | None = None
        self._use_event_driven = False
        self._poll_timer: QTimer | None = None

    def set_callback(self, cb: Callable[[str], None]):
        self._callback = cb

    def start(self):
        if sys.platform == "win32":
            self._use_event_driven = _try_start_event_driven(self._on_change)
        if not self._use_event_driven:
            self._start_polling()

    def _start_polling(self):
        self._poll_timer = QTimer(self)
        self._poll_timer.timeout.connect(self._check_clipboard)
        self._poll_timer.start(500)

    def _check_clipboard(self):
        try:
            current = read_clipboard()
            content_hash = hashlib.sha256(current.encode("utf-8", errors="replace")).hexdigest()
            if current and content_hash != self._last_hash:
                self._last_hash = content_hash
                if self._callback:
                    self._callback(current)
        except Exception:
            pass

    def _on_change(self, content: str | None = None):
        if content is None:
            try:
                content = read_clipboard()
            except Exception:
                return
        content_hash = hashlib.sha256(content.encode("utf-8", errors="replace")).hexdigest()
        if content and content_hash != self._last_hash:
            self._last_hash = content_hash
            if self._callback:
                self._callback(content)

    def stop(self):
        if self._poll_timer:
            self._poll_timer.stop()

    @property
    def is_event_driven(self) -> bool:
        return self._use_event_driven


# Windows event-driven clipboard listener via AddClipboardFormatListener
if sys.platform == "win32":
    WM_CLIPBOARDUPDATE = 0x031D

    _listener_instance = None

    def _try_start_event_driven(callback: Callable[[str], None]) -> bool:
        global _listener_instance
        try:
            _listener_instance = _Win32ClipboardListener(callback)
            return True
        except Exception:
            return False

    class _Win32ClipboardListener:
        def __init__(self, callback: Callable[[str], None]):
            self.callback = callback
            self._hwnd = None
            self._wnd_class = None
            self._setup()

        def _setup(self):
            WNDPROC = ctypes.WINFUNCTYPE(
                wintypes.LRESULT,
                wintypes.HWND,
                wintypes.UINT,
                wintypes.WPARAM,
                wintypes.LPARAM,
            )

            def _wnd_proc(hwnd, msg, wparam, lparam):
                if msg == WM_CLIPBOARDUPDATE:
                    try:
                        self.callback()
                    except Exception:
                        pass
                return ctypes.windll.user32.DefWindowProcW(hwnd, msg, wparam, lparam)

            self._wnd_proc_ref = WNDPROC(_wnd_proc)

            class_name = "LingStepClipboardListener"
            wnd_class = wintypes.WNDCLASSW()
            wnd_class.lpfnWndProc = self._wnd_proc_ref
            wnd_class.hInstance = ctypes.windll.kernel32.GetModuleHandleW(None)
            wnd_class.lpszClassName = class_name

            atom = ctypes.windll.user32.RegisterClassW(ctypes.byref(wnd_class))
            if not atom:
                raise OSError("RegisterClassW failed")

            self._wnd_class = class_name

            self._hwnd = ctypes.windll.user32.CreateWindowExW(
                0,
                class_name,
                "LingStep Clipboard",
                0,
                0, 0, 0, 0,
                -3,  # HWND_MESSAGE
                None,
                None,
                wnd_class.hInstance,
                None,
            )
            if not self._hwnd:
                raise OSError("CreateWindowExW failed")

            if not ctypes.windll.user32.AddClipboardFormatListener(self._hwnd):
                raise OSError("AddClipboardFormatListener failed")

else:
    def _try_start_event_driven(callback) -> bool:
        return False
