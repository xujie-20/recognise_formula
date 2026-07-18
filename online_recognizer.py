"""Mathpix API 在线识别模块（降级方案）"""
import base64
import logging
from pathlib import Path
from typing import Optional

import requests
from PIL import Image

from utils import load_config, pil_to_bytes

logger = logging.getLogger(__name__)


class MathpixRecognizer:
    def __init__(self, config: dict = None):
        if config is None:
            config = load_config()
        self.cfg = config.get("online", {})
        self.app_id = self.cfg.get("app_id", "")
        self.app_key = self.cfg.get("app_key", "")
        self.api_url = self.cfg.get("api_url", "https://api.mathpix.com/v3/text")
        self.enabled = self.cfg.get("enabled", False)
        self.max_calls = self.cfg.get("max_calls", 100)
        self._calls = 0

    def is_available(self) -> bool:
        return self.enabled and bool(self.app_id) and bool(self.app_key) and self._calls < self.max_calls

    def recognize(self, image: Image.Image) -> Optional[str]:
        """调用 Mathpix /v3/text，返回 LaTeX 字符串；失败返回 None。"""
        if not self.is_available():
            logger.info("Mathpix 未启用或额度耗尽，跳过在线识别")
            return None

        headers = {
            "app_id": self.app_id,
            "app_key": self.app_key,
            "Content-type": "application/json",
        }
        image_data = pil_to_bytes(image, format="PNG")
        payload = {
            "src": f"data:image/png;base64,{base64.b64encode(image_data).decode('utf-8')}",
            "formats": ["latex_styled"],
            "math_types": ["latex_styled"],
            "metadata": {"improve_algorithm": True},
        }

        try:
            response = requests.post(self.api_url, json=payload, headers=headers, timeout=30)
            response.raise_for_status()
            data = response.json()
            self._calls += 1
            latex = data.get("latex_styled") or data.get("latex") or data.get("text", "")
            logger.info("Mathpix 在线识别成功")
            return latex
        except requests.exceptions.RequestException as e:
            logger.warning(f"Mathpix API 请求失败：{e}")
            return None
        except Exception as e:
            logger.warning(f"Mathpix 解析失败：{e}")
            return None

    @staticmethod
    def from_config(path: Path = None) -> "MathpixRecognizer":
        return MathpixRecognizer(load_config(path))
