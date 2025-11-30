import os
from pathlib import Path

# 默认配置
DEFAULT_CONFIG = {
    # MongoDB配置
    'MONGO_URI': 'mongodb://localhost:27017/',
    'MONGO_DB': 'gycos',

    # 路径配置
    'FILELIST_DIR': Path.home() / 'gyCOS' / 'FileList',
    'HDD_BASE_PATH': '/Volumes/HDD',  # 需要用户根据实际情况修改，程序会自动创建md5_repo子目录

    # 文件大小阈值（字节）
    'SMALL_FILE_THRESHOLD': 200 * 1024 * 1024,  # 200MB
    'FAST_MD5_THRESHOLD': 1024 * 1024,  # 1MB
    'VOLUME_MAX_SIZE': 1024 * 1024 * 1024,  # 1GB

    # 跳过的文件夹和文件
    'SKIP_PATTERNS': [
        '.DS_Store',
        '._*',
        'node_modules',
        '__pycache__',
        '.pytest_cache',
        '.venv',
        'venv',
        '.idea',
        '.vscode'
    ]
}

class Config:
    def __init__(self):
        for key, value in DEFAULT_CONFIG.items():
            setattr(self, key, value)

    @classmethod
    def from_env(cls):
        config = cls()
        # 可以从环境变量覆盖配置
        if 'GYCOS_MONGO_URI' in os.environ:
            config.MONGO_URI = os.environ['GYCOS_MONGO_URI']
        if 'GYCOS_HDD_BASE_PATH' in os.environ:
            config.HDD_BASE_PATH = Path(os.environ['GYCOS_HDD_BASE_PATH'])
        if 'GYCOS_MONGO_DB' in os.environ:
            config.MONGO_DB = os.environ['GYCOS_MONGO_DB']
        if 'GYCOS_FILELIST_DIR' in os.environ:
            config.FILELIST_DIR = Path(os.environ['GYCOS_FILELIST_DIR'])

        return config
