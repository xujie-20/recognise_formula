"""Web 界面入口：Flask + 原生 HTML/CSS/JS（冷淡学术风格）"""
import logging
import sys
import threading
import time

from flask import Flask, jsonify, render_template, request

# Windows 终端默认编码可能不是 UTF-8，强制重配输出编码以便日志中文正常显示
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

from pipeline import recognize_formula

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

app = Flask(__name__)
# 模板改动自动生效，避免改动页面后忘记重启看不到更新
app.config["TEMPLATES_AUTO_RELOAD"] = True
# 模型推理不是线程安全的，串行化处理识别请求
_infer_lock = threading.Lock()


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/recognize", methods=["POST"])
def api_recognize():
    file = request.files.get("image")
    if file is None or file.filename == "":
        return jsonify({"ok": False, "message": "请先上传图片"}), 400

    enhance = request.form.get("enhance_handwriting", "false").lower() == "true"

    try:
        img_bytes = file.read()
        started = time.perf_counter()
        with _infer_lock:
            result = recognize_formula(img_bytes, enhance_handwriting=enhance)
        elapsed_ms = int((time.perf_counter() - started) * 1000)
    except Exception as e:
        logger.exception("识别接口异常")
        return jsonify({"ok": False, "message": f"识别失败：{e}"}), 500

    return jsonify(
        {
            "ok": True,
            "latex": result.get("latex", ""),
            "source": result.get("source", ""),
            "confidence": result.get("confidence", 0.0),
            "message": result.get("message", ""),
            "elapsed_ms": elapsed_ms,
        }
    )


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=7860, debug=False)
