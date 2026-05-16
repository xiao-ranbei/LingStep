import json
import os
from pathlib import Path


DEFAULT_CONFIG = {
    "deepseek": {
        "enabled": True,
        "base_url": "https://api.deepseek.com",
        "api_key": "",
        "model": "deepseek-chat",
        "timeout": 60,
        "max_tokens": 2048,
    },
    "local": {
        "enabled": True,
        "base_url": "http://localhost:11434/v1",
        "api_key": "not-needed",
        "model": "qwen2.5:7b",
        "timeout": 30,
        "max_tokens": 1024,
    },
    "routing": {
        "translation": "deepseek",
        "grammar_check": "local",
        "fallback_enabled": True,
    },
    "app": {
        "poll_interval_ms": 5000,
        "max_text_length": 10000,
        "min_text_length": 3,
        "window_width": 420,
        "window_height": 320,
        "always_on_top": True,
        "start_minimized": False,
    },
}


class ConfigManager:
    CONFIG_PATH = Path.home() / ".lingstep" / "config.json"
    _instance = None

    def __init__(self):
        self._config: dict = {}

    @classmethod
    def instance(cls) -> "ConfigManager":
        if cls._instance is None:
            cls._instance = cls()
            cls._instance.load()
        return cls._instance

    def load(self):
        if self.CONFIG_PATH.exists():
            raw = json.loads(self.CONFIG_PATH.read_text(encoding="utf-8"))
            self._config = _deep_merge(DEFAULT_CONFIG, raw)
        else:
            self._config = DEFAULT_CONFIG.copy()

    def save(self):
        self.CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
        self.CONFIG_PATH.write_text(
            json.dumps(self._config, indent=2, ensure_ascii=False), encoding="utf-8"
        )

    def get(self, key: str, default=None):
        keys = key.split(".")
        val = self._config
        for k in keys:
            if isinstance(val, dict):
                val = val.get(k)
            else:
                return default
        return val if val is not None else default

    def set(self, key: str, value):
        keys = key.split(".")
        target = self._config
        for k in keys[:-1]:
            target = target.setdefault(k, {})
        target[keys[-1]] = value

    @property
    def all(self) -> dict:
        return self._config

    @property
    def deepseek(self) -> dict:
        return self._config.get("deepseek", {})

    @property
    def local(self) -> dict:
        return self._config.get("local", {})

    @property
    def routing(self) -> dict:
        return self._config.get("routing", {})

    @property
    def app(self) -> dict:
        return self._config.get("app", {})


def _deep_merge(base: dict, override: dict) -> dict:
    result = base.copy()
    for key, value in override.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = _deep_merge(result[key], value)
        else:
            result[key] = value
    return result
