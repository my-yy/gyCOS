import os
import hashlib
from datetime import datetime
from typing import Optional, Dict, Any
from pymongo import MongoClient
from pymongo.collection import Collection
from pymongo.errors import DuplicateKeyError
from config import Config
import pdb

class DatabaseManager:
    def __init__(self, config: Config, client: Optional[MongoClient] = None):
        self.config = config
        # 支持依赖注入，便于测试
        if client is not None:
            self.client = client
        else:
            self.client = MongoClient(config.MONGO_URI)
        self.db = self.client[config.MONGO_DB]

        # 创建集合和索引
        self._init_collections()

    def _init_collections(self):
        """初始化集合和索引"""
        # HDD文件映射表
        self.hdd_files: Collection = self.db.hdd_files
        self.hdd_files.create_index("md5", unique=True)
        self.hdd_files.create_index("fp")

        # FastMD5表
        self.fast_md5: Collection = self.db.fast_md5
        self.fast_md5.create_index("inode_size_mtime", unique=True)
        self.fast_md5.create_index("md5")

    def clear_collections(self):
        """清空所有集合数据（用于测试）"""
        self.hdd_files.delete_many({})
        self.fast_md5.delete_many({})

    def get_fast_md5(self, inode: int, size: int, mtime: int, device_name: str = '') -> Optional[str]:
        """通过inode-size-mtime获取缓存的md5"""
        if device_name:
            key = f"{device_name}_{inode}-{size}-{mtime}"
        else:
            key = f"{inode}-{size}-{mtime}"
        result = self.fast_md5.find_one({"inode_size_mtime": key})
        return result["md5"] if result else None

    def cache_fast_md5(self, inode: int, size: int, mtime: int, md5: str, device_name: str = ''):
        """缓存md5到FastMD5表"""
        if device_name:
            key = f"{device_name}_{inode}-{size}-{mtime}"
        else:
            key = f"{inode}-{size}-{mtime}"
        try:
            self.fast_md5.insert_one({
                "inode_size_mtime": key,
                "md5": md5,
                "device_name": device_name,
                "created_at": datetime.now()
            })
        except DuplicateKeyError:
            pass  # 已存在，忽略

    def file_exists(self, md5: str) -> bool:
        """检查文件是否已存在"""
        return self.hdd_files.find_one({"md5": md5}) is not None

    def add_file_record(self, md5: str, cos_key: str, size: int, fp: str):
        """添加文件记录到HDD映射表"""
        try:
            self.hdd_files.insert_one({
                "_id": md5,
                "md5": md5,
                "cos_key": cos_key,
                "size": size,
                "fp": fp,
                "created_at": datetime.now()
            })
        except DuplicateKeyError:
            pass  # 已存在，更新路径
            self.hdd_files.update_one(
                {"md5": md5},
                {"$set": {"fp": fp, "updated_at": datetime.now()}}
            )

    def get_file_info(self, md5: str) -> Optional[Dict[str, Any]]:
        """获取文件信息"""
        result = self.hdd_files.find_one({"md5": md5})
        return result

    def close(self):
        """关闭数据库连接"""
        self.client.close()
