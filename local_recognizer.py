"""本地 UniMERNet 公式识别模块"""
import argparse
import logging
from pathlib import Path
from typing import Tuple, Union

import torch
from PIL import Image

from utils import load_config, preprocess_image, read_image

logger = logging.getLogger(__name__)


class LocalRecognizer:
    """基于 UniMERNet 的本地公式识别器，支持打印和手写公式。"""

    def __init__(self, config: dict = None):
        if config is None:
            config = load_config()
        self.cfg = config.get("local", {})
        self.device = self._resolve_device(self.cfg.get("device", "cpu"))
        self.cfg_path = self.cfg.get("unimernet_config", "unimernet_config.yaml")
        self._model = None
        self._vis_processor = None

    @staticmethod
    def _resolve_device(device: str) -> torch.device:
        if device.lower() == "cuda" and torch.cuda.is_available():
            return torch.device("cuda")
        return torch.device("cpu")

    @property
    def is_loaded(self) -> bool:
        return self._model is not None and self._vis_processor is not None

    def _load(self):
        """延迟加载 UniMERNet 模型和图像处理器。"""
        if self.is_loaded:
            # 模型已加载但当前在 CPU 上时，切回 GPU
            if self.device.type == "cuda" and self._model is not None:
                first_param = next(self._model.parameters(), None)
                if first_param is not None and first_param.device.type != "cuda":
                    logger.info("将模型从 CPU 切回 GPU")
                    self._model = self._model.to(self.device)
            return

        try:
            from unimernet.common.config import Config
            import unimernet.tasks as tasks
            from unimernet.processors import load_processor

            logger.info(f"正在加载 UniMERNet 模型，设备：{self.device}")

            cfg_path = Path(self.cfg_path)
            if not cfg_path.is_absolute():
                cfg_path = Path(__file__).parent / cfg_path

            if not cfg_path.exists():
                raise FileNotFoundError(f"找不到 UniMERNet 配置文件：{cfg_path}")

            args = argparse.Namespace(cfg_path=str(cfg_path), options=None)
            cfg = Config(args)
            task = tasks.setup_task(cfg)
            self._model = task.build_model(cfg).to(self.device)
            self._model.eval()

            vis_cfg = cfg.config.datasets.formula_rec_eval.vis_processor.eval
            self._vis_processor = load_processor("formula_image_eval", vis_cfg)

            logger.info("UniMERNet 模型加载完成")
        except Exception as e:
            logger.error(f"加载 UniMERNet 失败：{e}")
            raise

    def predict(
        self,
        image: Union[Image.Image, str, Path, bytes],
        enhance_handwriting: bool = False,
        return_confidence: bool = True,
    ) -> Union[str, Tuple[str, float]]:
        """
        对单张图片进行本地识别。
        若 return_confidence=True，返回 (latex, confidence)；否则返回 latex。
        """
        self._load()

        pil_img = read_image(image)
        processed = preprocess_image(
            pil_img,
            enhance_handwriting=enhance_handwriting,
            max_size=self.cfg.get("max_size", 1024),
        )

        try:
            image_tensor = self._vis_processor(processed).unsqueeze(0).to(self.device)
            with torch.no_grad():
                output = self._model.generate({"image": image_tensor})
            latex = output["pred_str"][0]
        except Exception as e:
            logger.error(f"本地识别失败：{e}")
            latex = ""

        if not return_confidence:
            return latex

        confidence = self._estimate_confidence(latex)

        if self.device.type == "cuda" and self.cfg.get("release_gpu_memory", True):
            reserved_before = torch.cuda.memory_reserved() / 1024 ** 2
            torch.cuda.empty_cache()
            reserved_after = torch.cuda.memory_reserved() / 1024 ** 2
            logger.info(
                f"已释放 GPU 缓存：reserved {reserved_before:.1f} MB -> {reserved_after:.1f} MB"
            )

        if self.cfg.get("unload_after_predict", False):
            self._unload()

        return latex, confidence

    def _unload(self):
        """识别后将模型移回 CPU 内存，释放 GPU 显存；下次识别时自动切回 GPU。"""
        if self._model is not None and self.device.type == "cuda":
            self._model = self._model.to("cpu")
            torch.cuda.empty_cache()
            logger.info("已将模型移回 CPU 内存，GPU 显存已释放")
        elif self.device.type == "cuda":
            torch.cuda.empty_cache()
            logger.info("已调用 torch.cuda.empty_cache()")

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
    def from_config(path: Path = None) -> "LocalRecognizer":
        return LocalRecognizer(load_config(path))
