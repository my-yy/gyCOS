"""
数据库管理测试
"""

from datetime import datetime

from apputils.database import DatabaseManager


class TestDatabaseManager:
    """数据库管理器测试"""
    
    def test_init_with_real_config(self, test_config, mock_mongo_client):
        """测试使用真实配置初始化"""
        # 使用依赖注入方式创建DatabaseManager
        db_manager = DatabaseManager(test_config, client=mock_mongo_client)
        
        assert db_manager.config == test_config
        assert db_manager.client == mock_mongo_client
        assert db_manager.db == mock_mongo_client[test_config.MONGO_DB]
        
        # 验证集合存在
        assert hasattr(db_manager, 'hdd_files')
        assert hasattr(db_manager, 'fast_md5')
        
        db_manager.close()
    
    def test_init_collections_and_indexes(self, test_config, mock_mongo_client):
        """测试集合和索引初始化"""
        db_manager = DatabaseManager(test_config, client=mock_mongo_client)
        
        # 验证集合被创建
        assert 'hdd_files' in db_manager.db.list_collection_names()
        assert 'fast_md5' in db_manager.db.list_collection_names()
        
        # 验证索引被创建（通过查询索引信息）
        hdd_files_indexes = list(db_manager.hdd_files.list_indexes())
        fast_md5_indexes = list(db_manager.fast_md5.list_indexes())
        
        # 应该有默认的_id索引和自定义索引
        assert len(hdd_files_indexes) >= 2  # _id 和 md5
        assert len(fast_md5_indexes) >= 2  # _id 和 inode_size_mtime
        
        db_manager.close()
    
    def test_get_fast_md5_existing(self, test_config, mock_mongo_client):
        """测试获取已存在的快速MD5"""
        db_manager = DatabaseManager(test_config, client=mock_mongo_client)
        
        # 清理数据确保测试隔离
        db_manager.clear_collections()
        
        # 插入测试数据
        test_key = "123-1024-1234567890"
        test_md5 = "abc123def456"
        
        db_manager.fast_md5.insert_one({
            "inode_size_mtime": test_key,
            "md5": test_md5,
            "created_at": datetime.now()
        })
        
        # 测试获取
        result = db_manager.get_fast_md5(123, 1024, 1234567890)
        assert result == test_md5
        
        db_manager.close()
    
    def test_get_fast_md5_non_existing(self, test_config, mock_mongo_client):
        """测试获取不存在的快速MD5"""
        db_manager = DatabaseManager(test_config, client=mock_mongo_client)
        
        result = db_manager.get_fast_md5(999, 999, 9999999999)
        assert result is None
        
        db_manager.close()
    
    def test_cache_fast_md5_new(self, test_config, mock_mongo_client):
        """测试缓存新的快速MD5"""
        db_manager = DatabaseManager(test_config, client=mock_mongo_client)
        
        # 清理数据确保测试隔离
        db_manager.clear_collections()
        
        # 缓存MD5
        db_manager.cache_fast_md5(123, 1024, 1234567890, "abc123def456")
        
        # 验证数据被插入
        result = db_manager.fast_md5.find_one({
            "inode_size_mtime": "123-1024-1234567890"
        })
        
        assert result is not None
        assert result["md5"] == "abc123def456"
        assert "created_at" in result
        
        db_manager.close()
    
    def test_cache_fast_md5_duplicate(self, test_config, mock_mongo_client):
        """测试缓存重复的快速MD5"""
        db_manager = DatabaseManager(test_config, client=mock_mongo_client)
        
        # 清理数据确保测试隔离
        db_manager.clear_collections()
        
        # 第一次缓存
        db_manager.cache_fast_md5(123, 1024, 1234567890, "abc123def456")
        
        # 第二次缓存相同数据（不应该抛出异常）
        db_manager.cache_fast_md5(123, 1024, 1234567890, "abc123def456")
        
        # 验证只有一条记录
        count = db_manager.fast_md5.count_documents({
            "inode_size_mtime": "123-1024-1234567890"
        })
        assert count == 1
        
        db_manager.close()
    
    def test_file_exists_true(self, test_config, mock_mongo_client):
        """测试文件存在检查 - 存在"""
        db_manager = DatabaseManager(test_config, client=mock_mongo_client)
        
        # 清理数据确保测试隔离
        db_manager.clear_collections()
        
        # 插入测试文件记录
        test_md5 = "abc123def456"
        db_manager.hdd_files.insert_one({
            "_id": test_md5,
            "md5": test_md5,
            "cos_key": "test_key",
            "size": 1024,
            "fp": "/test/file.txt",
            "created_at": datetime.now()
        })
        
        # 测试检查
        result = db_manager.file_exists(test_md5)
        assert result is True
        
        db_manager.close()
    
    def test_file_exists_false(self, test_config, mock_mongo_client):
        """测试文件存在检查 - 不存在"""
        db_manager = DatabaseManager(test_config, client=mock_mongo_client)
        
        result = db_manager.file_exists("nonexistent_md5")
        assert result is False
        
        db_manager.close()
    
    def test_add_file_record_new(self, test_config, mock_mongo_client):
        """测试添加新文件记录"""
        db_manager = DatabaseManager(test_config, client=mock_mongo_client)
        
        # 清理数据确保测试隔离
        db_manager.clear_collections()
        
        test_md5 = "abc123def456"
        cos_key = "test_volume/1.binary"
        size = 1024
        fp = "/test/file.txt"
        
        db_manager.add_file_record(test_md5, cos_key, size, fp)
        
        # 验证记录被插入
        result = db_manager.hdd_files.find_one({"md5": test_md5})
        
        assert result is not None
        assert result["md5"] == test_md5
        assert result["cos_key"] == cos_key
        assert result["size"] == size
        assert result["fp"] == fp
        assert "created_at" in result
        
        db_manager.close()
    
    def test_add_file_record_duplicate(self, test_config, mock_mongo_client):
        """测试添加重复文件记录"""
        db_manager = DatabaseManager(test_config, client=mock_mongo_client)
        
        # 清理数据确保测试隔离
        db_manager.clear_collections()
        
        test_md5 = "abc123def456"
        
        # 第一次添加
        db_manager.add_file_record(test_md5, "key1", 1024, "/path1")
        
        # 第二次添加相同MD5（应该更新路径）
        db_manager.add_file_record(test_md5, "key2", 2048, "/path2")
        
        # 验证只有一条记录，且是最新信息
        count = db_manager.hdd_files.count_documents({"md5": test_md5})
        assert count == 1
        
        result = db_manager.hdd_files.find_one({"md5": test_md5})
        assert result["fp"] == "/path2"
        assert "updated_at" in result
        
        db_manager.close()
    
    def test_get_file_info_existing(self, test_config, mock_mongo_client):
        """测试获取文件信息 - 存在"""
        db_manager = DatabaseManager(test_config, client=mock_mongo_client)
        
        # 清理数据确保测试隔离
        db_manager.clear_collections()
        
        test_md5 = "abc123def456"
        test_data = {
            "_id": test_md5,
            "md5": test_md5,
            "cos_key": "test_key",
            "size": 1024,
            "fp": "/test/file.txt",
            "created_at": datetime.now()
        }
        
        db_manager.hdd_files.insert_one(test_data)
        
        result = db_manager.get_file_info(test_md5)
        
        assert result is not None
        assert result["md5"] == test_md5
        assert result["cos_key"] == "test_key"
        assert result["size"] == 1024
        
        db_manager.close()
    
    def test_get_file_info_non_existing(self, test_config, mock_mongo_client):
        """测试获取文件信息 - 不存在"""
        db_manager = DatabaseManager(test_config, client=mock_mongo_client)
        
        result = db_manager.get_file_info("nonexistent_md5")
        assert result is None
        
        db_manager.close()
    
    def test_close(self, test_config, mock_mongo_client):
        """测试关闭数据库连接"""
        db_manager = DatabaseManager(test_config, client=mock_mongo_client)
        
        # 调用close方法
        db_manager.close()
        
        # mongomock的close方法不会抛出异常，这里只是确保方法能正常调用
        assert True

    
    def test_large_dataset_operations(self, test_config, mock_mongo_client):
        """测试大数据集操作"""
        db_manager = DatabaseManager(test_config, client=mock_mongo_client)
        
        # 清理数据确保测试隔离
        db_manager.clear_collections()
        
        # 插入大量测试数据
        test_data = []
        for i in range(100):
            test_data.append({
                "_id": f"md5_{i:03d}",
                "md5": f"md5_{i:03d}",
                "cos_key": f"volume_{i//10}.binary",
                "size": 1024 * (i + 1),
                "fp": f"/test/file_{i}.txt",
                "created_at": datetime.now()
            })
        
        # 批量插入
        db_manager.hdd_files.insert_many(test_data)
        
        # 验证数据量
        count = db_manager.hdd_files.count_documents({})
        assert count == 100
        
        # 测试文件存在检查
        assert db_manager.file_exists("md5_050") is True
        assert db_manager.file_exists("md5_999") is False
        
        # 测试获取文件信息
        info = db_manager.get_file_info("md5_075")
        assert info is not None
        assert info["size"] == 1024 * 76
        
        db_manager.close()