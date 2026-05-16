import asyncio

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTabWidget,
    QLabel, QLineEdit, QSpinBox, QCheckBox, QPushButton,
    QGroupBox, QFormLayout, QComboBox,
)
from PySide6.QtCore import Qt

from src.utils.config import ConfigManager


class MainWindow(QWidget):
    def __init__(self):
        super().__init__()
        self._config = ConfigManager.instance()
        self._setup_ui()
        self._load_config()

    def _setup_ui(self):
        self.setWindowTitle("LingStep 设置")
        self.setFixedSize(480, 520)
        self.setStyleSheet("""
            QWidget {
                background: #1e1e2e;
                color: #cdd6f4;
                font-size: 12px;
            }
            QTabWidget::pane {
                border: 1px solid #45475a;
                border-radius: 6px;
                background: #181825;
            }
            QTabBar::tab {
                background: #313244;
                color: #a6adc8;
                padding: 6px 16px;
                margin: 2px;
                border-radius: 4px;
            }
            QTabBar::tab:selected {
                background: #45475a;
                color: #cdd6f4;
            }
            QLineEdit {
                background: #313244;
                border: 1px solid #45475a;
                border-radius: 4px;
                padding: 4px 8px;
                color: #cdd6f4;
            }
            QComboBox {
                background: #313244;
                border: 1px solid #45475a;
                border-radius: 4px;
                padding: 4px 8px;
                color: #cdd6f4;
            }
            QSpinBox {
                background: #313244;
                border: 1px solid #45475a;
                border-radius: 4px;
                padding: 4px 8px;
                color: #cdd6f4;
            }
            QPushButton {
                background: #cba6f7;
                color: #11111b;
                border: none;
                border-radius: 4px;
                padding: 6px 16px;
                font-weight: bold;
            }
            QPushButton:hover {
                background: #b4befe;
            }
            QGroupBox {
                border: 1px solid #45475a;
                border-radius: 6px;
                margin-top: 8px;
                padding-top: 12px;
                color: #cdd6f4;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                padding: 0 6px;
            }
            QCheckBox {
                color: #cdd6f4;
            }
        """)

        layout = QVBoxLayout(self)

        tabs = QTabWidget()
        tabs.addTab(self._create_ai_tab(), "AI 配置")
        tabs.addTab(self._create_app_tab(), "应用设置")
        layout.addWidget(tabs)

        # Save button
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        save_btn = QPushButton("保存配置")
        save_btn.clicked.connect(self._save_config)
        btn_layout.addWidget(save_btn)
        layout.addLayout(btn_layout)

    def _create_ai_tab(self) -> QWidget:
        w = QWidget()
        layout = QVBoxLayout(w)

        # DeepSeek group
        ds_group = QGroupBox("DeepSeek 云 API（翻译引擎）")
        ds_form = QFormLayout(ds_group)

        self._ds_key = QLineEdit()
        self._ds_key.setEchoMode(QLineEdit.EchoMode.Password)
        ds_form.addRow("API Key:", self._ds_key)

        self._ds_model = QLineEdit()
        ds_form.addRow("Model:", self._ds_model)

        self._ds_timeout = QSpinBox()
        self._ds_timeout.setRange(10, 300)
        ds_form.addRow("超时(秒):", self._ds_timeout)

        # DeepSeek test row
        ds_test_row = QHBoxLayout()
        self._ds_test_btn = QPushButton("测试连接")
        self._ds_test_btn.setFixedSize(80, 26)
        self._ds_test_btn.setStyleSheet("""
            QPushButton {
                background: #45475a; color: #cdd6f4; border: none;
                border-radius: 4px; font-size: 11px; font-weight: normal;
            }
            QPushButton:hover { background: #89b4fa; color: #11111b; }
        """)
        self._ds_test_btn.clicked.connect(self._test_deepseek)
        ds_test_row.addWidget(self._ds_test_btn)
        self._ds_status = QLabel("")
        self._ds_status.setStyleSheet("color: #6c7086; font-size: 11px; background: transparent;")
        ds_test_row.addWidget(self._ds_status)
        ds_test_row.addStretch()
        ds_form.addRow("", ds_test_row)

        layout.addWidget(ds_group)

        # Local LLM group
        local_group = QGroupBox("本地 LLM（语法检查引擎）")
        local_form = QFormLayout(local_group)

        self._local_url = QLineEdit()
        local_form.addRow("Base URL:", self._local_url)

        self._local_model = QLineEdit()
        local_form.addRow("Model:", self._local_model)

        self._local_timeout = QSpinBox()
        self._local_timeout.setRange(10, 120)
        local_form.addRow("超时(秒):", self._local_timeout)

        # Local LLM test row
        local_test_row = QHBoxLayout()
        self._local_test_btn = QPushButton("测试连接")
        self._local_test_btn.setFixedSize(80, 26)
        self._local_test_btn.setStyleSheet("""
            QPushButton {
                background: #45475a; color: #cdd6f4; border: none;
                border-radius: 4px; font-size: 11px; font-weight: normal;
            }
            QPushButton:hover { background: #89b4fa; color: #11111b; }
        """)
        self._local_test_btn.clicked.connect(self._test_local)
        local_test_row.addWidget(self._local_test_btn)
        self._local_status = QLabel("")
        self._local_status.setStyleSheet("color: #6c7086; font-size: 11px; background: transparent;")
        local_test_row.addWidget(self._local_status)
        local_test_row.addStretch()
        local_form.addRow("", local_test_row)

        layout.addWidget(local_group)

        # Routing group
        route_group = QGroupBox("任务路由")
        route_form = QFormLayout(route_group)

        self._route_trans = QComboBox()
        self._route_trans.addItems(["deepseek", "local"])
        route_form.addRow("翻译任务:", self._route_trans)

        self._route_grammar = QComboBox()
        self._route_grammar.addItems(["local", "deepseek"])
        route_form.addRow("语法检查:", self._route_grammar)

        self._route_fallback = QCheckBox("启用故障回退")
        route_form.addRow("", self._route_fallback)

        layout.addWidget(route_group)
        layout.addStretch()
        return w

    def _create_app_tab(self) -> QWidget:
        w = QWidget()
        layout = QVBoxLayout(w)

        group = QGroupBox("应用行为")
        form = QFormLayout(group)

        self._app_poll = QSpinBox()
        self._app_poll.setRange(100, 5000)
        self._app_poll.setSingleStep(100)
        self._app_poll.setSuffix(" ms")
        form.addRow("轮询间隔:", self._app_poll)

        self._app_maxlen = QSpinBox()
        self._app_maxlen.setRange(100, 50000)
        self._app_maxlen.setSingleStep(100)
        form.addRow("最大文本长度:", self._app_maxlen)

        self._app_minlen = QSpinBox()
        self._app_minlen.setRange(1, 50)
        form.addRow("最小文本长度:", self._app_minlen)

        self._app_ontop = QCheckBox("窗口置顶显示")
        form.addRow("", self._app_ontop)

        layout.addWidget(group)
        layout.addStretch()
        return w

    def _load_config(self):
        ds = self._config.deepseek
        self._ds_key.setText(ds.get("api_key", ""))
        self._ds_model.setText(ds.get("model", "deepseek-chat"))
        self._ds_timeout.setValue(ds.get("timeout", 60))

        local = self._config.local
        self._local_url.setText(local.get("base_url", "http://localhost:11434/v1"))
        self._local_model.setText(local.get("model", "qwen2.5:7b"))
        self._local_timeout.setValue(local.get("timeout", 30))

        routing = self._config.routing
        idx = self._route_trans.findText(routing.get("translation", "deepseek"))
        if idx >= 0:
            self._route_trans.setCurrentIndex(idx)
        idx = self._route_grammar.findText(routing.get("grammar_check", "local"))
        if idx >= 0:
            self._route_grammar.setCurrentIndex(idx)
        self._route_fallback.setChecked(routing.get("fallback_enabled", True))

        app = self._config.app
        self._app_poll.setValue(app.get("poll_interval_ms", 500))
        self._app_maxlen.setValue(app.get("max_text_length", 10000))
        self._app_minlen.setValue(app.get("min_text_length", 3))
        self._app_ontop.setChecked(app.get("always_on_top", True))

    def _save_config(self):
        self._config.set("deepseek.api_key", self._ds_key.text())
        self._config.set("deepseek.model", self._ds_model.text())
        self._config.set("deepseek.timeout", self._ds_timeout.value())

        self._config.set("local.base_url", self._local_url.text())
        self._config.set("local.model", self._local_model.text())
        self._config.set("local.timeout", self._local_timeout.value())

        self._config.set("routing.translation", self._route_trans.currentText())
        self._config.set("routing.grammar_check", self._route_grammar.currentText())
        self._config.set("routing.fallback_enabled", self._route_fallback.isChecked())

        self._config.set("app.poll_interval_ms", self._app_poll.value())
        self._config.set("app.max_text_length", self._app_maxlen.value())
        self._config.set("app.min_text_length", self._app_minlen.value())
        self._config.set("app.always_on_top", self._app_ontop.isChecked())

        self._config.save()
        self.hide()

    # ── AI connection tests ────────────────────────────────────────────

    def _test_deepseek(self):
        self._ds_test_btn.setEnabled(False)
        self._ds_test_btn.setText("...")
        self._ds_status.setText("测试中...")
        self._ds_status.setStyleSheet("color: #f9e2af; font-size: 11px; background: transparent;")
        asyncio.ensure_future(self._run_deepseek_test())

    async def _run_deepseek_test(self):
        from src.ai.deepseek_client import DeepSeekClient
        try:
            client = DeepSeekClient(
                api_key=self._ds_key.text(),
                model=self._ds_model.text() or "deepseek-chat",
                timeout=self._ds_timeout.value(),
            )
            ok = await client.health_check()
            await client.close()
            if ok:
                self._ds_status.setText("✓ 连接成功")
                self._ds_status.setStyleSheet("color: #a6e3a1; font-size: 11px; background: transparent;")
            else:
                self._ds_status.setText("✗ 连接失败 — 请检查 API Key")
                self._ds_status.setStyleSheet("color: #f38ba8; font-size: 11px; background: transparent;")
        except Exception as e:
            self._ds_status.setText(f"✗ 错误: {e}")
            self._ds_status.setStyleSheet("color: #f38ba8; font-size: 11px; background: transparent;")
        finally:
            self._ds_test_btn.setEnabled(True)
            self._ds_test_btn.setText("测试连接")

    def _test_local(self):
        self._local_test_btn.setEnabled(False)
        self._local_test_btn.setText("...")
        self._local_status.setText("测试中...")
        self._local_status.setStyleSheet("color: #f9e2af; font-size: 11px; background: transparent;")
        asyncio.ensure_future(self._run_local_test())

    async def _run_local_test(self):
        from src.ai.local_client import LocalLLMClient
        try:
            client = LocalLLMClient(
                base_url=self._local_url.text(),
                model=self._local_model.text() or "qwen2.5:7b",
                timeout=self._local_timeout.value(),
            )
            ok = await client.health_check()
            await client.close()
            if ok:
                self._local_status.setText("✓ 连接成功")
                self._local_status.setStyleSheet("color: #a6e3a1; font-size: 11px; background: transparent;")
            else:
                self._local_status.setText("✗ 连接失败 — 请检查 Ollama 是否运行")
                self._local_status.setStyleSheet("color: #f38ba8; font-size: 11px; background: transparent;")
        except Exception as e:
            self._local_status.setText(f"✗ 错误: {e}")
            self._local_status.setStyleSheet("color: #f38ba8; font-size: 11px; background: transparent;")
        finally:
            self._local_test_btn.setEnabled(True)
            self._local_test_btn.setText("测试连接")
