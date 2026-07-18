"""本地 PP-FormulaNet 公式识别模块（PaddleOCR 3.x）"""
import logging
from pathlib import Path
from typing import Tuple, Union

import numpy as np
from PIL import Image

# 必须先于 paddle 导入 torch：两者都自带 cudnn/cublas DLL，
# Windows 上后加载方会绑定到已加载的同名模块，版本混用会导致 WinError 127
try:
    import torch  # noqa: F401
except ImportError:
    pass

from utils import load_config, preprocess_image, read_image

logger = logging.getLogger(__name__)


class PPFormulaRecognizer:
    """基于 PaddleOCR PP-FormulaNet 的本地公式识别器，支持打印和手写公式。"""

    def __init__(self, config: dict = None):
        if config is None:
            config = load_config()
        self.cfg = config.get("local", {})
        self.pp_cfg = config.get("ppformulanet", {})
        self.model_name = self.pp_cfg.get("model_name", "PP-FormulaNet_plus-L")
        self.device = self._resolve_device(self.cfg.get("device", "cpu"))
        self._pipeline = None

    @staticmethod
    def _resolve_device(device: str) -> str:
        """解析为 PaddleOCR 的设备字符串：gpu / cpu。"""
        if device.lower() == "cuda":
            try:
                import paddle

                if paddle.device.is_compiled_with_cuda():
                    return "gpu"
            except Exception:
                pass
        return "cpu"

    @property
    def is_loaded(self) -> bool:
        return self._pipeline is not None

    def _load(self):
        """延迟加载 PP-FormulaNet 管线；首次调用时会自动下载模型权重。"""
        if self.is_loaded:
            return

        try:
            from paddleocr import FormulaRecognitionPipeline

            logger.info(
                f"正在加载 PP-FormulaNet（{self.model_name}），设备：{self.device}；"
                "首次运行会自动下载模型权重"
            )
            self._pipeline = FormulaRecognitionPipeline(
                formula_recognition_model_name=self.model_name,
                use_doc_orientation_classify=False,
                use_doc_unwarping=False,
                use_layout_detection=False,
                device=self.device,
            )
            logger.info("PP-FormulaNet 模型加载完成")
        except Exception as e:
            logger.error(f"加载 PP-FormulaNet 失败：{e}")
            raise

    @staticmethod
    def _extract_latex(res) -> str:
        """从 PaddleOCR 结果对象中提取 LaTeX 字符串。"""
        data = None
        for getter in (
            lambda: res.json["res"],
            lambda: res["res"],
            lambda: res,
        ):
            try:
                data = getter()
                break
            except Exception:
                continue
        if not isinstance(data, dict):
            return ""

        formulas = data.get("formula_res_list") or []
        if formulas:
            return formulas[0].get("rec_formula", "") or ""
        return data.get("rec_formula", "") or ""

    def predict(
        self,
        image: Union[Image.Image, str, Path, bytes],
        enhance_handwriting: bool = False,
        return_confidence: bool = True,
    ) -> Union[str, Tuple[str, float]]:
        """
        对单张图片进行本地识别。
        若 return_confidence=True，返回 (latex, confidence)；否则返回 latex。
        confidence 为启发式估计值，仅用于触发在线降级阈值。
        """
        self._load()

        pil_img = read_image(image)
        processed = preprocess_image(
            pil_img,
            enhance_handwriting=enhance_handwriting,
            max_size=self.cfg.get("max_size", 1024),
        )

        try:
            results = self._pipeline.predict(input=np.array(processed.convert("RGB")))
            latex = ""
            for res in results or []:
                latex = self._extract_latex(res)
                if latex:
                    break
        except Exception as e:
            logger.error(f"本地识别失败：{e}")
            latex = ""

        if self.device == "gpu" and self.cfg.get("release_gpu_memory", True):
            try:
                import paddle

                paddle.device.cuda.empty_cache()
            except Exception:
                pass

        if not return_confidence:
            return latex

        confidence = self._estimate_confidence(latex)
        return latex, confidence

    @staticmethod
    def _estimate_confidence(latex: str) -> float:
        """启发式置信度估计，仅用于触发降级阈值。"""
        if not latex or latex.strip() == "":
            return 0.0
        score = 0.7
        if any(c in latex for c in [r"\\", r"{", r"}", r"_", r"^", r"\frac", r"\sum", r"\int"]):
            score += 0.15
        if len(latex) < 3:
            score -= 0.3
        return min(1.0, max(0.0, score))

    @staticmethod
    def from_config(path: Path = None) -> "PPFormulaRecognizer":
        return PPFormulaRecognizer(load_config(path))
