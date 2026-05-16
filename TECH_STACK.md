# LingStep 技术栈文档

> 版本：v1.0  
> 最后更新：2026-05-16  
> 项目状态：规划阶段

---

## 目录

1. [项目概述与技术选型总览](#1-项目概述与技术选型总览)
2. [编程语言及框架推荐](#2-编程语言及框架推荐)
3. [剪贴板监听方案](#3-剪贴板监听方案)
4. [语言检测实现方式](#4-语言检测实现方式)
5. [AI接口调用方案（双通道）](#5-ai接口调用方案双通道)
6. [翻译分步执行的工程化设计](#6-翻译分步执行的工程化设计)
7. [数据流架构设计](#7-数据流架构设计)
8. [系统提示词设计要点](#8-系统提示词设计要点)
9. [构建与打包方案](#9-构建与打包方案)
10. [项目目录结构建议](#10-项目目录结构建议)
11. [总结与关键技术风险评估](#11-总结与关键技术风险评估)

---

## 1. 项目概述与技术选型总览

### 1.1 项目定位

LingStep 是一款桌面常驻辅助工具，运行于系统托盘区域，在屏幕右上角显示一个始终置顶的悬浮小窗。其核心功能是**实时监控剪贴板**，对复制的中文或日文内容自动进行翻译或语法检查，并将处理结果回写至剪贴板，同时在小窗中展示处理过程明细。

### 1.2 核心需求矩阵

| 需求维度 | 关键要求 | 优先级 |
|---------|---------|--------|
| 界面 | 常驻悬浮小窗、Always-on-Top、自动换行滚动 | P0 |
| 剪贴板监控 | 事件驱动、低延迟、跨平台 | P0 |
| AI处理 | 双通道AI（DeepSeek云API翻译 + 本地LLM语法检查）、分步执行 | P0 |
| 剪贴板回写 | 自动覆盖原文为译文 | P0 |
| 性能 | 低资源占用、处理延迟<2s（不含推理） | P1 |
| 跨平台 | 至少Windows，兼顾macOS/Linux | P1 |

### 1.3 技术选型总览（推荐方案）

| 层级 | 推荐技术 | 备选方案 |
|------|---------|---------|
| 编程语言 | **Python 3.11+** | Rust, Go, C# |
| UI框架 | **PySide6 (Qt6)** | Tauri, Electron, Wails |
| 剪贴板监听 | **pyperclip + watchdog（回退）** + 平台原生API | - |
| 语言检测 | **langdetect + pycld3** 组合 | fastText, lingua |
| AI客户端 | **httpx + 双通道客户端抽象层** | openai Python SDK |
| 状态管理 | **单例模式 + asyncio事件循环** | 状态机库 |
| 打包 | **Nuitka + PyInstaller** | cx_Freeze |

---

## 2. 编程语言及框架推荐

### 2.1 编程语言对比

| 维度 | Python | Rust | Go | C# |
|------|--------|------|----|----|
| 开发效率 | ⭐⭐⭐⭐⭐ | ⭐⭐ | ⭐⭐⭐ | ⭐⭐⭐ |
| 生态（AI/LLM） | ⭐⭐⭐⭐⭐ | ⭐⭐ | ⭐⭐ | ⭐⭐ |
| 跨平台桌面UI | ⭐⭐⭐（PySide6） | ⭐⭐⭐⭐（Tauri） | ⭐⭐ | ⭐⭐⭐⭐（MAUI） |
| 二进制体积 | ⭐⭐ | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐⭐ |
| 内存占用 | ⭐⭐ | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐⭐ |
| 学习曲线 | ⭐⭐⭐⭐⭐ | ⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐⭐ |

#### 最终推荐：**Python 3.11+**

**理由：**

1. **AI/LLM 生态无可匹敌** — 本项目核心是调用本地 OpenAI 兼容 API，Python 拥有最成熟的 HTTP 客户端生态（`httpx`、`aiohttp`）和最丰富的 Prompt Engineering 工具链。
2. **快速原型与迭代** — 项目需求明确但可能存在细节调整（如提示词优化、分步策略调整），Python 的 REPL 驱动开发模式能极大加速迭代。
3. **跨平台桌面 UI 成熟** — PySide6（Qt6）在 Windows 下表现稳定，支持 Always-on-Top、透明窗口、系统托盘等全部需求。
4. **剪贴板操作生态完善** — `pyperclip`、`pyclip`、`win32clipboard` 等库覆盖三平台。
5. **打包工具成熟** — Nuitka 可将 Python 应用编译为独立 exe，性能接近原生。

> **为什么不选 Rust/Tauri？** Tauri 的前端是 Web 技术栈，本项目需要一个极简的常驻悬浮窗，引入 WebView 的开销（~30-50MB）和复杂性（IPC通信）对于这样一个轻量工具来说过于沉重。且 Rust 的 AI/LLM 生态远不如 Python 成熟。

> **为什么不选 Go？** Go 的桌面 GUI 生态薄弱（只有 Fyne、Walk 等小众方案），且缺少成熟的剪贴板事件监听库。

### 2.2 桌面UI框架对比

| 框架 | 技术栈 | 窗口体积 | Always-on-Top | 系统托盘 | 跨平台 | 学习成本 |
|------|-------|---------|---------------|---------|--------|---------|
| **PySide6** | Python + Qt6/QML | ~50MB | ✅ 原生支持 | ✅ 原生支持 | ✅ | 中等 |
| Tauri | Rust + Web前端 | ~5MB | ✅ | ✅ | ✅ | 高 |
| Electron | Node.js + Web前端 | ~150MB | ✅ | ✅ | ✅ | 中等 |
| Wails | Go + Web前端 | ~15MB | ✅ | ✅ | ✅ | 高 |
| PyQt6 | Python + Qt6 | ~50MB | ✅ | ✅ | ✅ | 中等 |

#### 最终推荐：**PySide6 (Qt for Python)**

**理由：**

1. **Qt6 原生窗口支持** — `setWindowFlags(Qt.WindowStaysOnTopHint)` 一行代码实现 Always-on-Top；`QSystemTrayIcon` 原生支持系统托盘。
2. **QML 声明式UI** — 适合构建简洁的悬浮小窗，支持自动换行（`wrapMode: Text.Wrap`）和滚动（`ScrollView`）。
3. **信号-槽机制** — 天然适合事件驱动架构，与剪贴板变更事件完美契合。
4. **LGPL 许可** — 可静态链接，商业友好。
5. **Python 原生集成** — 无需 IPC 通信，UI 线程与后台逻辑可直接共享内存。

### 2.3 后台服务与状态管理方案

#### 架构模式：**单进程事件驱动**

本项目不需要独立的"后台服务"进程。所有功能（剪贴板监听、AI调用、UI更新、剪贴板回写）运行在**同一个 Python 进程**中，通过 `asyncio` 事件循环协调。

#### 状态管理：**单例模式 + 数据类**

```python
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

class ProcessingState(Enum):
    IDLE = "idle"
    DETECTING = "detecting"
    TRANSLATING = "translating"
    GRAMMAR_CHECKING = "grammar_checking"
    WRITING_BACK = "writing_back"

@dataclass
class AppState:
    clipboard_content: str = ""
    detected_lang: str = ""
    translated_text: str = ""
    process_steps: list = field(default_factory=list)
    processing_state: ProcessingState = ProcessingState.IDLE
    is_processing: bool = False
```

#### 线程模型

```
┌─────────────────────────────────────────────┐
│               主线程 (asyncio)                │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  │
│  │ 剪贴板监听 │─▶│ 语言检测  │─▶│ AI调用   │  │
│  └──────────┘  └──────────┘  └──────────┘  │
│                      │                      │
│  ┌──────────┐  ┌────▼─────┐  ┌──────────┐  │
│  │ 剪贴板回写 │◀─│ UI更新   │◀─│ 结果解析  │  │
│  └──────────┘  └──────────┘  └──────────┘  │
└─────────────────────────────────────────────┘
```

- **UI 线程**：PySide6 的主事件循环，负责窗口渲染和用户交互。
- **工作线程**：通过 `QThread` 或 `asyncio` 的 `run_in_executor` 执行 AI HTTP 请求，避免阻塞 UI。
- **剪贴板监听线程**：独立线程运行平台原生剪贴板监听器，通过 `QTimer` 或信号桥接回主线程。

---

## 3. 剪贴板监听方案

### 3.1 推荐方案总览

| 平台 | 推荐方案 | 回退方案 |
|------|---------|---------|
| **Windows** | `win32clipboard` + `SetClipboardViewer` / `AddClipboardFormatListener` | 轮询（500ms间隔） |
| **macOS** | `NSPasteboard` 变更计数轮询（`pyobjc`） | 轮询 |
| **Linux** | `pyperclip` + `xclip`/`wl-clipboard` 轮询 | 轮询 |

### 3.2 Windows 平台详细方案

#### 推荐：`AddClipboardFormatListener` API

Windows Vista 引入的 `AddClipboardFormatListener` 是监听剪贴板变更的**最佳实践**：

```python
import ctypes
from ctypes import wintypes

# 注册剪贴板监听
HWND = ...  # 隐藏窗口的句柄
ctypes.windll.user32.AddClipboardFormatListener(HWND)

# 窗口过程处理 WM_CLIPBOARDUPDATE 消息
WM_CLIPBOARDUPDATE = 0x031D

def wnd_proc(hwnd, msg, wparam, lparam):
    if msg == WM_CLIPBOARDUPDATE:
        # 触发剪贴板内容读取
        on_clipboard_changed()
    return ctypes.windll.user32.DefWindowProcW(hwnd, msg, wparam, lparam)
```

**优点：**
- 纯事件驱动，零 CPU 开销
- 实时响应（毫秒级）
- 系统级 API，无需轮询

**实现方式：**
- 创建一个**不可见窗口**（`HWND_MESSAGE` 类型），注册为剪贴板监听器
- 通过 `ctypes` 或 `pywin32` 调用 Windows API
- 窗口消息通过 `QAbstractNativeEventFilter` 桥接到 Qt 事件循环

#### 回退方案：定时轮询

```python
import pyperclip
from PySide6.QtCore import QTimer

class ClipboardPoller:
    def __init__(self, interval_ms=500):
        self.last_content = ""
        self.timer = QTimer()
        self.timer.timeout.connect(self._check)
        self.timer.start(interval_ms)

    def _check(self):
        try:
            current = pyperclip.paste()
            if current != self.last_content:
                self.last_content = current
                self.on_changed(current)
        except:
            pass
```

### 3.3 事件驱动 vs 轮询对比分析

| 维度 | 事件驱动（AddClipboardFormatListener） | 轮询（QTimer + pyperclip） |
|------|--------------------------------------|---------------------------|
| CPU占用 | 接近 0% | 0.5%~2%（500ms间隔） |
| 响应延迟 | <10ms | 平均 250ms（500ms间隔） |
| 实现复杂度 | 中等（需调用Win32 API） | 简单 |
| 跨平台 | Windows 仅 Vista+ | 全平台 |
| 电池影响 | 无 | 轻微 |
| 可靠性 | 高（系统级） | 中（可能错过快速连续复制） |

#### 推荐策略：**混合模式**

```python
class ClipboardMonitor:
    def __init__(self):
        self._use_event_driven = False
        self._poller = None
        self._native_listener = None

    def start(self):
        if sys.platform == "win32":
            self._try_start_event_driven()
        if not self._use_event_driven:
            self._start_poller()

    def _try_start_event_driven(self):
        try:
            # 尝试注册 AddClipboardFormatListener
            self._native_listener = Win32ClipboardListener()
            self._native_listener.on_change = self._on_clipboard_change
            self._use_event_driven = True
        except Exception:
            self._use_event_driven = False
```

### 3.4 性能考量与最佳实践

1. **去重机制**：维护 `last_content_hash`（使用 `hashlib.sha256`），避免重复处理相同内容。
2. **防抖处理**：连续快速复制时，仅处理最后一次（使用 `asyncio.create_task` + 取消前一个任务）。
3. **非文本过滤**：在读取剪贴板后立即检查内容类型，跳过图片、文件等非文本内容。
4. **异常处理**：剪贴板可能被其他进程锁定，需捕获 `pyperclip.PyperclipException` 并重试。
5. **退出清理**：程序退出时调用 `ChangeClipboardChain` 或 `RemoveClipboardFormatListener` 取消注册。

---

## 4. 语言检测实现方式

### 4.1 推荐方案

#### 主方案：`langdetect` + `pycld3` 双引擎

| 库 | 优点 | 缺点 | 适用场景 |
|---|------|------|---------|
| **langdetect** | 纯Python、易安装、支持55种语言 | 对短文本准确率一般 | 主检测引擎 |
| **pycld3** | Google的Compact Language Detector v3，C++实现，速度快、准确率高 | 安装需编译工具链 | 短文本/高精度场景 |
| **fastText** | Facebook出品，准确率极高 | 模型文件~200MB | 离线部署（可选） |
| **lingua** | Rust实现，准确率最高 | 首次加载慢 | 不推荐 |

#### 推荐策略：**级联检测**

```python
from langdetect import detect, DetectorFactory
DetectorFactory.seed = 0  # 保证结果可复现

def detect_language(text: str) -> str:
    """返回 'ja', 'zh-cn', 'zh-tw', 'other'"""
    # 1. 快速过滤非文本
    if not is_text_content(text):
        return "other"

    # 2. 短文本（<50字符）优先用 pycld3
    if len(text) < 50:
        try:
            import pycld3
            result = pycld3.detect(text)
            return normalize_lang_code(result.language)
        except ImportError:
            pass

    # 3. 长文本用 langdetect
    try:
        lang = detect(text)
        return normalize_lang_code(lang)
    except Exception:
        return "other"

def normalize_lang_code(code: str) -> str:
    mapping = {
        "ja": "ja",
        "zh-cn": "zh-cn", "zh-tw": "zh-tw",
        "zh": "zh-cn",  # langdetect 返回 'zh'
    }
    return mapping.get(code, "other")
```

### 4.2 日语/中文判别的准确性考量

| 场景 | 挑战 | 解决方案 |
|------|------|---------|
| 中文文本含少量日语汉字（如"経済""電話"） | 可能误判为日语 | 检查假名（平假名/片假名）占比 |
| 日语文本含大量汉字 | 可能误判为中文 | 检查是否有假名存在 |
| 极短文本（1-3个字符） | 检测结果不可靠 | 长度<3时跳过处理 |
| 中/日混合文本 | 难以区分主语言 | 按字符类型统计占比 |

#### 增强检测逻辑

```python
import re

def has_kana(text: str) -> bool:
    """检查是否包含假名（平假名或片假名）"""
    return bool(re.search(r'[\u3040-\u309F\u30A0-\u30FF]', text))

def has_hanzi(text: str) -> bool:
    """检查是否包含汉字"""
    return bool(re.search(r'[\u4E00-\u9FFF]', text))

def enhanced_detect(text: str) -> str:
    base_lang = detect_language(text)

    # 如果检测为中文但包含假名 → 日语
    if base_lang.startswith("zh") and has_kana(text):
        return "ja"

    # 如果检测为日语但不含假名且全是汉字 → 中文
    if base_lang == "ja" and not has_kana(text) and has_hanzi(text):
        return "zh-cn"

    return base_lang
```

### 4.3 纯文本 vs 非文本内容的过滤逻辑

```python
def is_text_content(content) -> bool:
    """判断剪贴板内容是否为可处理的文本"""
    # 1. 类型检查
    if not isinstance(content, str):
        return False

    # 2. 空内容
    if not content.strip():
        return False

    # 3. 过长内容（防止意外复制大段内容导致OOM）
    if len(content) > 10000:  # 10K字符上限
        return False

    # 4. 检查是否包含可打印字符
    if not any(c.isprintable() for c in content):
        return False

    # 5. 检查是否包含中日韩字符（本应用关心的内容）
    has_cjk = bool(re.search(r'[\u4E00-\u9FFF\u3040-\u309F\u30A0-\u30FF]', content))
    if not has_cjk:
        return False  # 非中/日内容，忽略

    return True
```

---

## 5. AI接口调用方案（双通道）

### 5.1 双通道架构总览

LingStep 采用 **双通道 AI 架构**，根据任务类型智能路由到不同的 AI 后端：

| 通道 | 后端 | 职责 | 优势 |
|------|------|------|------|
| **云 API 通道** | DeepSeek API (`api.deepseek.com`) | 中文→日语分步翻译 | 中文理解能力极强、CoT 推理清晰、翻译质量高 |
| **本地通道** | Ollama / llama.cpp 等 OpenAI 兼容端点 | 日语语法检查 | 数据不出本机、隐私保护、零延迟（无网络开销） |

#### 架构设计理念

```
                     ┌─────────────────────────┐
                     │     BaseAIClient         │
                     │    (统一抽象基类)         │
                     │  - chat_completion()     │
                     │  - health_check()        │
                     │  - 共同配置 (timeout等)   │
                     └──────────┬──────────────┘
                                │
            ┌───────────────────┼───────────────────┐
            │                                       │
   ┌────────▼────────┐                   ┌─────────▼────────┐
   │ DeepSeekClient  │                   │ LocalLLMClient   │
   │  (翻译引擎)      │                   │  (语法检查引擎)    │
   │                 │                   │                  │
   │ base_url:       │                   │ base_url:        │
   │ api.deepseek.com│                   │ localhost:11434  │
   │ model:          │                   │ model:           │
   │ deepseek-chat   │                   │ qwen2.5:7b       │
   └────────┬────────┘                   └────────┬─────────┘
            │                                      │
            │  ┌──────────────────────┐            │
            └──►    Router 路由层      ◄────────────┘
               │  translation→deepseek │
               │  grammar→local        │
               │  fallback_enabled      │
               └───────────────────────┘
```

**路由策略默认规则：**

| 任务类型 | 默认后端 | 原因 |
|---------|---------|------|
| 中文→日语翻译 | **DeepSeek** | DeepSeek 中文理解能力强，CoT 分步推理清晰，翻译质量优于本地模型 |
| 日语语法检查 | **本地 LLM** | 语法检查对中文理解要求低；数据不传云端，保护用户隐私；本地推理零网络延迟 |
| 用户强制覆盖 | 按用户设置 | 用户可在设置中手动指定任一任务使用任一后端 |

### 5.2 统一客户端抽象层（BaseAIClient）

两种 AI 后端均使用 OpenAI 兼容的 API 格式，因此客户端代码可高度复用，通过抽象基类统一接口：

```python
from abc import ABC, abstractmethod
import httpx
from typing import Optional

class BaseAIClient(ABC):
    """AI 客户端统一抽象基类 — 所有后端客户端均继承此类"""

    def __init__(self, base_url: str, model: str, api_key: str,
                 timeout: float = 30.0, max_tokens: int = 1024,
                 temperature: float = 0.1):
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.api_key = api_key
        self.timeout = httpx.Timeout(timeout, connect=5.0)
        self.max_tokens = max_tokens
        self.temperature = temperature
        self._client: Optional[httpx.AsyncClient] = None

    async def _get_client(self) -> httpx.AsyncClient:
        """懒加载 HTTP 客户端"""
        if self._client is None:
            self._client = httpx.AsyncClient(timeout=self.timeout)
        return self._client

    @abstractmethod
    async def health_check(self) -> bool:
        """健康检查：验证端点是否可用（子类实现）"""
        ...

    async def chat_completion(self, messages: list[dict],
                              temperature: float = None,
                              max_tokens: int = None) -> dict:
        """调用 Chat Completion API（OpenAI 兼容格式）"""
        client = await self._get_client()
        url = f"{self.base_url}/chat/completions"
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature or self.temperature,
            "max_tokens": max_tokens or self.max_tokens,
            "stream": False
        }
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        try:
            response = await client.post(url, json=payload, headers=headers)
            response.raise_for_status()
            return response.json()
        except httpx.TimeoutException:
            raise
        except httpx.HTTPStatusError as e:
            raise RuntimeError(
                f"API返回错误 [{self.__class__.__name__}]: "
                f"{e.response.status_code} {e.response.text}"
            )

    async def close(self):
        """关闭 HTTP 客户端"""
        if self._client:
            await self._client.aclose()
            self._client = None
```

### 5.3 DeepSeek 云 API 客户端

```python
class DeepSeekClient(BaseAIClient):
    """DeepSeek 云 API 客户端 — 用于中文→日语翻译"""

    DEFAULT_BASE_URL = "https://api.deepseek.com"
    DEFAULT_MODEL = "deepseek-chat"

    def __init__(self, api_key: str, model: str = None, **kwargs):
        super().__init__(
            base_url=self.DEFAULT_BASE_URL,
            model=model or self.DEFAULT_MODEL,
            api_key=api_key,
            **kwargs
        )

    async def health_check(self) -> bool:
        """向 DeepSeek API 发送最小请求验证连通性"""
        try:
            client = await self._get_client()
            url = f"{self.base_url}/models"
            headers = {"Authorization": f"Bearer {self.api_key}"}
            response = await client.get(url, headers=headers)
            return response.status_code == 200
        except Exception:
            return False

    async def translate(self, chinese_text: str,
                        system_prompt: str) -> dict:
        """执行中文→日语分步翻译"""
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"请翻译以下中文：\n{chinese_text}"}
        ]
        return await self.chat_completion(messages, temperature=0.1)
```

**DeepSeek API 配置说明：**

| 配置项 | 默认值 | 说明 |
|--------|--------|------|
| `base_url` | `https://api.deepseek.com` | DeepSeek 官方 API 端点 |
| `model` | `deepseek-chat` | 推荐模型；也可选 `deepseek-reasoner`（深度推理） |
| `api_key` | `sk-xxx` | 在 [platform.deepseek.com](https://platform.deepseek.com) 获取 |
| `timeout` | `60s` | 翻译任务建议 60s（CoT 推理耗时较长） |

> **注意事项：**
> - DeepSeek API 需要有效的网络连接
> - API 调用按 token 计费，具体费率见 [DeepSeek 官方定价](https://platform.deepseek.com/pricing)
> - `deepseek-chat` 模型上下文窗口为 64K tokens，足以处理任意长度的翻译任务

### 5.4 本地 LLM 客户端

```python
class LocalLLMClient(BaseAIClient):
    """本地 LLM 客户端 — 用于日语语法检查"""

    DEFAULT_BASE_URL = "http://localhost:11434/v1"
    DEFAULT_MODEL = "qwen2.5:7b"

    def __init__(self, base_url: str = None, model: str = None,
                 api_key: str = "not-needed", **kwargs):
        super().__init__(
            base_url=base_url or self.DEFAULT_BASE_URL,
            model=model or self.DEFAULT_MODEL,
            api_key=api_key,
            **kwargs
        )

    async def health_check(self) -> bool:
        """向本地 LLM 端点发送最小请求验证连通性"""
        try:
            # 本地 LLM 通常支持 /models 端点（Ollama）或直接 ping
            client = await self._get_client()
            url = f"{self.base_url}/models"
            response = await client.get(url)
            return response.status_code == 200
        except Exception:
            # 回退：尝试直接访问 base_url
            try:
                client = await self._get_client()
                response = await client.get(self.base_url)
                return response.status_code < 500
            except Exception:
                return False

    async def grammar_check(self, japanese_text: str,
                            system_prompt: str) -> dict:
        """执行日语语法检查"""
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"请检查以下日语的语法：\n{japanese_text}"}
        ]
        return await self.chat_completion(messages, temperature=0.0)
```

**本地 LLM 配置说明：**

| 配置项 | 默认值 | 说明 |
|--------|--------|------|
| `base_url` | `http://localhost:11434/v1` | Ollama 默认端点；用户可改为其他兼容端点 |
| `model` | `qwen2.5:7b` | 推荐轻量日语能力好的模型；也支持 `llama3`、`mistral` 等 |
| `api_key` | `not-needed` | 本地 LLM 通常无需 API Key |

> **推荐本地模型：**
> - **Qwen2.5 系列**（`qwen2.5:7b` / `qwen2.5:14b`）：中文和日语能力均衡
> - **Llama 3 系列**（`llama3:8b`）：通用能力强
> - **Mistral 系列**（`mistral:7b`）：轻量高效

### 5.5 路由策略与回退机制

#### 路由层设计

```python
from enum import Enum

class TaskType(Enum):
    TRANSLATION = "translation"
    GRAMMAR_CHECK = "grammar_check"

class AIRouter:
    """AI 后端路由器 — 根据任务类型和配置选择后端"""

    def __init__(self, config: dict,
                 deepseek_client: DeepSeekClient,
                 local_client: LocalLLMClient):
        self.config = config
        self.deepseek = deepseek_client
        self.local = local_client
        self.routing = config.get("routing", {})
        self.fallback_enabled = self.routing.get("fallback_enabled", True)

    async def get_client(self, task: TaskType) -> BaseAIClient:
        """根据任务类型获取对应的 AI 客户端"""
        # 1. 按路由配置选择首选后端
        preferred = self.routing.get(task.value, "deepseek" if task == TaskType.TRANSLATION else "local")
        primary = self.deepseek if preferred == "deepseek" else self.local

        # 2. 健康检查
        if await primary.health_check():
            return primary

        # 3. 回退机制
        if self.fallback_enabled:
            fallback = self.local if preferred == "deepseek" else self.deepseek
            if await fallback.health_check():
                # 记录回退日志
                print(f"[Router] {task.value}: 主后端 {preferred} 不可用，回退到备用后端")
                return fallback

        # 4. 全部不可用
        raise RuntimeError(f"所有 AI 后端均不可用，任务 {task.value} 无法执行")

    def get_task_client_sync(self, task: TaskType) -> BaseAIClient:
        """同步版本（启动时使用）"""
        preferred = self.routing.get(task.value, "deepseek" if task == TaskType.TRANSLATION else "local")
        return self.deepseek if preferred == "deepseek" else self.local
```

#### 路由配置结构

```python
# 完整的双通道配置结构
AI_CONFIG = {
    "deepseek": {
        "enabled": True,
        "base_url": "https://api.deepseek.com",
        "api_key": "sk-xxx",                 # 用户填入
        "model": "deepseek-chat",
        "role": "translator",                # 翻译引擎
        "timeout": 60,                       # 翻译任务超时更长
        "max_tokens": 2048
    },
    "local": {
        "enabled": True,
        "base_url": "http://localhost:11434/v1",
        "api_key": "not-needed",
        "model": "qwen2.5:7b",
        "role": "grammar_checker",           # 语法检查引擎
        "timeout": 30,
        "max_tokens": 1024
    },
    "routing": {
        "translation": "deepseek",           # 可配置为 "local"
        "grammar_check": "local",            # 可配置为 "deepseek"
        "fallback_enabled": True             # 启用故障回退
    }
}
```

#### 回退策略表

| 场景 | 主后端 | 状态 | 回退后端 | 结果 |
|------|--------|------|---------|------|
| 正常翻译 | DeepSeek | ✅ 在线 | - | 使用 DeepSeek |
| DeepSeek 断网 | DeepSeek | ❌ 不可用 | 本地 LLM | 回退到本地 LLM 翻译 |
| 正常语法检查 | 本地 LLM | ✅ 在线 | - | 使用本地 LLM |
| 本地 LLM 未启动 | 本地 LLM | ❌ 不可用 | DeepSeek | 回退到 DeepSeek 语法检查 |
| 两个都不可用 | - | ❌ | - | 显示错误提示，暂停处理 |

### 5.6 双通道配置管理

#### 配置文件结构（`~/.lingstep/config.json`）

```json
{
  "deepseek": {
    "enabled": true,
    "base_url": "https://api.deepseek.com",
    "api_key": "",
    "model": "deepseek-chat",
    "timeout": 60,
    "max_tokens": 2048
  },
  "local": {
    "enabled": true,
    "base_url": "http://localhost:11434/v1",
    "api_key": "not-needed",
    "model": "qwen2.5:7b",
    "timeout": 30,
    "max_tokens": 1024
  },
  "routing": {
    "translation": "deepseek",
    "grammar_check": "local",
    "fallback_enabled": true
  }
}
```

#### 配置管理类

```python
import json
import os
from pathlib import Path
from typing import Optional

class DualChannelConfig:
    """双通道 AI 配置管理器"""

    CONFIG_PATH = Path.home() / ".lingstep" / "config.json"

    @classmethod
    def load(cls) -> dict:
        """加载配置，不存在时返回默认值"""
        if cls.CONFIG_PATH.exists():
            config = json.loads(cls.CONFIG_PATH.read_text(encoding="utf-8"))
            # 合并默认值（确保新增字段有默认值）
            return {**cls.defaults(), **config}
        return cls.defaults()

    @classmethod
    def save(cls, config: dict):
        """保存配置到文件"""
        cls.CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
        cls.CONFIG_PATH.write_text(
            json.dumps(config, indent=2, ensure_ascii=False),
            encoding="utf-8"
        )

    @classmethod
    def defaults(cls) -> dict:
        return {
            "deepseek": {
                "enabled": True,
                "base_url": "https://api.deepseek.com",
                "api_key": os.getenv("DEEPSEEK_API_KEY", ""),
                "model": "deepseek-chat",
                "timeout": 60,
                "max_tokens": 2048
            },
            "local": {
                "enabled": True,
                "base_url": "http://localhost:11434/v1",
                "api_key": "not-needed",
                "model": "qwen2.5:7b",
                "timeout": 30,
                "max_tokens": 1024
            },
            "routing": {
                "translation": "deepseek",
                "grammar_check": "local",
                "fallback_enabled": True
            }
        }

    @classmethod
    def get_api_key(cls, config: dict, channel: str) -> Optional[str]:
        """获取 API Key（配置 > 环境变量）"""
        key = config.get(channel, {}).get("api_key", "")
        if key:
            return key
        env_key = f"{channel.upper()}_API_KEY"
        return os.getenv(env_key)
```

### 5.7 超时与重试策略（双通道差异化）

由于两个通道的特性不同，采用差异化的超时和重试策略：

| 配置项 | DeepSeek（云 API） | 本地 LLM | 说明 |
|--------|-------------------|---------|------|
| 连接超时 | 10s | 3s | 云 API 考虑网络延迟 |
| 请求超时 | 60s | 30s | 翻译任务（CoT）耗时更长 |
| 最大重试次数 | 2次 | 3次 | 本地服务重启后需多等待 |
| 重试间隔 | 指数退避 2s→4s | 固定间隔 1s | 云 API 需避免 rate limit |
| 不可用回退 | 回退到本地 LLM | 回退到 DeepSeek | 双向回退保证可用性 |

```python
from tenacity import (
    retry, stop_after_attempt, wait_exponential,
    wait_fixed, retry_if_exception_type
)

class DeepSeekClientWithRetry(DeepSeekClient):
    """带重试的 DeepSeek 客户端 — 较少重试、指数退避"""
    @retry(
        stop=stop_after_attempt(2),
        wait=wait_exponential(multiplier=2, min=2, max=8),
        retry=retry_if_exception_type(
            (httpx.TimeoutException, httpx.ConnectError)
        )
    )
    async def chat_completion_with_retry(self, messages, **kwargs):
        return await self.chat_completion(messages, **kwargs)

class LocalLLMClientWithRetry(LocalLLMClient):
    """带重试的本地 LLM 客户端 — 较多重试、固定间隔"""
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_fixed(1),
        retry=retry_if_exception_type(
            (httpx.TimeoutException, httpx.ConnectError)
        )
    )
    async def chat_completion_with_retry(self, messages, **kwargs):
        return await self.chat_completion(messages, **kwargs)
```

### 5.8 启动时健康检查与状态监控

```python
import asyncio

class AIServiceManager:
    """AI 服务管理器 — 统一管理双通道生命周期"""

    def __init__(self, config: dict):
        self.config = config
        self.deepseek = DeepSeekClient(
            api_key=config["deepseek"]["api_key"],
            model=config["deepseek"]["model"],
            timeout=config["deepseek"].get("timeout", 60)
        )
        self.local = LocalLLMClient(
            base_url=config["local"]["base_url"],
            model=config["local"]["model"],
            timeout=config["local"].get("timeout", 30)
        )
        self.router = AIRouter(config, self.deepseek, self.local)
        self._status = {"deepseek": None, "local": None}

    async def startup_check(self) -> dict:
        """启动时检测两个端点的可用性"""
        tasks = {
            "deepseek": self.deepseek.health_check(),
            "local": self.local.health_check()
        }
        results = {}
        for name, task in tasks.items():
            try:
                results[name] = await task
            except Exception:
                results[name] = False
        self._status = results
        return results

    @property
    def is_any_available(self) -> bool:
        """至少一个后端可用"""
        return any(self._status.values())

    async def shutdown(self):
        """关闭所有客户端连接"""
        await self.deepseek.close()
        await self.local.close()
```

**UI 状态指示建议：**

| DeepSeek | 本地 LLM | UI 显示 |
|----------|---------|---------|
| ✅ 在线 | ✅ 在线 | 绿色 · 双通道正常 |
| ✅ 在线 | ❌ 离线 | 黄色 · 仅云 API 可用 |
| ❌ 离线 | ✅ 在线 | 黄色 · 仅本地 LLM 可用 |
| ❌ 离线 | ❌ 离线 | 红色 · 所有后端不可用 |

### 5.9 双通道对比总结

| 维度 | DeepSeek 云 API | 本地 LLM |
|------|----------------|---------|
| **部署方式** | 云端 SaaS，无需本地部署 | 本地运行，需安装 Ollama 等 |
| **中文理解** | ⭐⭐⭐⭐⭐（天然优势） | ⭐⭐⭐（取决于模型） |
| **CoT 推理** | ⭐⭐⭐⭐⭐（深度推理链） | ⭐⭐⭐（小模型能力有限） |
| **翻译质量** | ⭐⭐⭐⭐⭐ | ⭐⭐⭐ |
| **语法检查** | ⭐⭐⭐⭐ | ⭐⭐⭐⭐（专用模型可达） |
| **隐私保护** | ⭐⭐（数据上云） | ⭐⭐⭐⭐⭐（数据不出本机） |
| **响应延迟** | 1-5s（网络 + 推理） | 0.5-3s（纯推理，无网络延迟） |
| **使用成本** | 按 token 计费 | 免费（仅本地算力消耗） |
| **离线可用** | ❌ 需联网 | ✅ 完全离线 |
| **GPU 需求** | 无（云端处理） | 推荐 GPU 加速 |

---

## 6. 翻译分步执行的工程化设计

### 6.1 渐进式翻译的 Prompt Engineering 思路

#### 核心原则：**Chain-of-Thought (CoT) 分步推理**

将"中文→日语"翻译过程拆解为多个可观察、可验证的阶段，每个阶段聚焦一个特定的语言转换维度：

```
阶段1: 词汇替换（单词级）      → 原文中的每个中文词替换为对应的日语词
阶段2: 短语结构调整（短语级）   → 调整修饰语与被修饰语的位置
阶段3: 语法成分修正（句法级）   → 添加/修正助词、动词变形、语序
阶段4: 自然度润色（语用级）     → 调整为更自然的日语表达
```

#### 设计理念

1. **可解释性**：每个步骤都标注涉及的语法点，用户能理解翻译的"为什么"。
2. **可控性**：如果某步出错，可以精确定位到具体阶段进行修正。
3. **教育性**：对日语学习者而言，分步过程本身就是学习材料。

### 6.2 DeepSeek 作为翻译引擎的优势

LingStep 的翻译任务默认路由到 DeepSeek 云 API（见第5章路由策略），这一选择基于 DeepSeek 在以下维度的天然优势：

#### 6.2.1 中文语义理解能力

DeepSeek 由深度求索公司开发，训练数据中中文语料占比极高，对中文的语义理解、语境把握和隐含意图识别能力远超通用大模型：

| 能力维度 | DeepSeek | 通用本地模型（7B级） | 影响 |
|---------|----------|-------------------|------|
| 中文歧义消解 | ⭐⭐⭐⭐⭐ | ⭐⭐ | 直接影响翻译准确性 |
| 成语/俗语理解 | ⭐⭐⭐⭐⭐ | ⭐⭐⭐ | 中文特色表达处理 |
| 上下文语境推理 | ⭐⭐⭐⭐⭐ | ⭐⭐⭐ | 多义词选择、指代消解 |
| 文化背景知识 | ⭐⭐⭐⭐⭐ | ⭐⭐ | 文化负载词翻译 |

> **示例**：对于"他是个马大哈"这样的口语化表达，DeepSeek 能准确理解其含义并翻译为"彼はそそっかしい人だ"，而小型本地模型可能误解为字面含义。

#### 6.2.2 Chain-of-Thought 推理能力

DeepSeek 模型在 CoT（思维链）推理方面表现卓越，这与 LingStep 的**分步翻译策略**高度契合：

```
分步翻译流程                 DeepSeek 的 CoT 优势
-----------------------------  -------------------------------
第1步：词汇替换                 系统性识别每个词，给出精确对应
第2步：短语结构调整              理解修饰关系，正确重组语序
第3步：语法成分修正              运用日语语法知识，添加正确助词和变形
第4步：自然度润色                基于深层语义理解，产出地道表达
```

DeepSeek 的推理链能够：
- **保持各步骤间逻辑一致性**：前一步的输出自然成为后一步的输入，不会出现步骤间矛盾
- **自我验证与修正**：在后续步骤中发现前一步的不合理之处时，能主动回溯修正
- **显式标注推理依据**：在每一步中清晰标注语法点和转换依据，满足可解释性需求

#### 6.2.3 针对 DeepSeek 优化的提示词设计要点

由于 DeepSeek 具有极强的指令遵循能力，翻译提示词可以做以下优化：

1. **充分利用指令遵循能力**：可给出更详细、更结构化的分步指令，DeepSeek 能严格按步骤执行
2. **启用深度推理模式**：对于复杂句子，可要求 DeepSeek 在每步输出推理过程，提升翻译质量
3. **减少 Few-shot 示例**：DeepSeek 对格式指令的理解能力强，过多样例反而可能限制其发挥
4. **适当提高 temperature**：翻译任务中 temperature 设为 0.1-0.3 平衡一致性与创造性，略高于语法检查任务
5. **利用长上下文**：DeepSeek 64K 上下文窗口允许在 system prompt 中附带更多日语语法参考和翻译规范

### 6.3 系统提示词设计

#### 翻译系统提示词（针对 DeepSeek 优化）

> 以下提示词针对 DeepSeek 的 CoT 推理能力和中文理解优势进行了专门优化。如切换到本地 LLM，建议简化步骤结构并增加 Few-shot 示例。

```text
你是一位专业的中日翻译专家，擅长将中文翻译为地道的日语。
请严格按照以下步骤进行翻译，每一步都要展示中间结果和涉及的语法点。

【翻译步骤】

第1步 - 词汇替换（单词级）
- 将原文中的每个中文词替换为对应的日语词（使用词典基本形）
- 暂不调整语序和语法
- 标注：替换了哪些词，使用了什么日语词汇

第2步 - 短语结构调整（短语级）
- 调整修饰语与被修饰语的位置（日语是修饰语在前，被修饰语在后）
- 调整数量词、时间词的位置
- 标注：调整了哪些短语结构

第3步 - 语法成分修正（句法级）
- 添加/修正助词（は、が、を、に、で、へ、と、から、まで等）
- 动词变形（ます形、て形、た形、ない形、可能形、受身形等）
- 形容词活用（い形容詞、な形容詞）
- 标注：修正了哪些语法成分

第4步 - 自然度润色（语用级）
- 调整为更自然的日语表达
- 考虑上下文和语气
- 标注：做了哪些润色

【输出格式】

原文: [原始中文文本]
译文: [最终日语文本]
过程:
1. 词汇替换：... 语法：[替换的词汇]
2. 短语调整：... 语法：[调整的结构]
3. 语法修正：... 语法：[修正的语法点]
4. 自然润色：... 语法：[润色的内容]

请开始翻译。
```

#### 语法检查系统提示词（针对本地 LLM 优化）

> 以下提示词针对本地 LLM（如 Qwen2.5、Llama 3 等）进行了简化优化。本地模型指令遵循能力相对较弱，因此采用更直接的分步结构和固定输出模板。如切换到 DeepSeek，可增加更详细的语法规则说明。

```text
你是一位专业的日语语法校对专家。请对以下日语文本进行语法检查，
按步骤分析并指出问题。

【检查步骤】

第1步 - 助词检查
- 检查每个助词（は、が、を、に、で、へ、と、から、まで、の等）的使用是否正确
- 标注：助词错误或不当使用

第2步 - 动词活用检查
- 检查动词的时态、体（ている/ていた）、态（可能/受身/使役）是否正确
- 标注：动词活用错误

第3步 - 形容词活用检查
- 检查い形容詞和な形容詞的活用是否正确
- 标注：形容词活用错误

第4步 - 语序与结构检查
- 检查句子结构是否自然，语序是否符合日语习惯
- 标注：语序或结构问题

第5步 - 整体建议
- 给出改进后的完整句子
- 标注：整体评价

【输出格式】

原文: [原始日语文本]
译文: [修正后的日语文本]
过程:
1. 助词检查：... 语法：[助词问题]
2. 动词检查：... 语法：[动词问题]
3. 形容词检查：... 语法：[形容词问题]
4. 语序检查：... 语法：[语序问题]
5. 整体建议：... 语法：[改进建议]

请开始检查。
```

### 6.4 确保模型按固定格式输出的技巧

1. **Few-shot 示例**：在 system prompt 末尾附加一个完整的输入/输出示例。
2. **格式约束**：明确要求使用 `原文:`、`译文:`、`过程:` 等固定标记。
3. **JSON模式**（如模型支持）：设置 `response_format={"type": "json_object"}`，但需注意 JSON 模式可能降低翻译质量。
4. **后处理校验**：解析输出后检查是否包含所有必需字段，缺失时重新请求或使用回退解析逻辑。
5. **温度控制**：设置 `temperature=0.1` 降低输出随机性，确保格式稳定。

### 6.5 解析模型输出为结构化数据的方案

```python
import re
from typing import Optional

class TranslationParser:
    """解析翻译/语法检查的模型输出"""

    @staticmethod
    def parse(response_text: str) -> Optional[dict]:
        """尝试多种解析策略"""
        # 策略1: 标准格式解析
        result = TranslationParser._parse_standard(response_text)
        if result:
            return result

        # 策略2: 宽松格式解析
        result = TranslationParser._parse_lenient(response_text)
        if result:
            return result

        # 策略3: 回退 - 将全文作为译文
        return {
            "original": "",
            "translation": response_text.strip(),
            "steps": [{"step": 1, "description": "直接输出", "grammar_point": "无"}]
        }

    @staticmethod
    def _parse_standard(text: str) -> Optional[dict]:
        result = {
            "original": "",
            "translation": "",
            "steps": []
        }

        # 提取原文
        m = re.search(r'原文[：:]\s*(.+?)(?:\n|$)', text)
        if m:
            result["original"] = m.group(1).strip()

        # 提取译文
        m = re.search(r'译文[：:]\s*(.+?)(?:\n|$)', text)
        if m:
            result["translation"] = m.group(1).strip()

        # 提取步骤
        # 匹配 "1. 描述 语法：点" 或 "1、描述 语法：点"
        step_pattern = re.findall(
            r'(?:^|\n)\s*(\d+)[.、]\s*(.*?)\s*语法[：:]\s*(.*?)(?=\n\s*\d+[.、]|\Z)',
            text,
            re.DOTALL
        )
        for num, desc, gp in step_pattern:
            result["steps"].append({
                "step": int(num),
                "description": desc.strip().replace('\n', ' '),
                "grammar_point": gp.strip().replace('\n', ' ')
            })

        if result["translation"]:
            return result
        return None

    @staticmethod
    def _parse_lenient(text: str) -> Optional[dict]:
        """宽松模式：只要找到译文就算成功"""
        result = {
            "original": "",
            "translation": "",
            "steps": []
        }

        # 尝试找 "译文：" 之后的内容
        m = re.search(r'译文[：:]\s*(.+?)(?:\n过程|$)', text, re.DOTALL)
        if m:
            result["translation"] = m.group(1).strip()
            return result

        return None
```

---

## 7. 数据流架构设计

### 7.1 完整数据流

```mermaid
flowchart TD
    A[用户复制文本] --> B[系统剪贴板]
    B --> C{剪贴板监听器}
    C -->|变更事件| D[读取剪贴板内容]
    D --> E{内容校验}
    E -->|非文本/空/过长| F[忽略，不处理]
    E -->|有效文本| G{语言检测}
    G -->|日语| H[语法检查任务]
    G -->|中文| I[翻译任务]
    G -->|其他语言| F
    H --> J{AI后端路由}
    I --> J
    J -->|语法检查| K[本地 LLM]
    J -->|翻译| L[DeepSeek API]
    K -->|不可用| L
    L -->|不可用| K
    K --> M[解析AI响应]
    L --> M
    M --> N[更新UI显示]
    N --> O[写入译文到剪贴板]
    O --> P[更新状态为IDLE]
    P --> C
```

### 7.2 状态机设计

```mermaid
stateDiagram-v2
    [*] --> IDLE
    IDLE --> DETECTING: 剪贴板变更
    DETECTING --> ROUTING: 检测为中文/日语
    DETECTING --> IDLE: 其他语言/非文本
    ROUTING --> TRANSLATING_VIA_DEEPSEEK: 翻译任务→DeepSeek
    ROUTING --> GRAMMAR_CHECKING_VIA_LOCAL: 语法检查→本地LLM
    ROUTING --> IDLE: 所有后端不可用
    TRANSLATING_VIA_DEEPSEEK --> PARSING: AI响应返回
    GRAMMAR_CHECKING_VIA_LOCAL --> PARSING: AI响应返回
    TRANSLATING_VIA_DEEPSEEK --> GRAMMAR_CHECKING_VIA_LOCAL: DeepSeek不可用→回退
    GRAMMAR_CHECKING_VIA_LOCAL --> TRANSLATING_VIA_DEEPSEEK: 本地LLM不可用→回退
    PARSING --> UPDATING_UI: 解析成功
    PARSING --> IDLE: 解析失败/错误
    UPDATING_UI --> WRITING_BACK: UI更新完成
    WRITING_BACK --> IDLE: 剪贴板回写完成
```

### 7.3 并发控制

```python
import asyncio
from hashlib import sha256

class ClipboardProcessor:
    def __init__(self):
        self._current_task: Optional[asyncio.Task] = None
        self._last_content_hash: Optional[str] = None
        self._processing_lock = asyncio.Lock()

    async def on_clipboard_changed(self, content: str):
        """剪贴板变更回调 - 带并发控制"""
        content_hash = sha256(content.encode()).hexdigest()

        # 去重：跳过已处理的内容
        if content_hash == self._last_content_hash:
            return

        self._last_content_hash = content_hash

        # 取消正在进行的任务（防抖）
        if self._current_task and not self._current_task.done():
            self._current_task.cancel()

        # 启动新任务
        self._current_task = asyncio.create_task(self._process(content))

    async def _process(self, content: str):
        """实际处理逻辑"""
        async with self._processing_lock:
            try:
                # 1. 内容校验
                if not is_text_content(content):
                    return

                # 2. 语言检测
                lang = enhanced_detect(content)

                # 3. AI处理（通过路由器选择后端）
                if lang == "zh-cn":
                    result = await self._translate(content)
                elif lang == "ja":
                    result = await self._grammar_check(content)
                else:
                    return

    async def _translate(self, content: str) -> dict:
        """翻译处理 — 路由到 DeepSeek（或回退到本地 LLM）"""
        from ai.router import TaskType
        client = await self.ai_router.get_client(TaskType.TRANSLATION)
        response = await client.chat_completion(
            messages=[...]
        )
        return parse_translation_response(
            response["choices"][0]["message"]["content"]
        )

    async def _grammar_check(self, content: str) -> dict:
        """语法检查 — 路由到本地 LLM（或回退到 DeepSeek）"""
        from ai.router import TaskType
        client = await self.ai_router.get_client(TaskType.GRAMMAR_CHECK)
        response = await client.chat_completion(
            messages=[...]
        )
        return parse_translation_response(
            response["choices"][0]["message"]["content"]
        )

                # 4. 更新UI
                self._update_ui(result)

                # 5. 回写剪贴板
                if result.get("translation"):
                    pyperclip.copy(result["translation"])

            except asyncio.CancelledError:
                # 任务被取消（新的剪贴板内容到来），静默退出
                pass
            except Exception as e:
                # 记录错误但不崩溃
                logger.error(f"处理剪贴板内容时出错: {e}")
                self._update_ui_error(str(e))
```

### 7.4 事件总线模型（备选方案）

对于更复杂的场景，可以使用事件总线模式解耦各模块：

```python
from enum import Enum, auto
from typing import Callable

class AppEvent(Enum):
    CLIPBOARD_CHANGED = auto()
    LANGUAGE_DETECTED = auto()
    AI_RESPONSE_RECEIVED = auto()
    UI_UPDATED = auto()
    CLIPBOARD_WRITTEN = auto()
    ERROR_OCCURRED = auto()

class EventBus:
    def __init__(self):
        self._handlers: dict[AppEvent, list[Callable]] = {}

    def on(self, event: AppEvent, handler: Callable):
        if event not in self._handlers:
            self._handlers[event] = []
        self._handlers[event].append(handler)

    async def emit(self, event: AppEvent, data=None):
        for handler in self._handlers.get(event, []):
            await handler(data)
```

---

## 8. 双引擎系统提示词设计

> LingStep 采用双引擎架构（见第5章），翻译任务由 DeepSeek 云 API 执行，语法检查由本地 LLM 执行。两种引擎的能力差异决定了提示词需要分别优化设计。

### 8.1 DeepSeek 专用翻译提示词设计原则

| 原则 | 说明 | DeepSeek 优化要点 |
|------|------|-------------------|
| **角色设定** | 明确告知模型身份和任务 | 可设定更专业的角色（"中日语言学专家"），DeepSeek 指令遵循能力强 |
| **步骤分解** | 将翻译过程拆分为可观察的阶段 | 利用 CoT 推理优势，步骤越细越好（4步→可扩展至5-6步） |
| **格式约束** | 使用固定标记确保输出可解析 | DeepSeek 对格式指令敏感，`原文:` / `译文:` / `过程:` 即可稳定输出 |
| **语法标注** | 每步必须标注涉及的语法点 | DeepSeek 能输出详细语法说明，可要求附带日语文法术语 |
| **Few-shot示例** | 提供完整示例引导输出格式 | DeepSeek 理解力强，1个示例足够；过多反而限制创造性 |
| **温度设置** | 控制输出随机性 | 翻译任务建议 temperature=0.2（比语法检查略高，允许自然的表达变化） |

#### DeepSeek 翻译提示词模板

```text
你是一位专业的中日翻译专家，擅长将中文翻译为地道的日语。
请严格按照以下步骤进行翻译，每一步都要展示中间结果和涉及的语法点。

【翻译步骤】

第1步 - 词汇替换（单词级）
- 将原文中的每个中文词替换为对应的日语词（使用词典基本形）
- 暂不调整语序和语法
- 标注：替换了哪些词，使用了什么日语词汇

第2步 - 短语结构调整（短语级）
- 调整修饰语与被修饰语的位置（日语是修饰语在前，被修饰语在后）
- 调整数量词、时间词的位置
- 标注：调整了哪些短语结构

第3步 - 语法成分修正（句法级）
- 添加/修正助词（は、が、を、に、で、へ、と、から、まで等）
- 动词变形（ます形、て形、た形、ない形、可能形、受身形等）
- 形容词活用（い形容詞、な形容詞）
- 标注：修正了哪些语法成分

第4步 - 自然度润色（语用级）
- 调整为更自然的日语表达
- 考虑上下文和语气
- 标注：做了哪些润色

【输出格式】

原文: [原始中文文本]
译文: [最终日语文本]
过程:
1. 词汇替换：... 语法：[替换的词汇]
2. 短语调整：... 语法：[调整的结构]
3. 语法修正：... 语法：[修正的语法点]
4. 自然润色：... 语法：[润色的内容]

【示例】

输入：我喜欢吃苹果。

输出：
原文: 我喜欢吃苹果。
译文: 私はりんごを食べるのが好きです。
过程:
1. 词汇替换：我→私、喜欢→好き、吃→食べる、苹果→りんご 语法：[词汇替换]
2. 短语调整：调整"喜欢吃苹果"为"りんごを食べるのが好き" 语法：[短语结构]
3. 语法修正：添加助词"は""を""が"，动词连体形"食べる" 语法：[助词使用、动词变形]
4. 自然润色：调整为"私はりんごを食べるのが好きです" 语法：[语体统一]

请开始翻译。
```

### 8.2 本地 LLM 专用语法检查提示词设计原则

| 原则 | 说明 | 本地 LLM 优化要点 |
|------|------|-------------------|
| **分步检查** | 按语法类别逐项检查 | 步骤不宜过多（5步以内），每步指令简洁明了 |
| **问题定位** | 明确指出错误位置和原因 | 要求直接在句子中标注，避免复杂的嵌套格式 |
| **固定输出模板** | 使用固定格式确保可解析 | 本地模型对格式指令遵循能力较弱，需提供更多 Few-shot 示例（2-3个） |
| **温度设零** | 最大限度降低输出随机性 | 语法检查是确定性任务，temperature=0.0 最佳 |
| **长度限制** | 控制输出复杂度 | max_tokens=512 通常足够，减少本地模型推理时间 |

#### 本地 LLM 语法检查提示词模板

```text
你是一位专业的日语语法校对专家。请对以下日语文本进行语法检查，
按步骤分析并指出问题。

【检查步骤】

第1步 - 助词检查
- 检查每个助词（は、が、を、に、で、へ、と、から、まで、の、より等）的使用是否正确
- 标注：助词错误或不当使用

第2步 - 动词活用检查
- 检查动词的时态（過去/非過去）、体（ている/ていた/てある）、态（可能/受身/使役/使役受身）是否正确
- 标注：动词活用错误

第3步 - 形容词活用检查
- 检查い形容詞和な形容詞的连体形、连用形、终止形是否正确
- 标注：形容词活用错误

第4步 - 语序与结构检查
- 检查句子结构是否自然，语序是否符合日语SOV结构
- 检查修饰语与被修饰语的关系是否清晰
- 标注：语序或结构问题

第5步 - 整体建议
- 给出改进后的完整句子
- 标注：整体评价和改进建议

【输出格式】

原文: [原始日语文本]
译文: [修正后的日语文本]
过程:
1. 助词检查：... 语法：[助词问题]
2. 动词检查：... 语法：[动词问题]
3. 形容词检查：... 语法：[形容词问题]
4. 语序检查：... 语法：[语序问题]
5. 整体建议：... 语法：[改进建议]

请开始检查。
```

### 8.3 双引擎共用：确保模型按固定格式输出的技巧

> 以下技巧适用于两个引擎的提示词设计，但应根据各自特点调整力度。DeepSeek 可减少约束，本地 LLM 需增加约束。

| 技巧 | DeepSeek 策略 | 本地 LLM 策略 |
|------|--------------|---------------|
| **Few-shot 示例** | 0-1 个示例即可（理解力强，太多反而限制创造性） | 2-3 个示例（需充分引导输出格式） |
| **格式约束** | 使用 `原文:` / `译文:` / `过程:` 等标记，说明简洁 | 使用相同标记，但需在每一步都重复格式要求 |
| **JSON模式** | 支持 `response_format={"type": "json_object"}`，但翻译质量略降 | 多数本地模型不支持 JSON 模式 |
| **后处理校验** | 简单校验（DeepSeek 格式遵循率高） | 需要更宽松的解析策略和更多回退方案 |
| **温度控制** | `temperature=0.2`（翻译需要一定创造性） | `temperature=0.0`（语法检查是确定性任务） |
| **最大Token限制** | `max_tokens=2048`（CoT 推理需要更多输出空间） | `max_tokens=512-1024`（语法检查输出较短） |

---

## 9. 构建与打包方案

### 9.1 推荐打包工具对比

| 工具 | 语言 | 编译方式 | 体积 | 启动速度 | 兼容性 | 推荐度 |
|------|------|---------|------|---------|--------|--------|
| **Nuitka** | Python→C++ | AOT编译 | ~30-50MB | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ |
| PyInstaller | Python→字节码 | 打包解释器+依赖 | ~50-100MB | ⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐⭐⭐ |
| cx_Freeze | Python→字节码 | 打包依赖 | ~40-80MB | ⭐⭐⭐ | ⭐⭐⭐ | ⭐⭐⭐ |
| py2exe | Python→字节码 | 仅Windows | ~30-60MB | ⭐⭐⭐ | ⭐⭐ | ⭐⭐ |

#### 最终推荐：**Nuitka 为主 + PyInstaller 为回退**

**理由：**

1. **Nuitka 编译为原生C++** — 启动速度极快，无解释器加载开销，适合常驻后台的桌面应用。
2. **体积更小** — Nuitka 可静态链接 Python 解释器，无需分发 python3x.dll。
3. **反编译保护** — 编译为机器码，比 PyInstaller 的 pyc 字节码更难逆向。
4. **PyInstaller 回退** — 如果 Nuitka 遇到兼容性问题（如某些C扩展），PyInstaller 作为成熟方案兜底。

### 9.2 打包配置

#### Nuitka 打包命令

```powershell
# Windows 打包命令
python -m nuitka `
    --standalone `
    --onefile `
    --windows-console-mode=disable `
    --enable-plugin=pyside6 `
    --include-package=httpx `
    --include-package=langdetect `
    --include-package=pyperclip `
    --output-dir=dist `
    --product-name=LingStep `
    --file-version=1.0.0 `
    --company-name=LingStep `
    --file-description="LingStep - 剪贴板翻译与语法检查工具" `
    src/main.py
```

#### PyInstaller 回退方案

```powershell
# PyInstaller 打包命令
pyinstaller `
    --onefile `
    --windowed `
    --name=LingStep `
    --icon=assets/icon.ico `
    --add-data="src;src" `
    --hidden-import=langdetect `
    --hidden-import=pyperclip `
    --hidden-import=httpx `
    src/main.py
```

### 9.3 跨平台分发策略

| 平台 | 构建方式 | 分发格式 | 注意事项 |
|------|---------|---------|---------|
| **Windows** | Nuitka 交叉编译 | `.exe` 单文件 + `.zip` 绿色版 | 需在Windows上构建 |
| **macOS** | Nuitka 原生编译 | `.app` 包 + `.dmg` 安装包 | 需在macOS上构建，需处理代码签名 |
| **Linux** | Nuitka 原生编译 | AppImage / `.tar.gz` | 需在目标发行版上构建 |

#### 推荐分发策略

1. **Windows 为主**：提供 `.exe` 单文件安装包（NSIS 安装器）和 `.zip` 绿色版。
2. **macOS/Linux 为次**：提供 `.dmg` / AppImage 格式，通过 GitHub Releases 分发。
3. **配置分离**：配置文件存储在 `~/.lingstep/config.json`，升级时保留。

### 9.4 安装包大小优化建议

| 优化措施 | 预期效果 | 实施难度 |
|---------|---------|---------|
| 使用 Nuitka 而非 PyInstaller | 减少 30-50% | 低 |
| 移除不必要的依赖（如 pandas、numpy） | 减少 50-100MB | 低 |
| 使用 UPX 压缩可执行文件 | 减少 40-60% | 低 |
| 按需加载语言检测模型（langdetect 的模型约 5MB） | 减少 5MB | 中 |
| 使用 `--lto=yes` Nuitka 编译选项 | 减少 10-20% | 低 |

### 9.5 CI/CD 建议

```yaml
# GitHub Actions 示例配置
name: Build and Release

on:
  push:
    tags:
      - 'v*'

jobs:
  build-windows:
    runs-on: windows-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      - name: Install dependencies
        run: |
          pip install nuitka pyside6 httpx langdetect pyperclip
      - name: Build with Nuitka
        run: |
          python -m nuitka --standalone --onefile --windows-console-mode=disable ...
      - name: Upload artifact
        uses: actions/upload-artifact@v4
        with:
          name: LingStep-Windows
          path: dist/LingStep.exe
```

---

## 10. 项目目录结构建议

### 10.1 推荐的源代码目录布局

```
LingStep/
├── src/                          # 源代码目录
│   ├── main.py                   # 应用入口点
│   ├── app.py                    # 应用主类，初始化各模块
│   │
│   ├── ui/                       # UI 层
│   │   ├── __init__.py
│   │   ├── floating_window.py    # 悬浮小窗实现
│   │   ├── main_window.py        # 主窗口（设置等）
│   │   ├── result_display.py     # 结果展示组件
│   │   └── tray_icon.py          # 系统托盘图标
│   │
│   ├── clipboard/                # 剪贴板模块
│   │   ├── __init__.py
│   │   ├── monitor.py            # 剪贴板监听器（事件驱动+轮询回退）
│   │   ├── reader.py             # 剪贴板内容读取
│   │   └── writer.py             # 剪贴板内容写入
│   │
│   ├── detection/                # 语言检测模块
│   │   ├── __init__.py
│   │   ├── detector.py           # 语言检测主逻辑
│   │   ├── filter.py             # 内容过滤（非文本/空/过长）
│   │   └── validator.py          # 检测结果校验与增强
│   │
│   ├── ai/                       # AI 接口模块（双通道）
│   │   ├── __init__.py
│   │   ├── base_client.py        # 统一抽象基类（BaseAIClient）
│   │   ├── deepseek_client.py    # DeepSeek 云 API 客户端（翻译引擎）
│   │   ├── local_client.py       # 本地 LLM 客户端（语法检查引擎）
│   │   ├── router.py             # AI 后端路由器（任务路由 + 故障回退）
│   │   ├── service_manager.py    # AI 服务管理器（生命周期 + 健康检查）
│   │   ├── config.py             # 双通道 AI 配置管理
│   │   ├── prompts.py            # 双引擎系统提示词模板
│   │   └── parser.py             # AI 响应解析器
│   │
│   ├── processor/                # 处理引擎
│   │   ├── __init__.py
│   │   ├── engine.py             # 处理引擎（状态机 + AI 路由）
│   │   ├── translator.py         # 翻译处理逻辑（→ DeepSeek）
│   │   └── grammar_checker.py    # 语法检查处理逻辑（→ 本地 LLM）
│   │
│   ├── models/                   # 数据模型
│   │   ├── __init__.py
│   │   ├── state.py              # 应用状态定义
│   │   └── events.py             # 事件定义
│   │
│   └── utils/                    # 工具模块
│       ├── __init__.py
│       ├── logger.py             # 日志配置
│       └── config.py             # 全局配置管理
│
├── assets/                       # 资源文件
│   ├── icon.ico                  # 应用图标（Windows）
│   ├── icon.png                  # 应用图标（通用）
│   └── tray_icon.png             # 系统托盘图标
│
├── tests/                        # 测试目录
│   ├── __init__.py
│   ├── test_detector.py          # 语言检测测试
│   ├── test_parser.py            # AI响应解析测试
│   ├── test_processor.py         # 处理引擎测试
│   └── test_clipboard.py         # 剪贴板模块测试
│
├── docs/                         # 文档
│   ├── TECH_STACK.md             # 本技术栈文档
│   └── USER_GUIDE.md             # 用户使用指南
│
├── config/                       # 默认配置
│   └── default_config.json       # 默认配置文件
│
├── scripts/                      # 构建与部署脚本
│   ├── build_nuitka.ps1          # Nuitka 打包脚本（Windows）
│   ├── build_pyinstaller.ps1     # PyInstaller 打包脚本（回退）
│   └── install_deps.ps1          # 依赖安装脚本
│
├── requirements.txt              # Python 依赖清单
├── pyproject.toml                # 项目元数据与构建配置
├── README.md                     # 项目说明
└── LICENSE                       # 许可证文件
```

### 10.2 依赖清单（requirements.txt）

```txt
# 核心依赖
pyside6>=6.5.0              # Qt6 桌面 UI 框架
httpx>=0.25.0               # 异步 HTTP 客户端（双通道共用的 OpenAI 兼容 API 调用）
langdetect>=1.0.9           # 语言检测
pyperclip>=1.8.2            # 跨平台剪贴板操作
python-dotenv>=1.0.0        # 环境变量管理（DeepSeek API Key 等敏感配置）

# Windows 平台依赖
pywin32>=306; platform_system == 'Windows'  # Windows API 调用

# macOS 平台依赖
pyobjc>=10.0; platform_system == 'Darwin'   # macOS API 调用

# AI 客户端依赖
tenacity>=8.2.0             # 重试机制（双通道差异化重试策略）
pycld3>=0.22                # 高精度语言检测（可选，需编译工具链）
```

---

## 11. 总结与关键技术风险评估

### 11.1 技术选型总结

| 决策点 | 最终选择 | 关键理由 |
|-------|---------|---------|
| 编程语言 | **Python 3.11+** | AI生态最佳、开发效率高、PySide6成熟 |
| UI框架 | **PySide6 (Qt6)** | 原生Always-on-Top、系统托盘、QML声明式UI |
| 剪贴板监听 | **AddClipboardFormatListener + 轮询回退** | 事件驱动零CPU占用、跨平台兼容 |
| 语言检测 | **langdetect + pycld3 级联** | 短文本/长文本兼顾、准确率高 |
| AI客户端 | **httpx + 双通道抽象层（BaseAIClient）** | 翻译(DeepSeek API) + 语法检查(本地LLM)，统一OpenAI兼容接口，故障回退 |
| 打包 | **Nuitka + PyInstaller 回退** | 原生编译、启动快、体积小 |

### 11.2 关键技术风险评估

| 风险 | 影响 | 概率 | 缓解措施 |
|------|------|------|---------|
| **DeepSeek API 网络不可用** | 翻译功能无法使用 | 中 | 自动回退到本地 LLM 翻译；显示网络状态指示 |
| **DeepSeek API 调用费用** | 持续使用产生费用 | 低 | DeepSeek 定价低廉；主要在翻译任务使用；语法检查走本地免费通道 |
| **数据经云API传输** | 复制内容上传至 DeepSeek 服务器 | 低 | 翻译任务才上云（用户已知）；语法检查走本地；敏感内容用户可切换全本地模式 |
| **本地AI模型质量不足** | 语法检查结果不准确 | 中 | 支持用户自定义模型和base_url；推荐 Qwen2.5 等日语能力好的模型；可回退到 DeepSeek |
| **双端点同时不可用** | 所有AI功能不可用 | 低 | 启动时健康检查；UI 状态指示；暂停处理直到恢复 |
| **剪贴板监听竞争条件** | 多个应用同时操作剪贴板导致冲突 | 低 | 使用去重哈希和防抖机制；异常捕获与重试 |
| **PySide6 跨平台兼容性** | macOS/Linux 下窗口行为差异 | 中 | 优先保证Windows；使用Qt抽象层隔离平台差异 |
| **Nuitka 编译兼容性** | 某些C扩展无法被Nuitka编译 | 低 | 保留PyInstaller作为回退打包方案 |
| **长文本处理超时** | AI推理时间过长导致用户体验差 | 中 | 设置10K字符上限；DeepSeek 60s超时 + 本地LLM 30s超时差异化配置 |
| **配置文件损坏** | 用户自定义配置丢失 | 低 | 提供默认配置回退；配置文件自动备份 |
| **双通道路由配置错误** | 用户错误配置导致功能异常 | 低 | 路由配置校验；UI 中提供预设选项；支持一键恢复默认 |
| **误触发处理** | 用户复制了不想处理的内容 | 低 | 支持白名单/黑名单模式；提供暂停功能 |

### 11.3 开发路线图建议

```
Phase 1 - MVP（2-3周）
├── 剪贴板监听与内容读取
├── 语言检测（中文/日语/其他）
├── 基础AI调用（单步翻译）
├── 悬浮小窗显示结果
└── 剪贴板回写

Phase 2 - 核心功能完善（1-2周）
├── 双通道 AI 客户端实现（BaseAIClient / DeepSeekClient / LocalLLMClient）
├── AI 路由与回退机制
├── 分步翻译（DeepSeek CoT 提示词）
├── 日语语法检查（本地 LLM 提示词）
├── 响应解析与结构化展示
├── 系统托盘与窗口管理
└── 双通道配置管理

Phase 3 - 优化与打磨（1-2周）
├── 事件驱动剪贴板监听
├── 并发控制与防抖
├── 错误处理与重试
├── 性能优化
└── 打包与分发

Phase 4 - 跨平台与发布（1周）
├── macOS/Linux 适配
├── 安装包制作
├── CI/CD 配置
└── 文档与用户指南
```

### 11.4 最终建议

1. **优先保证 Windows 体验**：根据需求，Windows 是首要目标平台。充分利用 `AddClipboardFormatListener` 和 `win32clipboard` 实现最佳剪贴板监听体验。
2. **提示词是核心竞争力**：翻译和语法检查的质量高度依赖提示词设计。建议在 Phase 1 就投入时间设计高质量的 CoT 提示词，并在 Phase 2 通过大量测试用例迭代优化。
3. **保持架构简洁**：单进程 + asyncio 事件循环足以应对本项目的所有需求。避免过早引入微服务、插件系统等复杂架构。
4. **双通道配置友好**：提供清晰的设置界面，让用户能轻松配置 DeepSeek API Key 和本地 LLM 端点。支持预设模板（Ollama / llama.cpp / 自定义）。
5. **日志与可观测性**：从第一天起就加入结构化日志（`structlog` 或 `loguru`），便于排查双通道 AI 调用、路由决策和剪贴板处理的问题。日志中应区分 DeepSeek 和本地 LLM 的请求/响应。
6. **渐进式用户体验**：如果用户未配置 DeepSeek API Key，默认将翻译也路由到本地 LLM（全本地模式），降低使用门槛。用户可随时升级到双通道模式。

---

> 本文档是 LingStep 项目的技术决策记录和开发蓝图。所有技术选型均基于项目需求、团队能力和生态成熟度综合评估得出。随着项目推进，部分决策可能需要根据实际情况调整。