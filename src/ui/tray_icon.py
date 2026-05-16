from PySide6.QtWidgets import QSystemTrayIcon, QMenu
from PySide6.QtGui import QIcon, QAction
from PySide6.QtCore import Signal


class TrayIcon(QSystemTrayIcon):
    show_window = Signal()
    show_settings = Signal()
    quit_app = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_icon()
        self._setup_menu()

    def _setup_icon(self):
        # Create a simple programmatic icon
        pixmap = self._generate_icon()
        self.setIcon(QIcon(pixmap))
        self.setToolTip("LingStep - 剪贴板翻译工具")

    def _setup_menu(self):
        menu = QMenu()

        show_action = QAction("显示窗口", menu)
        show_action.triggered.connect(self.show_window.emit)
        menu.addAction(show_action)

        settings_action = QAction("设置", menu)
        settings_action.triggered.connect(self.show_settings.emit)
        menu.addAction(settings_action)

        menu.addSeparator()

        quit_action = QAction("退出", menu)
        quit_action.triggered.connect(self.quit_app.emit)
        menu.addAction(quit_action)

        self.setContextMenu(menu)
        self.activated.connect(self._on_activated)

    def _on_activated(self, reason):
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            self.show_window.emit()

    @staticmethod
    def _generate_icon():
        from PySide6.QtGui import QPixmap, QPainter, QColor, QFont
        from PySide6.QtCore import QRect

        pixmap = QPixmap(64, 64)
        pixmap.fill(QColor(0, 0, 0, 0))

        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Background circle
        painter.setBrush(QColor("#313244"))
        painter.setPen(QColor("#45475a"))
        painter.drawRoundedRect(QRect(4, 4, 56, 56), 16, 16)

        # "L" and "S" text
        painter.setPen(QColor("#cba6f7"))
        font = QFont("Arial", 18, QFont.Weight.Bold)
        painter.setFont(font)
        painter.drawText(QRect(0, 6, 64, 32), 0x0084, "LS")

        painter.end()
        return pixmap
