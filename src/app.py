import asyncio

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QTimer
import qasync

from src.utils.config import ConfigManager
from src.utils.logger import setup_logger
from src.ai.service_manager import AIServiceManager
from src.clipboard.monitor import ClipboardMonitor
from src.clipboard.writer import write_clipboard
from src.processor.engine import ProcessingEngine
from src.models.state import AppState
from src.ui.floating_window import FloatingWindow
from src.ui.main_window import MainWindow
from src.ui.tray_icon import TrayIcon


class LingStepApp:
    def __init__(self):
        self._logger = setup_logger()
        self._config = ConfigManager.instance()
        self._state = AppState()
        self._qt_app: QApplication | None = None
        self._floating: FloatingWindow | None = None
        self._main_window: MainWindow | None = None
        self._tray: TrayIcon | None = None
        self._clipboard: ClipboardMonitor | None = None
        self._ai_manager: AIServiceManager | None = None
        self._engine: ProcessingEngine | None = None

    def run(self):
        import sys

        self._qt_app = QApplication(sys.argv)
        self._qt_app.setQuitOnLastWindowClosed(False)
        self._qt_app.setApplicationName("LingStep")

        # qasync event loop
        loop = qasync.QEventLoop(self._qt_app)
        asyncio.set_event_loop(loop)

        # UI
        self._floating = FloatingWindow()
        self._main_window = MainWindow()
        self._tray = TrayIcon()

        self._tray.show_window.connect(self._show_floating)
        self._tray.show_settings.connect(self._show_settings)
        self._tray.quit_app.connect(self._quit)
        self._floating.open_settings.connect(self._show_settings)
        self._floating.copy_to_clipboard.connect(self._on_copy_to_clipboard)
        self._floating.closed.connect(self._on_floating_closed)

        self._tray.show()

        # AI services
        self._ai_manager = AIServiceManager(self._config.all)

        # Processing engine
        self._engine = ProcessingEngine(self._ai_manager, self._state)
        self._engine.set_result_callback(self._on_result)
        self._engine.set_state_callback(self._floating.set_state)

        # Clipboard monitor
        self._clipboard = ClipboardMonitor(self._config.app.get("poll_interval_ms", 500))
        self._clipboard.set_callback(self._engine.on_clipboard_changed)
        self._clipboard.start()

        # Startup health check
        QTimer.singleShot(1000, self._do_startup_check)

        # Position window: top-right corner
        screen = self._qt_app.primaryScreen()
        if screen:
            geom = screen.availableGeometry()
            self._floating.move(
                geom.right() - 440,
                geom.top() + 40,
            )

        self._floating.show()
        self._logger.info("LingStep started")
        loop.run_forever()

    def _show_floating(self):
        if self._floating:
            self._floating.show()
            self._floating.raise_()

    def _show_settings(self):
        if self._main_window:
            self._main_window.show()
            self._main_window.raise_()
            self._main_window.activateWindow()

    def _on_floating_closed(self):
        # Float closed → minimized to tray
        pass

    def _on_result(self, result):
        if self._floating:
            self._floating.show_result(result)

    def _on_copy_to_clipboard(self, text: str):
        if self._engine:
            self._engine.notify_will_write(text)
        write_clipboard(text)

    def _do_startup_check(self):
        asyncio.ensure_future(self._run_startup_check())

    async def _run_startup_check(self):
        status = await self._ai_manager.startup_check()
        self._logger.info(f"Backend status: {status}")
        if self._floating:
            self._floating.set_backend_status(
                status.get("deepseek"),
                status.get("local"),
            )
            ds_ok = status.get("deepseek", False)
            local_ok = status.get("local", False)
            if not ds_ok and not local_ok:
                from src.models.state import ProcessResult
                self._floating.show_result(ProcessResult(
                    original="",
                    translation="",
                    error="所有 AI 后端不可用。请打开设置配置 DeepSeek API Key 或启动本地 Ollama 服务。",
                ))

    def _quit(self):
        self._logger.info("Shutting down...")
        if self._clipboard:
            self._clipboard.stop()
        if self._ai_manager:
            asyncio.ensure_future(self._ai_manager.shutdown())
        if self._qt_app:
            self._qt_app.quit()
