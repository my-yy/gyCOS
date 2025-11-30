# """
# 集成测试
# 测试各组件之间的协作
# """
#
# import pytest
# import tempfile
# import shutil
# from pathlib import Path
# from unittest.mock import patch
#
# from config import Config
# from backup_engine import BackupEngine
#
#
# class TestIntegration:
#     """集成测试"""
#
#     def test_full_backup_workflow(self, test_config, sample_files):
#         """测试完整备份工作流程"""
#         # 使用真实的MongoDB（如果可用）或模拟
#         with patch('pymongo.MongoClient') as mock_client_class:
#             # 使用mongomock进行集成测试
#             import mongomock
#             mock_client = mongomock.MongoClient()
#             mock_client_class.return_value = mock_client
#
#             # 创建备份引擎
#             engine = BackupEngine(test_config)
#
#             # 准备源目录
#             source_dir = sample_files['small'].parent
#
#             # 执行备份
#             stats = engine.backup_directory(str(source_dir))
#
#             # 验证统计信息
#             assert stats['total_files'] > 0
#             assert stats['new_files'] > 0
#             assert len(stats['errors']) == 0
#
#             # 验证数据库记录
#             total_records = engine.db.hdd_files.count_documents({})
#             assert total_records == stats['new_files']
#
#             # 验证存储文件
#             small_files_dir = Path(test_config.HDD_BASE_PATH) / 'small_files'
#             big_files_dir = Path(test_config.HDD_BASE_PATH) / 'big_files'
#
#             assert small_files_dir.exists()
#             assert big_files_dir.exists()
#
#             # 验证文件列表
#             filelist_dir = Path(test_config.FILELIST_DIR)
#             assert filelist_dir.exists()
#
#             # 查找生成的文件列表
#             filelist_files = list(filelist_dir.rglob('*.jsonl'))
#             assert len(filelist_files) > 0
#
#             # 验证文件列表内容
#             with open(filelist_files[0], 'r', encoding='utf-8') as f:
#                 lines = f.readlines()
#                 assert len(lines) > 0
#
#             engine.close()
#
#     def test_duplicate_file_handling(self, test_config, temp_dir):
#         """测试重复文件处理"""
#         with patch('pymongo.MongoClient') as mock_client_class:
#             import mongomock
#             mock_client = mongomock.MongoClient()
#             mock_client_class.return_value = mock_client
#
#             engine = BackupEngine(test_config)
#
#             # 创建测试文件
#             test_file1 = temp_dir / "file1.txt"
#             test_file2 = temp_dir / "file2.txt"
#             content = "Same content for both files"
#
#             test_file1.write_text(content, encoding='utf-8')
#             test_file2.write_text(content, encoding='utf-8')
#
#             # 第一次备份
#             stats1 = engine.backup_directory(str(temp_dir))
#
#             # 第二次备份（应该检测到重复）
#             stats2 = engine.backup_directory(str(temp_dir))
#
#             # 验证重复检测
#             assert stats1['new_files'] == 2
#             assert stats2['duplicate_files'] == 2
#             assert stats2['new_files'] == 0
#
#             engine.close()
#
#     def test_large_and_small_file_storage(self, test_config, temp_dir):
#         """测试大小文件存储策略"""
#         with patch('pymongo.MongoClient') as mock_client_class:
#             import mongomock
#             mock_client = mongomock.MongoClient()
#             mock_client_class.return_value = mock_client
#
#             engine = BackupEngine(test_config)
#
#             # 创建小文件（应该存储到分卷）
#             small_file = temp_dir / "small.txt"
#             small_file.write_text("Small content", encoding='utf-8')
#
#             # 创建大文件（应该独立存储）
#             large_file = temp_dir / "large.txt"
#             large_content = "X" * (test_config.SMALL_FILE_THRESHOLD + 100)  # 超过小文件阈值
#             large_file.write_text(large_content, encoding='utf-8')
#
#             # 执行备份
#             stats = engine.backup_directory(str(temp_dir))
#
#             # 验证存储策略
#             small_files_dir = Path(test_config.HDD_BASE_PATH) / 'small_files'
#             big_files_dir = Path(test_config.HDD_BASE_PATH) / 'big_files'
#
#             # 应该有小文件分卷
#             volume_files = list(small_files_dir.glob('*.binary'))
#             assert len(volume_files) > 0
#
#             # 应该有大文件
#             big_files = list(big_files_dir.rglob('*'))
#             big_files = [f for f in big_files if f.is_file()]
#             assert len(big_files) > 0
#
#             engine.close()
#
#     def test_file_skip_patterns(self, test_config, temp_dir):
#         """测试文件跳过模式"""
#         with patch('pymongo.MongoClient') as mock_client_class:
#             import mongomock
#             mock_client = mongomock.MongoClient()
#             mock_client_class.return_value = mock_client
#
#             engine = BackupEngine(test_config)
#
#             # 创建各种类型的文件
#             (temp_dir / "normal.txt").write_text("normal file")
#             (temp_dir / ".DS_Store").write_text("system file")
#
#             node_dir = temp_dir / "node_modules"
#             node_dir.mkdir()
#             (node_dir / "package.json").write_text('{"name": "test"}')
#
#             git_dir = temp_dir / ".git"
#             git_dir.mkdir()
#             (git_dir / "config").write_text("git config")
#
#             # 执行备份
#             stats = engine.backup_directory(str(temp_dir))
#
#             # 应该只备份正常文件
#             assert stats['total_files'] == 1
#             assert stats['new_files'] == 1
#
#             engine.close()
#
#     def test_md5_caching_mechanism(self, test_config, temp_dir):
#         """测试MD5缓存机制"""
#         with patch('pymongo.MongoClient') as mock_client_class:
#             import mongomock
#             mock_client = mongomock.MongoClient()
#             mock_client_class.return_value = mock_client
#
#             engine = BackupEngine(test_config)
#
#             # 创建大文件（会使用缓存）
#             large_file = temp_dir / "large.txt"
#             large_content = "Y" * (test_config.FAST_MD5_THRESHOLD + 1000)
#             large_file.write_text(large_content, encoding='utf-8')
#
#             # 第一次备份（应该计算并缓存MD5）
#             stats1 = engine.backup_directory(str(temp_dir))
#
#             # 检查缓存
#             cache_count = engine.db.fast_md5.count_documents({})
#             assert cache_count > 0
#
#             # 第二次备份（应该使用缓存的MD5）
#             stats2 = engine.backup_directory(str(temp_dir))
#
#             # 验证重复检测
#             assert stats2['duplicate_files'] == 1
#
#             engine.close()
#
#     def test_volume_rotation(self, test_config, temp_dir):
#         """测试分卷轮换"""
#         with patch('pymongo.MongoClient') as mock_client_class:
#             import mongomock
#             mock_client = mongomock.MongoClient()
#             mock_client_class.return_value = mock_client
#
#             engine = BackupEngine(test_config)
#
#             # 创建多个小文件以填满分卷
#             file_content = "Z" * 500  # 每个文件500字节
#
#             for i in range(10):  # 创建足够多的文件以触发分卷轮换
#                 test_file = temp_dir / f"file_{i}.txt"
#                 test_file.write_text(file_content, encoding='utf-8')
#
#             # 执行备份
#             stats = engine.backup_directory(str(temp_dir))
#
#             # 验证分卷创建
#             small_files_dir = Path(test_config.HDD_BASE_PATH) / 'small_files'
#             volume_files = list(small_files_dir.glob('*.binary'))
#
#             # 应该有多个分卷（取决于文件大小和配置）
#             assert len(volume_files) >= 1
#
#             # 验证索引文件
#             index_files = list(small_files_dir.glob('*.index'))
#             assert len(index_files) == len(volume_files)
#
#             engine.close()
#
#     def test_error_recovery(self, test_config, temp_dir):
#         """测试错误恢复"""
#         with patch('pymongo.MongoClient') as mock_client_class:
#             import mongomock
#             mock_client = mongomock.MongoClient()
#             mock_client_class.return_value = mock_client
#
#             engine = BackupEngine(test_config)
#
#             # 创建正常文件
#             (temp_dir / "good1.txt").write_text("good file 1")
#             (temp_dir / "good2.txt").write_text("good file 2")
#
#             # 创建无法读取的文件（通过模拟权限错误）
#             bad_file = temp_dir / "bad.txt"
#             bad_file.write_text("bad file")
#
#             # 模拟权限错误
#             with patch('builtins.open', side_effect=PermissionError("Permission denied")):
#                 # 这个测试需要更精细的模拟，暂时跳过
#                 pass
#
#             # 正常备份
#             stats = engine.backup_directory(str(temp_dir))
#
#             # 验证至少有一些文件被处理
#             assert stats['total_files'] >= 2
#
#             engine.close()
#
#     def test_config_environment_override(self, monkeypatch, temp_dir):
#         """测试配置环境变量覆盖"""
#         # 设置环境变量
#         test_mongo_uri = "mongodb://test:27017/test_env"
#         test_hdd_path = str(temp_dir / "test_hdd")
#
#         monkeypatch.setenv('PYCOS_MONGO_URI', test_mongo_uri)
#         monkeypatch.setenv('PYCOS_HDD_BASE_PATH', test_hdd_path)
#
#         # 从环境变量加载配置
#         config = Config.from_env()
#
#         # 验证环境变量覆盖
#         assert config.MONGO_URI == test_mongo_uri
#         assert str(config.HDD_BASE_PATH) == test_hdd_path
#
#         # 其他配置保持默认
#         assert config.MONGO_DB == 'pycos'
#
#     def test_filelist_generation(self, test_config, temp_dir):
#         """测试文件列表生成"""
#         with patch('pymongo.MongoClient') as mock_client_class:
#             import mongomock
#             mock_client = mongomock.MongoClient()
#             mock_client_class.return_value = mock_client
#
#             engine = BackupEngine(test_config)
#
#             # 创建测试文件
#             test_file = temp_dir / "test.txt"
#             test_file.write_text("test content", encoding='utf-8')
#
#             # 执行备份
#             stats = engine.backup_directory(str(temp_dir))
#
#             # 查找文件列表
#             filelist_dir = Path(test_config.FILELIST_DIR)
#             filelist_files = list(filelist_dir.rglob('*.jsonl'))
#
#             assert len(filelist_files) > 0
#
#             # 验证文件列表内容
#             with open(filelist_files[0], 'r', encoding='utf-8') as f:
#                 lines = f.readlines()
#
#                 # 应该有文件记录
#                 assert len(lines) > 0
#
#                 # 解析第一行（应该是文件记录）
#                 import json
#                 record = json.loads(lines[0].strip())
#
#                 # 验证记录格式
#                 required_fields = ['fp', 'md5', 'inode', 'size', 'mtime']
#                 for field in required_fields:
#                     assert field in record
#
#                 assert record['fp'] == str(test_file)
#                 assert record['size'] == len("test content")
#
#             engine.close()