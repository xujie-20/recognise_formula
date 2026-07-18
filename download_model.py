"""手动下载 UniMERNet 本地模型权重脚本

用法：
    python download_model.py

脚本会默认从 ModelScope 镜像下载 wanderkid/unimernet_base
保存到项目根目录的 models/unimernet_base/ 文件夹。
下载完成后，LocalRecognizer 会自动使用该权重。
"""
import os
import sys

os.environ['HF_HUB_DISABLE_SYMLINKS_WARNING'] = '1'

from modelscope import snapshot_download

DEFAULT_MODEL_ID = 'wanderkid/unimernet_base'


def main():
    model_id = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_MODEL_ID
    local_dir = os.path.abspath(f'models/{model_id.split("/")[-1]}')
    os.makedirs(local_dir, exist_ok=True)

    print(f'正在下载 {model_id} 到 {local_dir}...', flush=True)
    snapshot_download(model_id, local_dir=local_dir)
    print('下载完成', flush=True)
    print(f'请确认目录包含：{local_dir}/unimernet_base.pth')


if __name__ == "__main__":
    main()
