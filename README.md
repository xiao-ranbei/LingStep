# LingStep

桌面常驻辅助工具 — 实时监控剪贴板，自动翻译中文↔日语或进行语法检查，结果在悬浮窗中展示。

## 功能

| 复制内容 | 自动处理 | 展示 |
|---------|---------|------|
| 中文 | → 日语翻译（4步 CoT：词汇→短语→语法→润色） | 分步明细卡片 |
| 日语 | → 中文翻译（4步：词汇→逐译→语序→润色） | 分步明细卡片 |

- 悬浮窗 Always-on-Top，自动适配卡片高度
- 双击标题栏折叠/展开
- 点击"复制"按钮写回剪贴板（防重复触发）
- 系统托盘驻留，右键菜单管理

## 技术栈

- **UI**: PySide6 (Qt6) — 无边框悬浮窗、系统托盘
- **剪贴板**: Windows AddClipboardFormatListener 事件驱动 + 轮询回退
- **语言检测**: langdetect + 假名/汉字启发式增强
- **AI 双通道**: DeepSeek API（翻译）+ 本地 Ollama（可切换）
- **并发**: asyncio + qasync 事件循环

## 前置要求

- Python 3.11+
- [Ollama](https://ollama.com)（可选，用于本地模式）
- DeepSeek API Key（可选，在 [platform.deepseek.com](https://platform.deepseek.com) 获取）

## 快速开始

```bash
# 安装依赖
pip install -r requirements.txt

# 启动
python src/main.py
```

## 配置

首次启动后，通过悬浮窗标题栏 ⚙ 按钮或系统托盘右键 → 设置，配置：

- **DeepSeek API Key** — 云端翻译引擎
- **本地 LLM 地址** — Ollama 等服务（默认 `http://localhost:11434/v1`）
- **任务路由** — 翻译/语法检查可分别指定后端
- **测试连接** — 设置页内置连通性测试按钮

配置文件位置：`~/.lingstep/config.json`

## 项目结构

```
LingStep/
├── src/
│   ├── main.py              # 入口
│   ├── app.py               # 应用主控制器
│   ├── ui/                  # 悬浮窗、托盘、设置界面
│   ├── ai/                  # AI 客户端、路由、提示词、解析器
│   ├── clipboard/           # 剪贴板监听、读写
│   ├── detection/           # 语言检测、内容过滤
│   ├── processor/           # 处理引擎、翻译器
│   ├── models/              # 数据模型
│   └── utils/               # 配置管理、日志
├── config/                  # 默认配置
└── requirements.txt
```

## License

MIT
