"""
工具函数测试
"""

import json
import hashlib
from pathlib import Path
from datetime import datetime
from unittest.mock import patch, mock_open

from apputils.utils import (
    calculate_md5, get_file_metadata, should_skip_path, scan_files,
    write_filelist_entry, ensure_dir, format_bytes, get_current_date_str
)


class TestUtils:
    """工具函数测试"""
    
    def test_calculate_md5_small_file(self, sample_files):
        """测试小文件MD5计算"""
        file_path = sample_files['small']
        expected_md5 = '65a8e27d8879283831b664bd8b7f0ad4'
        
        result = calculate_md5(file_path)
        assert result == expected_md5
    
    def test_calculate_md5_empty_file(self, temp_dir):
        """测试空文件MD5计算"""
        empty_file = temp_dir / "empty.txt"
        empty_file.write_text("")
        
        result = calculate_md5(empty_file)
        assert result == 'd41d8cd98f00b204e9800998ecf8427e'
    
    def test_calculate_md5_large_file(self, sample_files):
        """测试大文件MD5计算"""
        file_path = sample_files['large']
        
        # 手动计算期望值
        with open(file_path, 'rb') as f:
            content = f.read()
            expected_md5 = hashlib.md5(content).hexdigest()
        
        result = calculate_md5(file_path)
        assert result == expected_md5
    
    def test_get_file_metadata(self, sample_files):
        """测试获取文件元数据"""
        file_path = sample_files['small']
        
        inode, size, mtime = get_file_metadata(file_path)
        
        # 验证返回值类型
        assert isinstance(inode, int)
        assert isinstance(size, int)
        assert isinstance(mtime, int)
        
        # 验证大小
        assert size == len("Hello, World!")
        
        # 验证inode是正数
        assert inode > 0
        
        # 验证mtime是合理的时间戳
        assert mtime > 0
        assert mtime < 9999999999999  # 合理的毫秒时间戳范围
    
    def test_should_skip_path_with_skip_patterns(self, temp_dir):
        """测试跳过路径判断"""
        skip_patterns = ['.DS_Store', 'node_modules', '.git', '._*']
        
        # 测试应该跳过的路径
        assert should_skip_path(Path("/test/._node.txt"), skip_patterns) is True
        assert should_skip_path(Path("/test/._"), skip_patterns) is True
        assert should_skip_path(Path("/test/.DS_Store"), skip_patterns) is True
        assert should_skip_path(Path("/test/node_modules/package.json"), skip_patterns) is True
        assert should_skip_path(Path("/test/.git/config"), skip_patterns) is True
        
        # 测试不应该跳过的路径
        assert should_skip_path(Path("/test/normal.txt"), skip_patterns) is False
        assert should_skip_path(Path("/test/src/main.py"), skip_patterns) is False
        assert should_skip_path(Path("/test/node.txt"), skip_patterns) is False  # 不是node_modules

    def test_scan_files_basic(self, temp_dir):
        """测试基本文件扫描"""
        # 创建测试文件结构
        (temp_dir / "file1.txt").write_text("content1")
        (temp_dir / "file2.py").write_text("content2")
        
        subdir = temp_dir / "subdir"
        subdir.mkdir()
        (subdir / "file3.txt").write_text("content3")
        
        skip_patterns = ['.DS_Store', 'node_modules']
        
        files = list(scan_files(temp_dir, skip_patterns))
        
        # 应该找到3个文件
        assert len(files) == 3
        
        # 验证文件路径
        file_paths = [str(f) for f in files]
        assert any("file1.txt" in path for path in file_paths)
        assert any("file2.py" in path for path in file_paths)
        assert any("file3.txt" in path for path in file_paths)
    
    def test_scan_files_with_skip_patterns(self, sample_files):
        """测试带跳过模式的文件扫描"""
        skip_patterns = ['.DS_Store', 'node_modules', '.git']
        
        files = list(scan_files(sample_files['small'].parent, skip_patterns))
        
        file_names = [f.name for f in files]
        
        # 应该包含正常文件
        assert 'small.txt' in file_names
        assert 'medium.txt' in file_names
        assert 'large.txt' in file_names
        assert 'sub.txt' in file_names
        
        # 不应该包含跳过的文件
        assert '.DS_Store' not in file_names
        assert 'package.json' not in file_names
    
    def test_scan_files_empty_directory(self, temp_dir):
        """测试空目录扫描"""
        files = list(scan_files(temp_dir, []))
        assert len(files) == 0
    
    def test_write_filelist_entry(self, temp_dir):
        """测试写入文件列表条目"""
        filelist_path = temp_dir / "test.jsonl"
        
        entry = {
            "fp": "/test/file.txt",
            "md5": "abc123",
            "inode": 12345,
            "size": 1024,
            "mtime": 1234567890
        }
        
        write_filelist_entry(filelist_path, entry)
        
        # 验证文件存在
        assert filelist_path.exists()
        
        # 验证内容
        with open(filelist_path, 'r', encoding='utf-8') as f:
            content = f.read().strip()
            loaded_entry = json.loads(content)
            
        assert loaded_entry == entry
    
    def test_write_filelist_entry_append(self, temp_dir):
        """测试追加文件列表条目"""
        filelist_path = temp_dir / "test.jsonl"
        
        entries = [
            {"fp": "/test/file1.txt", "md5": "abc123", "inode": 1, "size": 100, "mtime": 1000},
            {"fp": "/test/file2.txt", "md5": "def456", "inode": 2, "size": 200, "mtime": 2000}
        ]
        
        for entry in entries:
            write_filelist_entry(filelist_path, entry)
        
        # 验证内容
        with open(filelist_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()
            
        assert len(lines) == 2
        
        for i, line in enumerate(lines):
            loaded_entry = json.loads(line.strip())
            assert loaded_entry == entries[i]
    
    def test_ensure_dir_new_directory(self, temp_dir):
        """测试创建新目录"""
        new_dir = temp_dir / "new" / "nested" / "dir"
        
        assert not new_dir.exists()
        
        ensure_dir(new_dir)
        
        assert new_dir.exists()
        assert new_dir.is_dir()
    
    def test_ensure_dir_existing_directory(self, temp_dir):
        """测试确保已存在的目录"""
        existing_dir = temp_dir / "existing"
        existing_dir.mkdir()
        
        # 应该不会抛出异常
        ensure_dir(existing_dir)
        
        assert existing_dir.exists()
    
    def test_format_bytes(self):
        """测试字节格式化"""
        # 测试不同单位
        assert format_bytes(512) == "512.00 B"
        assert format_bytes(1024) == "1.00 KB"
        assert format_bytes(1536) == "1.50 KB"
        assert format_bytes(1024 * 1024) == "1.00 MB"
        assert format_bytes(1024 * 1024 * 1024) == "1.00 GB"
        assert format_bytes(1024 * 1024 * 1024 * 1024) == "1.00 TB"
        
        # 测试小数
        assert format_bytes(1234) == "1.21 KB"
        assert format_bytes(1234567) == "1.18 MB"
    
    def test_get_current_date_str(self):
        """测试获取当前日期字符串"""
        date_str = get_current_date_str()
        
        # 验证格式：YYYY-MM-DD_HH-MM-SS
        assert len(date_str) == 19  # 固定长度
        assert date_str[4] == '-'
        assert date_str[7] == '-'
        assert date_str[10] == '_'
        assert date_str[13] == '-'
        assert date_str[16] == '-'
        
        # 验证可以解析
        parsed = datetime.strptime(date_str, '%Y-%m-%d_%H-%M-%S')
        assert isinstance(parsed, datetime)
    
    def test_get_current_date_str_consistency(self):
        """测试日期字符串一致性"""
        # 连续调用应该返回相同格式
        str1 = get_current_date_str()
        str2 = get_current_date_str()
        
        assert len(str1) == len(str2)
        assert str1.count('-') == str2.count('-')
        assert str1.count('_') == str2.count('_')
    
    @patch('builtins.open', mock_open(read_data=b"test content"))
    def test_calculate_md5_with_mock(self):
        """测试使用mock的MD5计算"""

        with patch('pathlib.Path.open', mock_open(read_data=b"test content")):
            file_path = Path("test.txt")
            result = calculate_md5(file_path)
            
            # 验证MD5值
            expected = hashlib.md5(b"test content").hexdigest()
            assert result == expected