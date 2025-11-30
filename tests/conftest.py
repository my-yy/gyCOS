"""
PyCos测试配置文件
提供测试夹具和共享配置
"""

import os
import tempfile
import shutil
from pathlib import Path
import pytest
import mongomock
from unittest.mock import Mock

# 添加项目根目录到Python路径
import sys
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from config import Config, DEFAULT_CONFIG


@pytest.fixture
def temp_dir():
    """创建临时目录"""
    temp_path = tempfile.mkdtemp()
    yield Path(temp_path)
    shutil.rmtree(temp_path)


@pytest.fixture
def test_config(temp_dir):
    """创建测试配置"""
    config = Config()
    # 覆盖关键配置为测试路径
    config.MONGO_URI = "mongodb://127.0.0.1:27017"
    config.MONGO_DB = "test_pycos"
    config.HDD_BASE_PATH = temp_dir / "hdd"
    config.FILELIST_DIR = temp_dir / "filelist"
    config.SMALL_FILE_THRESHOLD = 1024  # 1KB用于测试
    config.FAST_MD5_THRESHOLD = 512     # 512B用于测试
    config.VOLUME_MAX_SIZE = 2048       # 2KB用于测试
    return config


@pytest.fixture
def mock_mongo_client():
    """创建模拟MongoDB客户端"""
    return mongomock.MongoClient()


@pytest.fixture
def mock_db(mock_mongo_client):
    """创建模拟数据库"""
    return mock_mongo_client.test_pycos


@pytest.fixture
def sample_files(temp_dir):
    """创建示例文件用于测试"""
    files = {}
    
    # 创建小文件
    small_file = temp_dir / "small.txt"
    small_file.write_text("Hello, World!", encoding='utf-8')
    files['small'] = small_file
    
    # 创建中等文件
    medium_file = temp_dir / "medium.txt"
    medium_content = "A" * 1500  # 1.5KB
    medium_file.write_text(medium_content, encoding='utf-8')
    files['medium'] = medium_file
    
    # 创建大文件
    large_file = temp_dir / "large.txt"
    large_content = "B" * 3000  # 3KB
    large_file.write_text(large_content, encoding='utf-8')
    files['large'] = large_file
    
    # 创建目录结构
    subdir = temp_dir / "subdir"
    subdir.mkdir()
    sub_file = subdir / "sub.txt"
    sub_file.write_text("Sub file content", encoding='utf-8')
    files['sub'] = sub_file
    
    # 创建需要跳过的文件
    skip_file = temp_dir / ".DS_Store"
    skip_file.write_text("skip me", encoding='utf-8')
    files['skip'] = skip_file
    
    # 创建node_modules目录
    node_dir = temp_dir / "node_modules"
    node_dir.mkdir()
    node_file = node_dir / "package.json"
    node_file.write_text('{"name": "test"}', encoding='utf-8')
    files['node'] = node_file
    
    return files


@pytest.fixture
def sample_file_md5s():
    """预计算的文件MD5值"""
    return {
        'small': '65a8e27d8879283831b664bd8b7f0ad4',  # "Hello, World!"
        'medium': None,  # 需要动态计算
        'large': None,   # 需要动态计算
        'sub': 'c860e3a6a4f871b6195e883a0f9a3f65',  # "Sub file content"
    }


@pytest.fixture
def mock_env_vars(monkeypatch):
    """模拟环境变量"""
    test_vars = {
        'PYCOS_MONGO_URI': 'mongodb://test:uri',
        'PYCOS_HDD_BASE_PATH': '/test/hdd/path'
    }
    
    for key, value in test_vars.items():
        monkeypatch.setenv(key, value)
    
    return test_vars


@pytest.fixture(autouse=True)
def cleanup_mongo_connections():
    """清理MongoDB连接"""
    yield
    # 测试后清理
    pass