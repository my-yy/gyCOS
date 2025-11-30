"""
备份引擎测试
"""

import pytest
from pathlib import Path
from unittest.mock import Mock, patch

from apputils.backup_engine import BackupEngine


class TestBackupEngine:
    """备份引擎测试"""
    
    def test_init(self, test_config):
        """测试初始化"""
        with patch('apputils.backup_engine.DatabaseManager') as mock_db_class, \
             patch('apputils.backup_engine.StorageManager') as mock_storage_class:
            
            mock_db = Mock()
            mock_storage = Mock()
            mock_db_class.return_value = mock_db
            mock_storage_class.return_value = mock_storage
            
            engine = BackupEngine(test_config)
            
            assert engine.config == test_config
            assert engine.db == mock_db
            assert engine.storage == mock_storage
            
            mock_db_class.assert_called_once_with(test_config)
            mock_storage_class.assert_called_once_with(test_config)
    
    def test_get_or_calculate_md5_small_file(self, test_config, sample_files):
        """测试小文件MD5计算（直接计算）"""
        with patch('apputils.backup_engine.DatabaseManager') as mock_db_class, \
             patch('apputils.backup_engine.StorageManager') as mock_storage_class:
            
            mock_db = Mock()
            mock_db.get_fast_md5.return_value = None
            mock_db_class.return_value = mock_db
            mock_storage_class.return_value = Mock()
            
            engine = BackupEngine(test_config)
            
            file_path = sample_files['small']  # 小于阈值
            result = engine._get_or_calculate_md5(file_path)
            
            # 验证直接计算MD5，不查询缓存
            mock_db.get_fast_md5.assert_not_called()
            mock_db.cache_fast_md5.assert_not_called()
            
            # 验证返回正确的MD5
            assert result == '65a8e27d8879283831b664bd8b7f0ad4'
    
    def test_get_or_calculate_md5_large_file_cached(self, test_config, sample_files):
        """测试大文件MD5计算（使用缓存）"""
        with patch('apputils.backup_engine.DatabaseManager') as mock_db_class, \
             patch('apputils.backup_engine.StorageManager') as mock_storage_class:
            
            mock_db = Mock()
            mock_db.get_fast_md5.return_value = 'cached_md5_value'
            mock_db_class.return_value = mock_db
            mock_storage_class.return_value = Mock()
            
            engine = BackupEngine(test_config)
            
            file_path = sample_files['large']  # 大于阈值
            result = engine._get_or_calculate_md5(file_path)
            
            # 验证查询缓存
            mock_db.get_fast_md5.assert_called_once()
            mock_db.cache_fast_md5.assert_not_called()
            
            # 验证返回缓存的MD5
            assert result == 'cached_md5_value'
    
    def test_get_or_calculate_md5_large_file_uncached(self, test_config, sample_files):
        """测试大文件MD5计算（无缓存，计算并缓存）"""
        with patch('apputils.backup_engine.DatabaseManager') as mock_db_class, \
             patch('apputils.backup_engine.StorageManager') as mock_storage_class:
            
            mock_db = Mock()
            mock_db.get_fast_md5.return_value = None
            mock_db_class.return_value = mock_db
            mock_storage_class.return_value = Mock()
            
            engine = BackupEngine(test_config)
            
            file_path = sample_files['large']  # 大于阈值
            result = engine._get_or_calculate_md5(file_path)
            
            # 验证查询缓存和缓存MD5
            mock_db.get_fast_md5.assert_called_once()
            mock_db.cache_fast_md5.assert_called_once()
            
            # 验证返回计算的MD5
            assert result is not None
            assert len(result) == 32  # MD5长度
    
    def test_create_filelist_path(self, test_config, temp_dir):
        """测试创建文件列表路径"""
        with patch('apputils.backup_engine.DatabaseManager') as mock_db_class, \
             patch('apputils.backup_engine.StorageManager') as mock_storage_class:
            
            mock_db_class.return_value = Mock()
            mock_storage_class.return_value = Mock()
            
            engine = BackupEngine(test_config)
            
            # 测试普通路径
            source_path = Path("/Users/test/Documents")
            filelist_path = engine._create_filelist_path(source_path)
            
            expected_dir = test_config.FILELIST_DIR / "_Users_test_Documents"
            assert filelist_path.parent == expected_dir
            assert filelist_path.name.endswith('.jsonl')
            
            # 测试带冒号的路径
            source_path = Path("/Volumes/Macintosh HD/test")
            filelist_path = engine._create_filelist_path(source_path)
            
            expected_dir = test_config.FILELIST_DIR / "_Volumes_Macintosh HD_test"
            assert filelist_path.parent == expected_dir
    
    def test_backup_directory_nonexistent_path(self, test_config):
        """测试备份不存在的路径"""
        with patch('apputils.backup_engine.DatabaseManager') as mock_db_class, \
             patch('apputils.backup_engine.StorageManager') as mock_storage_class:
            
            mock_db_class.return_value = Mock()
            mock_storage_class.return_value = Mock()
            
            engine = BackupEngine(test_config)
            
            with pytest.raises(ValueError, match="源路径不存在或不是目录"):
                engine.backup_directory("/nonexistent/path")
    
    def test_backup_directory_file_path(self, test_config, temp_dir):
        """测试备份文件路径（非目录）"""
        with patch('apputils.backup_engine.DatabaseManager') as mock_db_class, \
             patch('apputils.backup_engine.StorageManager') as mock_storage_class:
            
            mock_db_class.return_value = Mock()
            mock_storage_class.return_value = Mock()
            
            engine = BackupEngine(test_config)
            
            # 创建一个文件
            test_file = temp_dir / "test.txt"
            test_file.write_text("test")
            
            with pytest.raises(ValueError, match="源路径不存在或不是目录"):
                engine.backup_directory(str(test_file))
    
    @patch('apputils.backup_engine.scan_files')
    @patch('apputils.backup_engine.tqdm')
    def test_backup_directory_success(self, mock_tqdm, mock_scan_files, test_config, sample_files):
        """测试成功备份目录"""
        # 模拟文件扫描
        mock_scan_files.return_value = [sample_files['small'], sample_files['sub']]
        
        # 模拟进度条
        mock_pbar = Mock()
        mock_tqdm.return_value.__enter__.return_value = mock_pbar
        
        with patch('apputils.backup_engine.DatabaseManager') as mock_db_class, \
             patch('apputils.backup_engine.StorageManager') as mock_storage_class:
            
            # 设置数据库模拟
            mock_db = Mock()
            mock_db.file_exists.return_value = False
            mock_db_class.return_value = mock_db
            
            # 设置存储模拟
            mock_storage = Mock()
            mock_storage.store_file.return_value = ('test_key', 100)
            mock_storage_class.return_value = mock_storage
            
            engine = BackupEngine(test_config)
            
            # 模拟源目录
            source_dir = sample_files['small'].parent
            
            with patch('apputils.backup_engine.get_current_date_str', return_value='2023-01-01_00-00-00'):
                stats = engine.backup_directory(str(source_dir))
            
            # 验证统计信息
            assert stats['total_files'] == 2
            assert stats['new_files'] == 2
            assert stats['duplicate_files'] == 0
            assert stats['skipped_files'] == 0
            assert len(stats['errors']) == 0
            
            # 验证数据库操作
            assert mock_db.file_exists.call_count == 2
            assert mock_db.add_file_record.call_count == 2
            
            # 验证存储操作
            assert mock_storage.store_file.call_count == 2
            
            # 验证进度条
            assert mock_pbar.update.call_count == 2
            
            # 验证存储关闭
            mock_storage.close.assert_called_once()
    
    @patch('apputils.backup_engine.scan_files')
    @patch('apputils.backup_engine.tqdm')
    def test_backup_directory_with_duplicates(self, mock_tqdm, mock_scan_files, test_config, sample_files):
        """测试备份包含重复文件的目录"""
        mock_scan_files.return_value = [sample_files['small'], sample_files['sub']]
        mock_pbar = Mock()
        mock_tqdm.return_value.__enter__.return_value = mock_pbar
        
        with patch('apputils.backup_engine.DatabaseManager') as mock_db_class, \
             patch('apputils.backup_engine.StorageManager') as mock_storage_class:
            
            mock_db = Mock()
            # 第一个文件已存在，第二个文件不存在
            mock_db.file_exists.side_effect = [True, False]
            mock_db_class.return_value = mock_db
            
            mock_storage = Mock()
            mock_storage.store_file.return_value = ('test_key', 100)
            mock_storage_class.return_value = mock_storage
            
            engine = BackupEngine(test_config)
            source_dir = sample_files['small'].parent
            
            with patch('apputils.backup_engine.get_current_date_str', return_value='2023-01-01_00-00-00'):
                stats = engine.backup_directory(str(source_dir))
            
            # 验证统计信息
            assert stats['total_files'] == 2
            assert stats['new_files'] == 1
            assert stats['duplicate_files'] == 1
            assert stats['skipped_files'] == 1
            assert len(stats['errors']) == 0
            
            # 验证只对新文件进行存储
            assert mock_storage.store_file.call_count == 1
            assert mock_db.add_file_record.call_count == 1
    
    @patch('apputils.backup_engine.scan_files')
    @patch('apputils.backup_engine.tqdm')
    def test_backup_directory_with_errors(self, mock_tqdm, mock_scan_files, test_config, sample_files):
        """测试备份时出现错误"""
        mock_scan_files.return_value = [sample_files['small'], sample_files['sub']]
        mock_pbar = Mock()
        mock_tqdm.return_value.__enter__.return_value = mock_pbar
        
        with patch('apputils.backup_engine.DatabaseManager') as mock_db_class, \
             patch('apputils.backup_engine.StorageManager') as mock_storage_class:
            
            mock_db = Mock()
            mock_db.file_exists.return_value = False
            # 添加文件记录时抛出异常
            mock_db.add_file_record.side_effect = [Exception("Database error"), None]
            mock_db_class.return_value = mock_db
            
            mock_storage = Mock()
            mock_storage.store_file.return_value = ('test_key', 100)
            mock_storage_class.return_value = mock_storage
            
            engine = BackupEngine(test_config)
            source_dir = sample_files['small'].parent
            
            with patch('apputils.backup_engine.get_current_date_str', return_value='2023-01-01_00-00-00'):
                stats = engine.backup_directory(str(source_dir))
            
            # 验证统计信息
            assert stats['total_files'] == 2
            assert stats['new_files'] == 1  # 只有一个成功
            assert len(stats['errors']) == 1
            assert "Database error" in stats['errors'][0]
            
            # 验证进度条仍然更新
            assert mock_pbar.update.call_count == 2
    
    @patch('apputils.backup_engine.scan_files')
    @patch('apputils.backup_engine.tqdm')
    @patch('builtins.print')
    def test_backup_directory_output_format(self, mock_print, mock_tqdm, mock_scan_files, test_config, sample_files):
        """测试备份输出格式"""
        mock_scan_files.return_value = [sample_files['small']]
        mock_pbar = Mock()
        mock_tqdm.return_value.__enter__.return_value = mock_pbar
        
        with patch('apputils.backup_engine.DatabaseManager') as mock_db_class, \
             patch('apputils.backup_engine.StorageManager') as mock_storage_class:
            
            mock_db = Mock()
            mock_db.file_exists.return_value = False
            mock_db_class.return_value = mock_db
            
            mock_storage = Mock()
            mock_storage.store_file.return_value = ('test_key', 100)
            mock_storage_class.return_value = mock_storage
            
            engine = BackupEngine(test_config)
            source_dir = sample_files['small'].parent
            
            with patch('apputils.backup_engine.get_current_date_str', return_value='2023-01-01_00-00-00'):
                stats = engine.backup_directory(str(source_dir))
            
            # 验证输出信息
            print_calls = [str(call) for call in mock_print.call_args_list]
            
            # 检查关键输出信息
            output_text = ' '.join(print_calls)
            assert '开始备份目录' in output_text
            assert '备份完成' in output_text
            assert '总文件数: 1' in output_text
            assert '新增文件: 1' in output_text
            assert '文件列表已保存到' in output_text
    
    def test_close(self, test_config):
        """测试关闭引擎"""
        with patch('apputils.backup_engine.DatabaseManager') as mock_db_class, \
             patch('apputils.backup_engine.StorageManager') as mock_storage_class:
            
            mock_db = Mock()
            mock_storage = Mock()
            mock_db_class.return_value = mock_db
            mock_storage_class.return_value = mock_storage
            
            engine = BackupEngine(test_config)
            engine.close()
            
            # 验证资源被关闭
            mock_storage.close.assert_called_once()
            mock_db.close.assert_called_once()
    
    def test_filelist_entry_creation(self, test_config, temp_dir):
        """测试文件列表条目创建"""
        with patch('apputils.backup_engine.DatabaseManager') as mock_db_class, \
             patch('apputils.backup_engine.StorageManager') as mock_storage_class, \
             patch('apputils.backup_engine.write_filelist_entry') as mock_write:
            
            mock_db = Mock()
            mock_db.file_exists.return_value = False
            mock_db_class.return_value = mock_db
            
            mock_storage = Mock()
            mock_storage.store_file.return_value = ('test_key', 100)
            mock_storage_class.return_value = mock_storage
            
            engine = BackupEngine(test_config)
            
            # 创建测试文件
            test_file = temp_dir / "test.txt"
            test_file.write_text("test content")
            
            with patch('apputils.backup_engine.scan_files', return_value=[test_file]), \
                 patch('apputils.backup_engine.tqdm') as mock_tqdm, \
                 patch('apputils.backup_engine.get_current_date_str', return_value='2023-01-01_00-00-00'):
                
                mock_pbar = Mock()
                mock_tqdm.return_value.__enter__.return_value = mock_pbar
                
                engine.backup_directory(str(temp_dir))
            
            # 验证文件列表条目被写入
            mock_write.assert_called()
            
            # 检查写入的条目格式
            call_args = mock_write.call_args[0]
            filelist_path = call_args[0]
            entry = call_args[1]
            
            assert 'fp' in entry
            assert 'md5' in entry
            assert 'inode' in entry
            assert 'size' in entry
            assert 'mtime' in entry
            
            assert entry['fp'] == str(test_file)
            assert entry['size'] == len("test content")