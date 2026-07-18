"""图片预处理与通用工具函数"""
import io
import logging
from pathlib import Path
from typing import Tuple

import cv2
import numpy as np
from PIL import Image, ImageOps
import yaml

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)


def load_config(path: Path = None) -> dict:
    """加载 YAML 配置，默认读取项目根目录 config.yaml。"""
    if path is None:
        path = Path(__file__).parent / "config.yaml"
    if not path.exists():
        logger.warning("config.yaml 不存在，使用默认配置")
        return {}
    with path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def read_image(image_source) -> Image.Image:
    """统一读取图片：支持 PIL.Image、文件路径、bytes、numpy 数组。"""
    if isinstance(image_source, Image.Image):
        return image_source.convert("RGB")
    if isinstance(image_source, (str, Path)):
        return Image.open(image_source).convert("RGB")
    if isinstance(image_source, bytes):
        return Image.open(io.BytesIO(image_source)).convert("RGB")
    if isinstance(image_source, np.ndarray):
        # OpenCV 默认 BGR，需要转换
        rgb = cv2.cvtColor(image_source, cv2.COLOR_BGR2RGB)
        return Image.fromarray(rgb)
    raise TypeError(f"不支持的图片类型：{type(image_source)}")


def preprocess_image(image: Image.Image, enhance_handwriting: bool = False, max_size: int = 1024) -> Image.Image:
    """
    通用图片预处理。
    - 缩放到合理尺寸
    - 打印公式：轻微灰度增强对比度
    - 手写公式：二值化、去噪
    """
    # 1. 缩放
    w, h = image.size
    if max(w, h) > max_size:
        scale = max_size / max(w, h)
        new_size = (int(w * scale), int(h * scale))
        image = image.resize(new_size, Image.Resampling.LANCZOS)

    # 2. 转为灰度图
    gray = ImageOps.grayscale(image)

    if enhance_handwriting:
        # 手写增强：背景光照归一化（除法平坦化）+ 自动对比度
        # 大核中值滤波估计背景光照，消除拍照手写图的光照不均和背景噪点；
        # 不做自适应二值化（会产生空心笔画和满屏噪点，严重干扰识别）
        img_array = np.array(gray)
        h, w = img_array.shape
        k = max(15, min(h, w) // 12)
        if k % 2 == 0:
            k += 1
        k = min(k, 99)
        background = cv2.medianBlur(img_array, k)
        normalized = cv2.divide(img_array, background, scale=255)
        enhanced = ImageOps.autocontrast(Image.fromarray(normalized), cutoff=1)
        return enhanced.convert("RGB")

    # 打印公式：自动对比度增强
    enhanced = ImageOps.autocontrast(gray, cutoff=0)
    return enhanced.convert("RGB")


def pil_to_bytes(image: Image.Image, format: str = "PNG") -> bytes:
    """将 PIL 图片转为 bytes，用于在线 API 上传。"""
    buf = io.BytesIO()
    image.save(buf, format=format)
    return buf.getvalue()
