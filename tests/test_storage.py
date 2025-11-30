"""
存储管理测试
"""

import json
from pathlib import Path
from unittest.mock import patch

import pytest

from apputils.storage import StorageManager


class TestStorageManager:
    """存储管理器测试"""

    def test_init_creates_directories(self, test_config):
        """测试初始化时创建目录"""
        storage = StorageManager(test_config)

        # 验证基础目录被创建
        md5_repo_path = Path(test_config.HDD_BASE_PATH) / 'md5_repo'
        assert md5_repo_path.exists()
        assert (md5_repo_path / 'small_files').exists()
        assert (md5_repo_path / 'big_files').exists()

        storage.close()

    def test_init_new_volume(self, test_config):
        """测试初始化新分卷"""
        storage = StorageManager(test_config)
        storage._init_new_volume()

        # 应该自动初始化第一个分卷
        assert storage.volume_number == 1
        assert storage.current_volume is not None
        assert storage.current_index is not None
        assert storage.current_volume_size == 0

        # 验证文件存在
        volume_path = Path(test_config.HDD_BASE_PATH) / 'md5_repo' / 'small_files' / '1.binary'
        index_path = Path(test_config.HDD_BASE_PATH) / 'md5_repo' / 'small_files' / '1.index'

        assert volume_path.exists()
        assert index_path.exists()

        storage.close()

    def test_store_small_file(self, test_config, sample_files):
        """测试存储小文件"""
        storage = StorageManager(test_config)

        file_path = sample_files['small']
        md5 = 'test_md5_123'

        cos_key, stored_size = storage.store_small_file(file_path, md5)
        storage.close()  # 先closed掉，不然可能文件并没有被写入，统计大小是不对的

        # 验证返回值
        assert cos_key == 'small_files/1.binary'
        assert stored_size == file_path.stat().st_size

        # 验证分卷文件存在且有内容
        volume_path = Path(test_config.HDD_BASE_PATH) / 'md5_repo' / 'small_files' / '1.binary'
        assert volume_path.exists()
        assert volume_path.stat().st_size > 0

        # 验证索引文件
        index_path = Path(test_config.HDD_BASE_PATH) / 'md5_repo' / 'small_files' / '1.index'
        with open(index_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()

        # 应该有头部和一个文件记录
        assert len(lines) >= 2

        # 检查文件记录
        file_record = json.loads(lines[-1].strip())
        assert file_record['md5'] == md5
        assert file_record['start'] == 0
        assert file_record['length'] == len(file_path.read_text(encoding='utf-8'))

    def test_store_big_file(self, test_config, sample_files):
        """测试存储大文件"""
        storage = StorageManager(test_config)

        file_path = sample_files['large']  # 3KB文件，在测试配置中算大文件
        md5 = 'test_md5_456'

        cos_key, stored_size = storage.store_big_file(file_path, md5)

        # 验证返回值
        expected_prefix = f"big_files/{md5[:2]}/{md5}"
        assert cos_key == expected_prefix
        assert stored_size == file_path.stat().st_size

        # 验证文件被复制到正确位置
        target_path = Path(test_config.HDD_BASE_PATH) / 'md5_repo' / 'big_files' / md5[:2] / md5
        assert target_path.exists()
        assert target_path.stat().st_size == file_path.stat().st_size

        # 验证内容一致
        original_content = file_path.read_bytes()
        stored_content = target_path.read_bytes()
        assert original_content == stored_content

        storage.close()

    def test_store_file_small_file_routing(self, test_config, sample_files):
        """测试小文件路由到正确存储方法"""
        storage = StorageManager(test_config)

        file_path = sample_files['small']  # 小文件
        md5 = 'test_md5_small'

        with patch.object(storage, 'store_small_file') as mock_small:
            mock_small.return_value = ('small_files/1.binary', 100)

            cos_key, size = storage.store_file(file_path, md5)

            mock_small.assert_called_once_with(file_path, md5)
            assert cos_key == 'small_files/1.binary'
            assert size == 100

        storage.close()

    def test_store_file_big_file_routing(self, test_config, sample_files):
        """测试大文件路由到正确存储方法"""
        storage = StorageManager(test_config)

        file_path = sample_files['large']  # 大文件
        md5 = 'test_md5_large'

        with patch.object(storage, 'store_big_file') as mock_big:
            mock_big.return_value = ('big_files/te/test_md5_large', 3000)

            cos_key, size = storage.store_file(file_path, md5)

            mock_big.assert_called_once_with(file_path, md5)
            assert cos_key == 'big_files/te/test_md5_large'
            assert size == 3000

        storage.close()

    def test_multiple_small_files_same_volume(self, test_config, sample_files):
        """测试多个小文件存储到同一分卷"""
        storage = StorageManager(test_config)

        # 存储多个小文件
        files = [sample_files['small'], sample_files['sub']]
        md5s = ['md5_1', 'md5_2']

        results = []
        for file_path, md5 in zip(files, md5s):
            cos_key, size = storage.store_small_file(file_path, md5)
            results.append((cos_key, size))

        # 应该都在同一个分卷中
        assert all(result[0] == 'small_files/1.binary' for result in results)

        # 索引文件应该有多个记录
        index_path = Path(test_config.HDD_BASE_PATH) / 'md5_repo' / 'small_files' / '1.index'
        with open(index_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()

        # 头部 + 2个文件记录
        assert len(lines) >= 3

        storage.close()

    def test_volume_overflow_creates_new_volume(self, test_config, sample_files):
        """测试分卷溢出时创建新分卷"""
        storage = StorageManager(test_config)
        storage._init_new_volume()
        max_volume_size = storage.config.VOLUME_MAX_SIZE

        # 存储足够多的小文件以填满分卷
        file_path = sample_files['medium']  # 1.5KB文件
        file_size = file_path.stat().st_size
        assert file_size < max_volume_size

        save_count = int(max_volume_size / file_size) + 1  # 一共能存这么多个

        # 存储文件直到创建新分卷
        initial_volume = storage.volume_number

        for i in range(save_count):
            storage.store_small_file(file_path, f'md5_{i}')
            assert storage.volume_number == initial_volume
            storage.close()

        # 应该创建了新分卷
        storage.store_small_file(file_path, f'md5_{save_count}')
        assert storage.volume_number == initial_volume + 1

        # 验证新分卷文件存在
        new_volume_path = Path(test_config.HDD_BASE_PATH) / 'md5_repo' / 'small_files' / f'{storage.volume_number}.binary'
        new_index_path = Path(test_config.HDD_BASE_PATH) / 'md5_repo' / 'small_files' / f'{storage.volume_number}.index'

        assert new_volume_path.exists()
        assert new_index_path.exists()

        storage.close()

    def test_get_volume_info_existing(self, test_config, sample_files):
        """测试获取存在的分卷信息"""
        storage = StorageManager(test_config)

        # 存储一些文件
        file_path = sample_files['small']
        storage.store_small_file(file_path, 'md5_1')
        storage.store_small_file(sample_files['sub'], 'md5_2')

        storage.close()  # 关闭以刷新索引

        # 重新创建存储管理器来读取信息
        new_storage = StorageManager(test_config)
        info = new_storage.get_volume_info(1)

        assert info is not None
        assert info['volume'] == 1
        assert info['file_count'] >= 2
        assert len(info['entries']) >= 2

        # 检查条目内容
        md5s = [entry['md5'] for entry in info['entries']]
        assert 'md5_1' in md5s
        assert 'md5_2' in md5s

        new_storage.close()

    def test_get_volume_info_non_existing(self, test_config):
        """测试获取不存在的分卷信息"""
        storage = StorageManager(test_config)

        info = storage.get_volume_info(999)

        assert info is None

        storage.close()

    def test_close_closes_files(self, test_config):
        """测试关闭时正确关闭文件句柄"""
        storage = StorageManager(test_config)
        storage._init_new_volume()
        # 验证文件句柄存在
        assert storage.current_volume is not None
        assert storage.current_index is not None

        # 关闭存储管理器
        storage.close()

        # 验证文件句柄被关闭
        assert storage.current_volume is None
        assert storage.current_index is None
        assert storage.current_volume_size == 0

    def test_big_file_directory_creation(self, test_config, sample_files):
        """测试大文件存储时目录创建"""
        storage = StorageManager(test_config)

        file_path = sample_files['large']
        md5 = 'test_md5_abc123'

        storage.store_big_file(file_path, md5)

        # 验证目录结构
        base_dir = Path(test_config.HDD_BASE_PATH) / 'md5_repo' / 'big_files'
        md5_dir = base_dir / md5[:2]

        assert base_dir.exists()
        assert md5_dir.exists()
        assert (md5_dir / md5).exists()

        storage.close()

    def test_file_content_integrity(self, test_config, sample_files):
        """测试文件内容完整性"""
        storage = StorageManager(test_config)

        # 测试小文件
        small_file = sample_files['small']
        small_md5 = 'small_test_md5'
        original_small_content = small_file.read_bytes()

        storage.store_small_file(small_file, small_md5)
        storage.close()

        # 从分卷中读取并验证
        volume_path = Path(test_config.HDD_BASE_PATH) / 'md5_repo' / 'small_files' / '1.binary'
        index_path = Path(test_config.HDD_BASE_PATH) / 'md5_repo' / 'small_files' / '1.index'

        with open(index_path, 'r') as f:
            lines = f.readlines()

        file_record = json.loads(lines[-1].strip())
        start = file_record['start']
        length = file_record['length']

        with open(volume_path, 'rb') as f:
            f.seek(start)
            stored_content = f.read(length)
        assert stored_content == original_small_content

        # 测试大文件
        large_file = sample_files['large']
        large_md5 = 'large_test_md5'
        original_large_content = large_file.read_bytes()

        storage.store_big_file(large_file, large_md5)

        target_path = Path(test_config.HDD_BASE_PATH) / 'md5_repo' / 'big_files' / large_md5[:2] / large_md5
        stored_large_content = target_path.read_bytes()

        assert stored_large_content == original_large_content

        storage.close()

    def test_error_handling_invalid_file(self, test_config, temp_dir):
        """测试错误处理 - 无效文件"""
        storage = StorageManager(test_config)

        # 测试不存在的文件
        non_existent_file = temp_dir / "nonexistent.txt"

        with pytest.raises(FileNotFoundError):
            storage.store_file(non_existent_file, 'test_md5')

        storage.close()

    def test_index_file_json_format(self, test_config, sample_files):
        """测试索引文件JSON格式正确性"""
        storage = StorageManager(test_config)

        file_path = sample_files['small']
        md5 = 'format_test_md5'

        storage.store_small_file(file_path, md5)

        index_path = Path(test_config.HDD_BASE_PATH) / 'md5_repo' / 'small_files' / '1.index'

        with open(index_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()

        # 第一行应该是头部信息
        header = json.loads(lines[0].strip())
        assert 'volume' in header
        assert 'created_at' in header

        # 后续行应该是文件记录
        for i in range(1, len(lines)):
            if lines[i].strip():  # 跳过空行
                record = json.loads(lines[i].strip())
                assert 'md5' in record
                assert 'start' in record
                assert 'length' in record
                assert isinstance(record['start'], int)
                assert isinstance(record['length'], int)

        storage.close()
