"""
配置管理模块
管理应用设置的读取和保存
"""

import json
import os
from typing import Any, Optional


DEFAULT_CONFIG = {
    "tesseract_path": r"C:\Program Files\Tesseract-OCR\tesseract.exe",
    "source_lang": "en",
    "target_lang": "zh-CN",
    "ocr_confidence_threshold": 30,
    "overlay_bg_color": "#FFFFFF",
    "overlay_text_color": "#000000",
    "overlay_padding": 2,
    "window_width": 1200,
    "window_height": 800,
    "hotkey": "ctrl+shift+t",
    "auto_translate_paste": True,
    "history_max": 50,
}


class ConfigManager:
    """配置管理器"""

    def __init__(self, config_dir: Optional[str] = None):
        """
        初始化配置管理器
        
        Args:
            config_dir: 配置文件存放目录，默认为应用所在目录
        """
        if config_dir is None:
            config_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        
        self.config_dir = config_dir
        self.config_path = os.path.join(config_dir, "config.json")
        self.config = dict(DEFAULT_CONFIG)
        
        self._load()

    def _load(self):
        """从文件加载配置"""
        if os.path.exists(self.config_path):
            try:
                with open(self.config_path, "r", encoding="utf-8") as f:
                    saved = json.load(f)
                    self.config.update(saved)
            except Exception as e:
                print(f"[配置加载失败] {e}，使用默认配置")

    def save(self):
        """保存配置到文件"""
        try:
            with open(self.config_path, "w", encoding="utf-8") as f:
                json.dump(self.config, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"[配置保存失败] {e}")

    def get(self, key: str, default: Any = None) -> Any:
        """获取配置项"""
        return self.config.get(key, default)

    def set(self, key: str, value: Any):
        """设置配置项并自动保存"""
        self.config[key] = value
        self.save()

    def reset(self):
        """重置为默认配置"""
        self.config = dict(DEFAULT_CONFIG)
        self.save()
