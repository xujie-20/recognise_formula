# 公式图片转 LaTeX

本地公式识别工具：上传打印或手写公式图片，输出 LaTeX 源码并实时渲染预览。默认使用 [PP-FormulaNet_plus-L](https://github.com/PaddlePaddle/PaddleOCR)（公式识别精度最高的开源模型之一，官方报告比 UniMERNet 高约 6%），可选切换 [UniMERNet](https://github.com/opendatalab/UniMERNet)；本地置信度不足时可自动降级到 Mathpix 在线 API。

## 功能

- 上传 / 拖拽 / 剪贴板粘贴 PNG、JPG、WebP 公式图片
- 支持打印公式与手写公式（可选手写增强预处理）
- 本地模型优先，低置信度自动调用 Mathpix
- NVIDIA GPU 加速（PyTorch CUDA 12.x / PaddlePaddle cu126）
- 浏览器内 KaTeX 实时渲染预览，LaTeX 源码可编辑、一键复制
- 冷淡学术风格网页，无第三方前端框架
- 背景公式流动特效：LaTeX 源码与渲染形态循环渐变，可随系统「减弱动态效果」自动关闭

## 环境要求

- Python 3.11（推荐 Conda 环境）
- Windows / Linux
- 约 12GB 可用磁盘空间（两个框架的 CUDA 运行时 + 模型权重）
- NVIDIA 独立显卡（可选，8GB 显存即可运行所有模型）

## 安装

1. 创建并激活 Conda 环境：

```bash
conda create -n formula_env python=3.11 -y
conda activate formula_env
```

2. 安装基础依赖：

```bash
pip install -r requirements.txt
```

3. 安装 CUDA 版深度学习框架（按使用的后端选择，建议都装）：

```bash
# PyTorch（UniMERNet 后端）
pip install torch==2.11.0 torchvision --index-url https://download.pytorch.org/whl/cu128

# PaddlePaddle（PP-FormulaNet 后端；Windows 目前最高 cu126，兼容 CUDA 12.8 驱动）
pip install paddlepaddle-gpu==3.3.1 -i https://www.paddlepaddle.org.cn/packages/stable/cu126/
```

> **两个框架都装时必须执行下面的版本统一**：paddlepaddle 会把 `nvidia-*-cu12` 系列库降级到与 torch 2.11 自带 DLL 冲突的版本，导致 `WinError 127`。统一回 torch 自带版本后两者可同进程共存：

```bash
pip install --no-deps nvidia-cudnn-cu12==9.19.0.56 nvidia-cublas-cu12==12.8.4.1 nvidia-cuda-runtime-cu12==12.8.57 nvidia-cufft-cu12==11.3.3.83 nvidia-curand-cu12==10.3.9.90 nvidia-cusolver-cu12==11.7.3.90 nvidia-cusparse-cu12==12.5.8.93
```

验证 GPU：

```bash
python -c "import torch; print(torch.cuda.is_available())"
python -c "import paddle; print(paddle.device.is_compiled_with_cuda())"
```

## 模型权重

- **PP-FormulaNet_plus-L**：首次运行识别时自动下载（来自 PaddleX 官方源），无需手动操作。
- **UniMERNet base**（备选后端）：运行 `python download_model.py` 下载到 `models/unimernet_base/`。

## 运行

```bash
python app.py
```

浏览器打开 `http://127.0.0.1:7860`：

1. 拖入、选择或粘贴公式图片
2. 点击「识别」
3. 查看 KaTeX 渲染预览，可直接编辑 LaTeX 源码（预览实时更新）并复制

## 配置

首次使用先复制配置模板（`config.yaml` 含本地密钥，已被 `.gitignore` 排除）：

```bash
cp config.example.yaml config.yaml
```

然后按需编辑 `config.yaml`：

```yaml
local:
  backend: "ppformulanet"      # ppformulanet（默认，精度更高）或 unimernet
  device: "cuda"               # cpu 或 cuda
  confidence_threshold: 0.6
  release_gpu_memory: true     # 每次识别后释放临时显存缓存
  unload_after_predict: false  # 每次识别后卸载模型以彻底释放显存（仅 unimernet 后端）

ppformulanet:
  # PP-FormulaNet_plus-L（精度最高）/ _plus-M / _plus-S / PP-FormulaNet-L
  model_name: "PP-FormulaNet_plus-L"
```

### 切换识别后端

- `backend: "ppformulanet"`：PP-FormulaNet，复杂打印公式精度最高。
- `backend: "unimernet"`：UniMERNet base，对手写公式友好，支持 `unload_after_predict` 彻底释放显存。

### Mathpix 在线降级（可选）

```yaml
online:
  enabled: true
  app_id: "your_app_id"
  app_key: "your_app_key"
```

在 [Mathpix 控制台](https://accounts.mathpix.com/) 注册获取。不配置时仅使用本地模型。

## 项目结构

```text
.
├── app.py                    # Flask Web 入口
├── pipeline.py               # 识别主流程（本地 → 在线降级，进程内单例）
├── pp_formula_recognizer.py  # PP-FormulaNet 封装（默认后端）
├── local_recognizer.py       # UniMERNet 封装（备选后端）
├── online_recognizer.py      # Mathpix API 封装
├── utils.py                  # 图片预处理与工具函数
├── download_model.py         # 下载 UniMERNet 权重
├── compare_models.py         # 双后端对比测试脚本（使用 tests_images/）
├── tests_images/             # 对比测试用公式图片
├── config.yaml               # 工具配置
├── unimernet_config.yaml     # UniMERNet 模型配置
├── requirements.txt
├── templates/
│   └── index.html            # 页面模板
├── static/
│   ├── css/style.css         # 冷淡学术风样式
│   ├── js/main.js            # 前端交互（上传/粘贴/识别/预览）
│   └── vendor/katex/         # 本地化 KaTeX 渲染库（离线可用）
└── models/                   # UniMERNet 权重（可选）
```

## 使用建议

1. **尽量裁剪为单个公式**：图片中只包含要识别的一个公式，周围留少许空白。
2. **保证清晰度和对比度**：手写公式建议光线充足、笔画清晰；拍照有阴影、光照不均时勾选「手写增强」，它会做背景光照归一化，显著提升识别率。
3. **复杂公式**：本地结果不理想时，开启 Mathpix 在线降级可获得更高准确率。

## 常见问题

### 1. PP-FormulaNet 首次识别很慢

首次运行需要下载模型权重（数百 MB），之后启动即秒级加载。

### 2. 报错 WinError 127 / cudnn_cnn64_9.dll 加载失败

torch 和 paddle 都自带 cudnn/cublas DLL，**必须先导入 torch 再导入 paddle**。本项目已在 `pp_formula_recognizer.py` 模块顶部处理；若你自己写脚本，请确保 `import torch` 在任何 `import paddle` / `import paddleocr` 之前。

### 3. 识别完成后 GPU 显存仍被占用

模型权重常驻显存是正常现象，可快速响应下一张图。`release_gpu_memory: true`（默认）会在每次识别后释放临时缓存。如需彻底释放，使用 UniMERNet 后端并设置 `unload_after_predict: true`（下次识别会重新加载模型）。

### 4. LaTeX 预览显示异常

预览使用浏览器端 KaTeX 渲染。个别模型输出包含 KaTeX 不支持的高级命令时，会以红色标出问题部分，可直接编辑源码修正，渲染实时更新。

### 5. 如何完全离线使用？

`online.enabled` 保持 `false`。KaTeX 已本地化到 `static/vendor/katex/`，无需外网。

## 致谢

- 本地识别：[PP-FormulaNet / PaddleOCR](https://github.com/PaddlePaddle/PaddleOCR)（Apache-2.0）、[UniMERNet](https://github.com/opendatalab/UniMERNet)
- 预览渲染：[KaTeX](https://katex.org/)（MIT）
- 在线识别：[Mathpix](https://mathpix.com/)

## License

本项目代码以 [MIT License](LICENSE) 发布。第三方组件（PaddleOCR、UniMERNet、KaTeX 等）遵循其各自原始许可证。
