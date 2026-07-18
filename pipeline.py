"""主流程：预处理 → 本地识别 → 在线降级 → 返回结果"""
import logging
from pathlib import Path
from typing import Union

from PIL import Image

from online_recognizer import MathpixRecognizer
from utils import load_config, read_image

logger = logging.getLogger(__name__)


def _make_local_recognizer(config: dict):
    """根据配置选择本地识别后端：ppformulanet（默认）或 unimernet。"""
    backend = config.get("local", {}).get("backend", "ppformulanet").lower()
    if backend == "unimernet":
        from local_recognizer import LocalRecognizer

        return LocalRecognizer(config)
    from pp_formula_recognizer import PPFormulaRecognizer

    return PPFormulaRecognizer(config)


class FormulaPipeline:
    def __init__(self, config: dict = None):
        self.config = config or load_config()
        self.local = _make_local_recognizer(self.config)
        self.online = MathpixRecognizer(self.config)
        self.threshold = self.config.get("local", {}).get("confidence_threshold", 0.6)

    def recognize(
        self,
        image: Union[Image.Image, str, Path, bytes],
        enhance_handwriting: bool = False,
    ) -> dict:
        """
        识别主流程。
        返回字典：
        {
            "latex": str,
            "source": "local" | "online" | "failed",
            "confidence": float,
            "message": str,
        }
        """
        pil_img = read_image(image)
        try:
            latex, confidence = self.local.predict(
                pil_img, enhance_handwriting=enhance_handwriting, return_confidence=True
            )
        except Exception as e:
            logger.error(f"本地模型加载/识别失败：{e}")
            latex = ""
            confidence = 0.0
            # 如果配置了在线 API，仍尝试在线降级
            online_latex = self.online.recognize(pil_img)
            if online_latex:
                return {
                    "latex": online_latex,
                    "source": "online",
                    "confidence": 1.0,
                    "message": f"本地模型失败：{e}；已由 Mathpix 在线识别完成",
                }
            return {
                "latex": "",
                "source": "failed",
                "confidence": 0.0,
                "message": f"本地模型失败：{e}。请检查网络或手动下载权重（见 README）。",
            }

        # 本地置信度足够，直接返回
        if confidence >= self.threshold:
            return {
                "latex": latex,
                "source": "local",
                "confidence": confidence,
                "message": "本地模型识别成功",
            }

        logger.info(f"本地置信度 {confidence:.2f} 低于阈值 {self.threshold}，尝试在线降级")

        # 在线降级
        online_latex = self.online.recognize(pil_img)
        if online_latex:
            return {
                "latex": online_latex,
                "source": "online",
                "confidence": 1.0,
                "message": "本地模型置信度不足，已由 Mathpix 在线识别完成",
            }

        # 两者都失败
        return {
            "latex": latex,
            "source": "failed",
            "confidence": confidence,
            "message": "本地识别置信度低，且在线 API 不可用/失败，返回本地最佳结果",
        }


_pipeline_instance: FormulaPipeline = None


def get_pipeline() -> FormulaPipeline:
    """进程内单例，避免每次请求都重新加载模型。"""
    global _pipeline_instance
    if _pipeline_instance is None:
        _pipeline_instance = FormulaPipeline()
    return _pipeline_instance


def recognize_formula(image, enhance_handwriting: bool = False) -> dict:
    """对外统一入口，方便 Web 接口调用。"""
    return get_pipeline().recognize(image, enhance_handwriting=enhance_handwriting)
