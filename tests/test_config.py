"""
配置管理测试
"""

import os
import pdb

import pytest
from pathlib import Path
from unittest.mock import patch

from config import Config, DEFAULT_CONFIG


class TestConfig:
    """配置类测试"""
    
    # def test_default_config_loading(self):
    #     """测试默认配置加载"""
    #     config = Config()
    #
    #     # 检查关键配置项
    #     assert hasattr(config, 'MONGO_URI')
    #     assert hasattr(config, 'MONGO_DB')
    #     assert hasattr(config, 'HDD_BASE_PATH')
    #     assert hasattr(config, 'FILELIST_DIR')
    #     assert hasattr(config, 'SMALL_FILE_THRESHOLD')
    #     assert hasattr(config, 'FAST_MD5_THRESHOLD')
    #     assert hasattr(config, 'VOLUME_MAX_SIZE')
    #     assert hasattr(config, 'SKIP_PATTERNS')
    #
    #     # 检查默认值
    #     assert config.MONGO_DB == 'pycos'
    #     assert config.SMALL_FILE_THRESHOLD == 200 * 1024 * 1024  # 200MB
    #     assert config.FAST_MD5_THRESHOLD == 1024 * 1024  # 1MB
    #     assert config.VOLUME_MAX_SIZE == 1024 * 1024 * 1024  # 1GB
    #     assert isinstance(config.SKIP_PATTERNS, list)
    #     assert '.DS_Store' in config.SKIP_PATTERNS
    #     assert 'node_modules' in config.SKIP_PATTERNS
    
    def test_from_env_with_no_env_vars(self, monkeypatch):
        """测试无环境变量时的配置加载"""
        # 清除相关环境变量
        for key in ['PYCOS_MONGO_URI', 'PYCOS_HDD_BASE_PATH']:
            monkeypatch.delenv(key, raising=False)
        
        config = Config.from_env()
        
        # 应该使用默认值
        assert config.MONGO_URI == DEFAULT_CONFIG['MONGO_URI']
        assert config.HDD_BASE_PATH == DEFAULT_CONFIG['HDD_BASE_PATH']
    

    
    def test_from_env_partial_override(self, monkeypatch):
        """测试部分环境变量覆盖"""
        monkeypatch.setenv('GYCOS_MONGO_URI', 'mongodb://custom:uri')
        # 不设置 PYCOS_HDD_BASE_PATH
        
        config = Config.from_env()
        
        # 只有设置的变量被覆盖
        assert config.MONGO_URI == 'mongodb://custom:uri'
        assert config.HDD_BASE_PATH == DEFAULT_CONFIG['HDD_BASE_PATH']
    
    def test_config_attributes_immutability(self):
        """测试配置属性的可访问性"""
        config = Config()
        
        # 应该能够读取所有属性
        for key in DEFAULT_CONFIG.keys():
            assert hasattr(config, key)
            value = getattr(config, key)
            assert value is not None
    
    # def test_skip_patterns_content(self):
    #     """测试跳过模式内容"""
    #     config = Config()
    #
    #     expected_patterns = [
    #         '.DS_Store',
    #         'node_modules',
    #         '.git',
    #         '__pycache__',
    #         '.pytest_cache',
    #         '.venv',
    #         'venv',
    #         '.idea',
    #         '.vscode'
    #     ]
    #
    #     for pattern in expected_patterns:
    #         assert pattern in config.SKIP_PATTERNS
    
    # def test_path_types(self):
    #     """测试路径类型"""
    #     config = Config()
    #
    #     # FILELIST_DIR 应该是 Path 对象
    #     assert isinstance(config.FILELIST_DIR, Path)
    #
    #     # HDD_BASE_PATH 应该是 Path 对象
    #     assert isinstance(config.HDD_BASE_PATH, Path)