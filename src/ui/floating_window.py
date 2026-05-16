from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame,
)
from PySide6.QtCore import Qt, QPoint, Signal, QTimer
from PySide6.QtGui import QCloseEvent

from src.models.state import ProcessResult, ProcessingState
from .result_display import ResultDisplay


SPINNER_FRAMES = ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"]
SPINNER_INTERVAL = 100  # ms


class FloatingWindow(QWidget):
    closed = Signal()
    open_settings = Signal()
    copy_to_clipboard = Signal(str)

    TITLE_BAR_H = 32
    MARGIN = 4
    MIN_WIDTH = 420
    MIN_HEIGHT = 120

    def __init__(self):
        super().__init__()
        self._drag_pos: QPoint | None = None
        self._collapsed = False
        self._expanded_height = 0
        self._spinner_idx = 0
        self._spinner_timer = QTimer(self)
        self._spinner_timer.timeout.connect(self._tick_spinner)
        self._setup_ui()
        self._setup_window_flags()

    def _setup_window_flags(self):
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, False)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)

    def _setup_ui(self):
        self.setMinimumWidth(self.MIN_WIDTH)
        self.setMinimumHeight(self.MIN_HEIGHT)
        self.setStyleSheet("""
            FloatingWindow {
                background: #11111b;
                border: 1px solid #45475a;
                border-radius: 12px;
            }
        """)

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(self.MARGIN, self.MARGIN, self.MARGIN, self.MARGIN)
        main_layout.setSpacing(0)

        # Title bar
        self._title_bar = QFrame()
        self._title_bar.setFixedHeight(self.TITLE_BAR_H)
        self._title_bar.setCursor(Qt.CursorShape.PointingHandCursor)
        self._title_bar.setStyleSheet("""
            QFrame {
                background: #181825;
                border-radius: 10px;
                border: none;
            }
        """)
        title_layout = QHBoxLayout(self._title_bar)
        title_layout.setContentsMargins(12, 0, 4, 0)
        title_layout.setSpacing(4)

        title = QLabel("LingStep")
        title.setStyleSheet("color: #cdd6f4; font-size: 12px; font-weight: bold; background: transparent;")
        title_layout.addWidget(title)

        # Status indicators
        self._status_ds = QLabel("DS")
        self._status_ds.setStyleSheet(
            "color: #6c7086; font-size: 10px; padding: 0 4px; background: transparent;"
        )
        self._status_local = QLabel("LLM")
        self._status_local.setStyleSheet(
            "color: #6c7086; font-size: 10px; padding: 0 4px; background: transparent;"
        )
        title_layout.addWidget(self._status_ds)
        title_layout.addWidget(self._status_local)

        # Spinner
        self._spinner_label = QLabel("")
        self._spinner_label.setFixedWidth(16)
        self._spinner_label.setStyleSheet(
            "color: #89b4fa; font-size: 12px; background: transparent;"
        )
        self._spinner_label.hide()
        title_layout.addWidget(self._spinner_label)

        # State label
        self._state_label = QLabel("就绪")
        self._state_label.setStyleSheet("color: #a6adc8; font-size: 10px; background: transparent;")
        title_layout.addWidget(self._state_label)

        title_layout.addStretch()

        # Settings button
        btn_settings = QPushButton("⚙")
        btn_settings.setFixedSize(24, 24)
        btn_settings.setStyleSheet("""
            QPushButton { color: #a6adc8; background: transparent; border: none; font-size: 12px; border-radius: 4px; }
            QPushButton:hover { background: #313244; }
        """)
        btn_settings.clicked.connect(self.open_settings.emit)
        title_layout.addWidget(btn_settings)

        # Minimize button
        btn_min = QPushButton("—")
        btn_min.setFixedSize(24, 24)
        btn_min.setStyleSheet("""
            QPushButton { color: #a6adc8; background: transparent; border: none; font-size: 12px; border-radius: 4px; }
            QPushButton:hover { background: #313244; }
        """)
        btn_min.clicked.connect(self.hide)
        title_layout.addWidget(btn_min)

        # Close button
        btn_close = QPushButton("×")
        btn_close.setFixedSize(24, 24)
        btn_close.setStyleSheet("""
            QPushButton { color: #a6adc8; background: transparent; border: none; font-size: 14px; border-radius: 4px; }
            QPushButton:hover { background: #f38ba8; color: #11111b; }
        """)
        btn_close.clicked.connect(self._on_close)
        title_layout.addWidget(btn_close)

        main_layout.addWidget(self._title_bar)

        # Result display
        self._result_display = ResultDisplay()
        self._result_display.copy_clicked.connect(self.copy_to_clipboard.emit)
        self._result_display.content_changed.connect(self._fit_to_content)
        main_layout.addWidget(self._result_display, stretch=1)

    # ── Spinner animation ──────────────────────────────────────────────

    def _tick_spinner(self):
        self._spinner_idx = (self._spinner_idx + 1) % len(SPINNER_FRAMES)
        self._spinner_label.setText(SPINNER_FRAMES[self._spinner_idx])

    def _start_spinner(self):
        self._spinner_label.show()
        self._spinner_timer.start(SPINNER_INTERVAL)

    def _stop_spinner(self):
        self._spinner_timer.stop()
        self._spinner_label.hide()

    # ── Collapse / expand ──────────────────────────────────────────────

    def _toggle_collapse(self):
        if self._collapsed:
            self._expand()
        else:
            self._collapse()

    def _collapse(self):
        if self._collapsed:
            return
        self._expanded_height = self.height()
        self._result_display.hide()
        collapsed_h = self.TITLE_BAR_H + self.MARGIN * 2 + 4
        self.setFixedHeight(collapsed_h)
        self._collapsed = True

    def _expand(self):
        if not self._collapsed:
            return
        self._result_display.show()
        self.setFixedHeight(16777215)  # QWIDGETSIZE_MAX to unlock fixed height
        self.resize(self.width(), max(self._expanded_height, self.MIN_HEIGHT))
        self._collapsed = False

    # ── Resize to content ──────────────────────────────────────────────

    def _fit_to_content(self):
        """Resize window to fit one card, capped at screen height."""
        if self._collapsed:
            return

        self._result_display.adjustSize()
        self.adjustSize()

        screen = self.screen()
        if screen is None:
            return
        avail = screen.availableGeometry()

        max_h = avail.height() - 40
        chrome_h = self.TITLE_BAR_H + self.MARGIN * 2 + 4

        card_hint = self._result_display.sizeHint().height()
        desired_h = chrome_h + card_hint

        new_h = min(desired_h, max_h)
        self.resize(self.MIN_WIDTH, new_h)
        self._expanded_height = new_h

        # Keep window within screen bounds
        current_pos = self.pos()
        if current_pos.y() + new_h > avail.bottom():
            current_pos.setY(max(avail.top(), avail.bottom() - new_h))
            self.move(current_pos)

    # ── Public interface ───────────────────────────────────────────────

    def _on_close(self):
        self.hide()
        self.closed.emit()

    def show_result(self, result: ProcessResult):
        if self._collapsed:
            self._expand()
        self._result_display.show_result(result)
        self.show()
        self.raise_()

    def set_backend_status(self, deepseek: bool | None, local: bool | None):
        if deepseek is True:
            self._status_ds.setStyleSheet(
                "color: #a6e3a1; font-size: 10px; padding: 0 4px; background: transparent;"
            )
        elif deepseek is False:
            self._status_ds.setStyleSheet(
                "color: #f38ba8; font-size: 10px; padding: 0 4px; background: transparent;"
            )

        if local is True:
            self._status_local.setStyleSheet(
                "color: #a6e3a1; font-size: 10px; padding: 0 4px; background: transparent;"
            )
        elif local is False:
            self._status_local.setStyleSheet(
                "color: #f38ba8; font-size: 10px; padding: 0 4px; background: transparent;"
            )

    def set_state(self, state: ProcessingState):
        labels = {
            ProcessingState.IDLE: "就绪",
            ProcessingState.DETECTING: "检测中",
            ProcessingState.TRANSLATING: "翻译中",
            ProcessingState.GRAMMAR_CHECKING: "语法检查中",
            ProcessingState.JAPANESE_PROCESSING: "日语处理中",
            ProcessingState.PARSING: "解析中",
            ProcessingState.WRITING_BACK: "回写中",
            ProcessingState.ERROR: "错误",
        }
        self._state_label.setText(labels.get(state, str(state)))

        if state == ProcessingState.IDLE:
            self._stop_spinner()
        else:
            self._start_spinner()

    # ── Mouse events ───────────────────────────────────────────────────

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()

    def mouseMoveEvent(self, event):
        if self._drag_pos is not None and event.buttons() == Qt.MouseButton.LeftButton:
            self.move(event.globalPosition().toPoint() - self._drag_pos)

    def mouseReleaseEvent(self, event):
        self._drag_pos = None

    def mouseDoubleClickEvent(self, event):
        # Only react to double-clicks on the title bar area
        if event.position().y() <= self.TITLE_BAR_H + self.MARGIN:
            self._toggle_collapse()

    def closeEvent(self, event: QCloseEvent):
        event.ignore()
        self.hide()
