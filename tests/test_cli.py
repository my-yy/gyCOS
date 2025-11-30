# """
# CLI接口测试
# """
#
# import pytest
# from pathlib import Path
# from unittest.mock import Mock, patch, MagicMock
# from click.testing import CliRunner
#
# from cli import cli
#
#
# class TestCLI:
#     """CLI接口测试"""
#
#     def setup_method(self):
#         """设置测试环境"""
#         self.runner = CliRunner()
#
#     def test_cli_version(self):
#         """测试版本信息"""
#         result = self.runner.invoke(cli, ['--version'])
#         assert result.exit_code == 0
#         assert '1.0.0' in result.output
#
#     def test_cli_help(self):
#         """测试帮助信息"""
#         result = self.runner.invoke(cli, ['--help'])
#         assert result.exit_code == 0
#         assert 'PyCos' in result.output
#         assert 'backup' in result.output
#         assert 'status' in result.output
#         assert 'volume-info' in result.output
#
#     @patch('cli.Config')
#     @patch('cli.BackupEngine')
#     def test_backup_command_basic(self, mock_engine_class, mock_config_class, temp_dir):
#         """测试基本备份命令"""
#         # 设置模拟
#         mock_config = Mock()
#         mock_config.HDD_BASE_PATH = str(temp_dir / "hdd")  # 设置有效的HDD路径
#         mock_config.MONGO_URI = "mongodb://test"
#         mock_config.SKIP_PATTERNS = []
#         mock_config_class.from_env.return_value = mock_config
#
#         mock_engine = Mock()
#         mock_engine.backup_directory.return_value = {
#             'total_files': 10,
#             'new_files': 8,
#             'duplicate_files': 2,
#             'errors': []
#         }
#         mock_engine_class.return_value = mock_engine
#
#         # 创建测试源目录和HDD目录
#         source_dir = temp_dir / "source"
#         source_dir.mkdir()
#         hdd_dir = temp_dir / "hdd"
#         hdd_dir.mkdir()
#
#         # 运行命令
#         result = self.runner.invoke(cli, ['backup', str(source_dir)])
#
#         assert result.exit_code == 0
#         mock_config_class.from_env.assert_called_once()
#         mock_engine_class.assert_called_once_with(mock_config)
#         mock_engine.backup_directory.assert_called_once_with(str(source_dir))
#         mock_engine.close.assert_called_once()
#
#     @patch('cli.Config')
#     @patch('cli.BackupEngine')
#     def test_backup_command_with_hdd_path(self, mock_engine_class, mock_config_class, temp_dir):
#         """测试带HDD路径的备份命令"""
#         mock_config = Mock()
#         mock_config.HDD_BASE_PATH = "/default/path"  # 设置默认值
#         mock_config.MONGO_URI = "mongodb://test"
#         mock_config.SKIP_PATTERNS = []
#         mock_config_class.from_env.return_value = mock_config
#
#         mock_engine = Mock()
#         mock_engine.backup_directory.return_value = {'total_files': 0, 'new_files': 0, 'duplicate_files': 0, 'errors': []}
#         mock_engine_class.return_value = mock_engine
#
#         source_dir = temp_dir / "source"
#         source_dir.mkdir()
#         hdd_path = temp_dir / "hdd"
#         hdd_path.mkdir()  # 创建HDD目录
#
#         result = self.runner.invoke(cli, ['backup', str(source_dir), '--hdd-path', str(hdd_path)])
#
#         assert result.exit_code == 0
#         # HDD_BASE_PATH 应该被命令行参数覆盖
#         assert mock_config.HDD_BASE_PATH == hdd_path
#
#     @patch('cli.Config')
#     @patch('cli.BackupEngine')
#     def test_backup_command_with_mongo_uri(self, mock_engine_class, mock_config_class, temp_dir):
#         """测试带MongoDB URI的备份命令"""
#         mock_config = Mock()
#         mock_config.HDD_BASE_PATH = str(temp_dir / "hdd")  # 设置有效的HDD路径
#         mock_config.MONGO_URI = "mongodb://default"  # 设置默认值
#         mock_config.SKIP_PATTERNS = []
#         mock_config_class.from_env.return_value = mock_config
#
#         mock_engine = Mock()
#         mock_engine.backup_directory.return_value = {'total_files': 0, 'new_files': 0, 'duplicate_files': 0, 'errors': []}
#         mock_engine_class.return_value = mock_engine
#
#         source_dir = temp_dir / "source"
#         source_dir.mkdir()
#         hdd_dir = temp_dir / "hdd"
#         hdd_dir.mkdir()  # 创建HDD目录
#         mongo_uri = "mongodb://test:uri"
#
#         result = self.runner.invoke(cli, ['backup', str(source_dir), '--mongo-uri', mongo_uri])
#
#         assert result.exit_code == 0
#         assert mock_config.MONGO_URI == mongo_uri
#
#     @patch('cli.Config')
#     @patch('utils.scan_files')  # 修复：scan_files在utils模块中
#     @patch('utils.format_bytes')  # 修复：干运行模式使用utils.format_bytes
#     def test_backup_dry_run(self, mock_format_bytes, mock_scan_files, mock_config_class, temp_dir):
#         """测试干运行模式"""
#         mock_config = Mock()
#         mock_config.HDD_BASE_PATH = str(temp_dir / "hdd")  # 设置有效的HDD路径
#         mock_config.MONGO_URI = "mongodb://test"
#         mock_config.SKIP_PATTERNS = []
#         mock_config_class.from_env.return_value = mock_config
#
#         # 模拟文件扫描
#         mock_files = [temp_dir / "file1.txt", temp_dir / "file2.txt"]
#         # 为每个文件设置stat()方法
#         for file_path in mock_files:
#             file_path.write_text("test content")  # 创建文件以便stat()工作
#         mock_scan_files.return_value = mock_files  # 直接返回文件列表
#         mock_format_bytes.return_value = "1.5 KB"
#
#         source_dir = temp_dir / "source"
#         source_dir.mkdir()
#
#         result = self.runner.invoke(cli, ['backup', str(source_dir), '--dry-run'])
#
#         assert result.exit_code == 0
#         assert '干运行模式' in result.output
#         assert '发现 2 个文件' in result.output
#         mock_scan_files.assert_called_once()
#
#     @patch('cli.Config')
#     def test_backup_hdd_path_not_exists(self, mock_config_class, temp_dir):
#         """测试HDD路径不存在"""
#         mock_config = Mock()
#         mock_config.HDD_BASE_PATH = "/default/path"  # 设置默认值
#         mock_config.MONGO_URI = "mongodb://test"
#         mock_config.SKIP_PATTERNS = []
#         mock_config_class.from_env.return_value = mock_config
#
#         source_dir = temp_dir / "source"
#         source_dir.mkdir()
#         non_existent_hdd = temp_dir / "nonexistent"
#         # 确保目录不存在
#
#         result = self.runner.invoke(cli, ['backup', str(source_dir), '--hdd-path', str(non_existent_hdd)])
#
#         assert result.exit_code == 1
#         assert '错误: HDD路径不存在' in result.output
#
#     @patch('cli.Config')
#     @patch('cli.BackupEngine')
#     def test_backup_with_errors(self, mock_engine_class, mock_config_class, temp_dir):
#         """测试备份时出现错误"""
#         mock_config = Mock()
#         mock_config.HDD_BASE_PATH = str(temp_dir / "hdd")  # 设置有效的HDD路径
#         mock_config.MONGO_URI = "mongodb://test"
#         mock_config.SKIP_PATTERNS = []
#         mock_config_class.from_env.return_value = mock_config
#
#         mock_engine = Mock()
#         mock_engine.backup_directory.return_value = {
#             'total_files': 10,
#             'new_files': 8,
#             'duplicate_files': 2,
#             'errors': ['Error 1', 'Error 2']
#         }
#         mock_engine_class.return_value = mock_engine
#
#         source_dir = temp_dir / "source"
#         source_dir.mkdir()
#         hdd_dir = temp_dir / "hdd"
#         hdd_dir.mkdir()  # 创建HDD目录
#
#         result = self.runner.invoke(cli, ['backup', str(source_dir)])
#
#         assert result.exit_code == 1  # 有错误时应该退出码为1
#
#     @patch('cli.Config')
#     @patch('cli.BackupEngine')
#     def test_backup_exception(self, mock_engine_class, mock_config_class, temp_dir):
#         """测试备份时抛出异常"""
#         mock_config = Mock()
#         mock_config.HDD_BASE_PATH = str(temp_dir / "hdd")  # 设置有效的HDD路径
#         mock_config.MONGO_URI = "mongodb://test"
#         mock_config.SKIP_PATTERNS = []
#         mock_config_class.from_env.return_value = mock_config
#
#         mock_engine = Mock()
#         mock_engine.backup_directory.side_effect = Exception("Test exception")
#         mock_engine_class.return_value = mock_engine
#
#         source_dir = temp_dir / "source"
#         source_dir.mkdir()
#         hdd_dir = temp_dir / "hdd"
#         hdd_dir.mkdir()  # 创建HDD目录
#
#         result = self.runner.invoke(cli, ['backup', str(source_dir)])
#
#         assert result.exit_code == 1
#         assert '备份失败' in result.output
#
#     @patch('cli.Config')
#     @patch('database.DatabaseManager')
#     @patch('storage.StorageManager')
#     def test_status_command(self, mock_storage_class, mock_db_class, mock_config_class):
#         """测试状态命令"""
#         mock_config = Mock()
#         mock_config.HDD_BASE_PATH = "/test/hdd"  # 设置有效的HDD路径
#         mock_config_class.from_env.return_value = mock_config
#
#         # 模拟数据库
#         mock_db = Mock()
#         mock_db.hdd_files.count_documents.return_value = 100
#         mock_db.hdd_files.find.return_value = [{'size': 1024}, {'size': 2048}]
#         mock_db.fast_md5.count_documents.return_value = 50
#         mock_db_class.return_value = mock_db
#
#         # 模拟存储
#         mock_storage = Mock()
#         mock_storage_class.return_value = mock_storage
#
#         result = self.runner.invoke(cli, ['status'])
#
#         assert result.exit_code == 0
#         assert '系统状态' in result.output
#         assert '数据库文件数: 100' in result.output
#         assert '缓存的MD5数: 50' in result.output
#
#     @patch('cli.Config')
#     @patch('storage.StorageManager')
#     def test_volume_info_command_existing(self, mock_storage_class, mock_config_class):
#         """测试分卷信息命令 - 存在的分卷"""
#         mock_config = Mock()
#         mock_config.HDD_BASE_PATH = "/test/hdd"  # 设置有效的HDD路径
#         mock_config_class.from_env.return_value = mock_config
#
#         mock_storage = Mock()
#         mock_storage.get_volume_info.return_value = {
#             'volume': 1,
#             'file_count': 10,
#             'entries': [
#                 {'md5': 'abc123...', 'start': 0, 'length': 100},
#                 {'md5': 'def456...', 'start': 100, 'length': 200}
#             ]
#         }
#         mock_storage_class.return_value = mock_storage
#
#         result = self.runner.invoke(cli, ['volume-info', '1'])
#
#         assert result.exit_code == 0
#         assert '分卷 1 信息' in result.output
#         assert '文件数量: 10' in result.output
#
#     @patch('cli.Config')
#     @patch('storage.StorageManager')
#     def test_volume_info_command_nonexistent(self, mock_storage_class, mock_config_class):
#         """测试分卷信息命令 - 不存在的分卷"""
#         mock_config = Mock()
#         mock_config.HDD_BASE_PATH = "/test/hdd"  # 设置有效的HDD路径
#         mock_config_class.from_env.return_value = mock_config
#
#         mock_storage = Mock()
#         mock_storage.get_volume_info.return_value = None
#         mock_storage_class.return_value = mock_storage
#
#         result = self.runner.invoke(cli, ['volume-info', '999'])
#
#         assert result.exit_code == 1
#         assert '分卷 999 不存在' in result.output
#
#     @patch('cli.Config')
#     @patch('database.DatabaseManager')
#     @patch('storage.StorageManager')
#     def test_status_command_with_hdd_path(self, mock_storage_class, mock_db_class, mock_config_class):
#         """测试带HDD路径的状态命令"""
#         mock_config = Mock()
#         mock_config.HDD_BASE_PATH = "/default/hdd"  # 设置默认值
#         mock_config_class.from_env.return_value = mock_config
#
#         mock_db = Mock()
#         mock_db.hdd_files.count_documents.return_value = 0
#         mock_db.hdd_files.find.return_value = []
#         mock_db.fast_md5.count_documents.return_value = 0
#         mock_db_class.return_value = mock_db
#
#         mock_storage = Mock()
#         mock_storage_class.return_value = mock_storage
#
#         hdd_path = "/custom/hdd/path"
#         result = self.runner.invoke(cli, ['status', '--hdd-path', hdd_path])
#
#         assert result.exit_code == 0
#         assert mock_config.HDD_BASE_PATH == Path(hdd_path)
#
#     @patch('cli.Config')
#     @patch('storage.StorageManager')
#     def test_volume_info_command_with_hdd_path(self, mock_storage_class, mock_config_class):
#         """测试带HDD路径的分卷信息命令"""
#         mock_config = Mock()
#         mock_config.HDD_BASE_PATH = "/default/hdd"  # 设置默认值
#         mock_config_class.from_env.return_value = mock_config
#
#         mock_storage = Mock()
#         mock_storage.get_volume_info.return_value = {
#             'volume': 1,
#             'file_count': 5,
#             'entries': []
#         }
#         mock_storage_class.return_value = mock_storage
#
#         hdd_path = "/custom/hdd/path"
#         result = self.runner.invoke(cli, ['volume-info', '1', '--hdd-path', hdd_path])
#
#         assert result.exit_code == 0
#         assert mock_config.HDD_BASE_PATH == Path(hdd_path)
#
#     def test_backup_command_invalid_source_path(self):
#         """测试无效源路径"""
#         result = self.runner.invoke(cli, ['backup', '/nonexistent/path'])
#
#         assert result.exit_code == 2  # Click参数验证错误
#         assert 'does not exist' in result.output.lower()
#
#     def test_backup_command_source_is_file(self, temp_dir):
#         """测试源路径是文件而非目录"""
#         test_file = temp_dir / "test.txt"
#         test_file.write_text("test")
#
#         result = self.runner.invoke(cli, ['backup', str(test_file)])
#
#         assert result.exit_code == 2
#
#     @patch('cli.Config')
#     @patch('database.DatabaseManager')
#     @patch('storage.StorageManager')
#     def test_status_command_exception(self, mock_storage_class, mock_db_class, mock_config_class):
#         """测试状态命令异常"""
#         mock_config = Mock()
#         mock_config.HDD_BASE_PATH = "/test/hdd"  # 设置有效的HDD路径
#         mock_config_class.from_env.return_value = mock_config
#
#         mock_db_class.side_effect = Exception("Database connection failed")
#
#         result = self.runner.invoke(cli, ['status'])
#
#         assert result.exit_code == 1
#         assert '获取状态失败' in result.output
#
#     def test_format_bytes_function(self):
#         """测试字节格式化函数"""
#         from cli import format_bytes
#
#         assert format_bytes(512) == "512.00 B"
#         assert format_bytes(1024) == "1.00 KB"
#         assert format_bytes(1024 * 1024) == "1.00 MB"
#         assert format_bytes(1024 * 1024 * 1024) == "1.00 GB"