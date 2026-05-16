from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QScrollArea, QFrame,
)
from PySide6.QtCore import Qt, Signal, QTimer

from src.models.state import ProcessResult


class ResultDisplay(QWidget):
    copy_clicked = Signal(str)
    content_changed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._card: QFrame | None = None
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(0)

    def show_result(self, result: ProcessResult):
        if self._card:
            self.layout().removeWidget(self._card)
            self._card.deleteLater()
            self._card = None

        card = self._create_card(result)
        self._card = card
        self.layout().addWidget(card)

        # Let layout settle, then notify parent to resize
        QTimer.singleShot(0, self.content_changed.emit)

    def _create_card(self, result: ProcessResult) -> QFrame:
        task_label_map = {
            "translation": "翻译",
            "grammar_check": "语法检查",
            "japanese": "日语处理",
        }
        task_label = task_label_map.get(result.task_type, result.task_type)
        backend_label = "DeepSeek" if result.backend == "deepseek" else "本地LLM"

        card = QFrame()
        card.setFrameShape(QFrame.Shape.StyledPanel)
        card.setStyleSheet("""
            QFrame {
                background: #1e1e2e;
                border: 1px solid #45475a;
                border-radius: 8px;
                margin: 2px 0;
            }
        """)

        layout = QVBoxLayout(card)
        layout.setContentsMargins(10, 8, 10, 8)
        layout.setSpacing(4)

        header = QLabel(f"<b style='color:#cba6f7;'>{task_label}</b> &nbsp; "
                        f"<span style='color:#a6adc8;font-size:11px;'>{backend_label}</span>")
        header.setTextFormat(Qt.TextFormat.RichText)
        layout.addWidget(header)

        if result.original:
            orig = QLabel(f"<span style='color:#6c7086;'>原文:</span> "
                          f"<span style='color:#cdd6f4;'>{result.original}</span>")
            orig.setWordWrap(True)
            orig.setTextFormat(Qt.TextFormat.RichText)
            layout.addWidget(orig)

        if result.furigana:
            furi = QLabel(f"<span style='color:#6c7086;'>注音:</span> "
                          f"<span style='color:#f9e2af;font-size:13px;'>{result.furigana}</span>")
            furi.setWordWrap(True)
            furi.setTextFormat(Qt.TextFormat.RichText)
            layout.addWidget(furi)

        if result.translation:
            trans = QLabel(f"<span style='color:#6c7086;'>译文:</span> "
                           f"<span style='color:#a6e3a1;font-size:14px;'>{result.translation}</span>")
            trans.setWordWrap(True)
            trans.setTextFormat(Qt.TextFormat.RichText)
            layout.addWidget(trans)

        if result.steps:
            steps_text = ""
            for step in result.steps:
                steps_text += (
                    f"<div style='margin:2px 0;color:#bac2de;font-size:11px;'>"
                    f"  <span style='color:#89b4fa;'>{step.step}.</span> {step.description}"
                    f"  <span style='color:#f9e2af;'>[{step.grammar_point}]</span>"
                    f"</div>"
                )
            steps_label = QLabel(steps_text)
            steps_label.setWordWrap(True)
            steps_label.setTextFormat(Qt.TextFormat.RichText)
            layout.addWidget(steps_label)

        if result.error:
            err = QLabel(f"<span style='color:#f38ba8;'>{result.error}</span>")
            err.setWordWrap(True)
            err.setTextFormat(Qt.TextFormat.RichText)
            layout.addWidget(err)

        if result.translation:
            btn_row = QHBoxLayout()
            btn_row.addStretch()
            copy_btn = QPushButton("复制")
            copy_btn.setFixedSize(48, 22)
            copy_btn.setStyleSheet("""
                QPushButton {
                    background: #45475a;
                    color: #cdd6f4;
                    border: none;
                    border-radius: 4px;
                    font-size: 11px;
                }
                QPushButton:hover {
                    background: #cba6f7;
                    color: #11111b;
                }
            """)
            text_to_copy = result.translation
            copy_btn.clicked.connect(
                lambda checked=False, t=text_to_copy: self.copy_clicked.emit(t)
            )
            btn_row.addWidget(copy_btn)
            layout.addLayout(btn_row)

        return card

    def clear(self):
        if self._card:
            self.layout().removeWidget(self._card)
            self._card.deleteLater()
            self._card = None
