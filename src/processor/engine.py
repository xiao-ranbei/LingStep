import asyncio
import hashlib
from typing import Callable

from src.detection.detector import enhanced_detect
from src.detection.filter import is_text_content
from src.models.state import AppState, ProcessingState, ProcessResult
from .translator import translate
from .grammar_checker import grammar_check
from .japanese import process_japanese


class ProcessingEngine:
    def __init__(self, service_manager, state: AppState):
        self._service_manager = service_manager
        self.state = state
        self._current_task: asyncio.Task | None = None
        self._last_hash: str = ""
        self._on_result: Callable[[ProcessResult], None] | None = None
        self._on_state_change: Callable[[ProcessingState], None] | None = None

    def set_result_callback(self, cb: Callable[[ProcessResult], None]):
        self._on_result = cb

    def set_state_callback(self, cb: Callable[[ProcessingState], None]):
        self._on_state_change = cb

    def notify_will_write(self, content: str):
        """Pre-mark content hash so the next clipboard change from our own write-back is skipped."""
        self._last_hash = hashlib.sha256(
            content.encode("utf-8", errors="replace")
        ).hexdigest()

    def on_clipboard_changed(self, content: str):
        content_hash = hashlib.sha256(content.encode("utf-8", errors="replace")).hexdigest()

        if content_hash == self._last_hash:
            return
        self._last_hash = content_hash

        if self._current_task and not self._current_task.done():
            self._current_task.cancel()

        self._current_task = asyncio.ensure_future(self._process(content))

    async def _process(self, content: str):
        try:
            if self._on_state_change:
                self._on_state_change(ProcessingState.DETECTING)

            if not is_text_content(content):
                self._set_idle()
                return

            lang = enhanced_detect(content)

            if lang.startswith("zh"):
                await self._run_translation(content)
            elif lang == "ja":
                await self._run_japanese_processing(content)
            else:
                self._set_idle()
        except asyncio.CancelledError:
            pass
        except Exception as e:
            self._report_error(content, str(e))
            self._set_idle()

    async def _run_translation(self, content: str):
        if self._on_state_change:
            self._on_state_change(ProcessingState.TRANSLATING)

        try:
            result = await translate(content, self._service_manager)
            result.original = content
        except Exception as e:
            result = ProcessResult(
                original=content,
                translation="",
                task_type="translation",
                error=f"翻译失败: {e}",
            )

        if self._on_result:
            self._on_result(result)

        if self._on_state_change:
            self._on_state_change(ProcessingState.IDLE)

    async def _run_grammar_check(self, content: str):
        if self._on_state_change:
            self._on_state_change(ProcessingState.GRAMMAR_CHECKING)

        try:
            result = await grammar_check(content, self._service_manager)
            result.original = content
        except Exception as e:
            result = ProcessResult(
                original=content,
                translation="",
                task_type="grammar_check",
                error=f"语法检查失败: {e}",
            )

        if self._on_result:
            self._on_result(result)

        if self._on_state_change:
            self._on_state_change(ProcessingState.IDLE)

    async def _run_japanese_processing(self, content: str):
        if self._on_state_change:
            self._on_state_change(ProcessingState.JAPANESE_PROCESSING)

        try:
            result = await process_japanese(content, self._service_manager)
            result.original = content
        except Exception as e:
            result = ProcessResult(
                original=content,
                translation="",
                task_type="japanese",
                error=f"日语处理失败: {e}",
            )

        if self._on_result:
            self._on_result(result)

        if self._on_state_change:
            self._on_state_change(ProcessingState.IDLE)

    def _report_error(self, content: str, message: str):
        result = ProcessResult(original=content, translation="", error=message)
        if self._on_result:
            self._on_result(result)

    def _set_idle(self):
        if self._on_state_change:
            self._on_state_change(ProcessingState.IDLE)
