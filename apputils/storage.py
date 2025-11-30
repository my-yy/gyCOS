import os
import json
from pathlib import Path
from typing import Tuple, Optional
from config import Config
from .utils import ensure_dir, calculate_md5

class StorageManager:
    def __init__(self, config: Config):
        self.config = config
        self.current_volume = None
        self.current_index = None
        self.current_volume_size = 0
        self.volume_number = 0
        
        # 确保基础目录存在，自动创建md5_repo子目录
        self.md5_repo_path = Path(config.HDD_BASE_PATH) / 'md5_repo'
        ensure_dir(self.md5_repo_path)
        ensure_dir(self.md5_repo_path / 'small_files')
        ensure_dir(self.md5_repo_path / 'big_files')
    
    def _init_new_volume(self):
        """初始化新的分卷或使用现有分卷"""
        import glob
        
        # 查找现有的分卷文件
        small_files_dir = self.md5_repo_path / 'small_files'
        volume_files = glob.glob(str(small_files_dir / '*.binary'))
        
        if volume_files:
            # 获取最大分卷编号
            existing_volumes = []
            for file_path in volume_files:
                try:
                    volume_num = int(Path(file_path).stem)
                    existing_volumes.append(volume_num)
                except ValueError:
                    continue
            
            if existing_volumes:
                max_volume = max(existing_volumes)
                # 检查最大分卷的大小
                volume_path = small_files_dir / f'{max_volume}.binary'
                if volume_path.exists():
                    current_size = volume_path.stat().st_size
                    if current_size < self.config.VOLUME_MAX_SIZE:
                        # 使用现有分卷
                        self.volume_number = max_volume
                        self.current_volume = open(volume_path, 'ab')
                        index_path = small_files_dir / f'{max_volume}.index'
                        self.current_index = open(index_path, 'a', encoding='utf-8')
                        self.current_volume_size = current_size
                        return
        
        # 创建新分卷
        self.volume_number += 1
        volume_path = small_files_dir / f'{self.volume_number}.binary'
        index_path = small_files_dir / f'{self.volume_number}.index'
        
        self.current_volume = open(volume_path, 'ab')
        self.current_index = open(index_path, 'a', encoding='utf-8')
        self.current_volume_size = 0
        
        # 写入空的索引文件头
        self.current_index.write(json.dumps({"volume": self.volume_number, "created_at": str(os.times())}) + '\n')
    
    def _close_current_volume(self):
        """关闭当前分卷"""
        if self.current_volume:
            self.current_volume.close()
            self.current_volume = None
        if self.current_index:
            self.current_index.close()
            self.current_index = None
        self.current_volume_size = 0
    
    def store_small_file(self, file_path: Path, md5: str) -> Tuple[str, int]:
        """存储小文件到分卷中"""
        if not self.current_volume or self.current_volume_size >= self.config.VOLUME_MAX_SIZE:
            self._close_current_volume()
            self._init_new_volume()
        
        # 记录当前位置
        start_pos = self.current_volume.tell()
        
        # 写入文件内容
        with open(file_path, 'rb') as f:
            while True:
                chunk = f.read(8192)
                if not chunk:
                    break
                self.current_volume.write(chunk)
        
        # 计算文件长度
        end_pos = self.current_volume.tell()
        file_length = end_pos - start_pos
        self.current_volume_size += file_length
        
        # 写入索引记录
        index_entry = {
            "md5": md5,
            "start": start_pos,
            "length": file_length
        }
        self.current_index.write(json.dumps(index_entry) + '\n')
        self.current_index.flush()
        
        # 返回分卷键（cos_key）
        cos_key = f"small_files/{self.volume_number}.binary"
        return cos_key, file_length
    
    def store_big_file(self, file_path: Path, md5: str) -> Tuple[str, int]:
        """存储大文件"""
        # 创建目标目录
        target_dir = self.md5_repo_path / 'big_files' / md5[:2]
        ensure_dir(target_dir)
        
        # 目标文件路径
        target_path = target_dir / md5
        
        # 复制文件
        file_size = file_path.stat().st_size
        with open(file_path, 'rb') as src, open(target_path, 'wb') as dst:
            while True:
                chunk = src.read(8192)
                if not chunk:
                    break
                dst.write(chunk)
        
        # 返回cos_key
        cos_key = f"big_files/{md5[:2]}/{md5}"
        return cos_key, file_size
    
    def store_file(self, file_path: Path, md5: str) -> Tuple[str, int]:
        """根据文件大小选择存储策略"""
        file_size = file_path.stat().st_size
        
        if file_size < self.config.SMALL_FILE_THRESHOLD:
            return self.store_small_file(file_path, md5)
        else:
            return self.store_big_file(file_path, md5)
    
    def close(self):
        """关闭存储管理器"""
        self._close_current_volume()
    
    def get_volume_info(self, volume_number: int) -> Optional[dict]:
        """获取分卷信息"""
        index_path = self.md5_repo_path / 'small_files' / f'{volume_number}.index'
        if not index_path.exists():
            return None
        
        entries = []
        with open(index_path, 'r', encoding='utf-8') as f:
            for line in f:
                try:
                    entry = json.loads(line.strip())
                    if 'md5' in entry:  # 跳过头部信息
                        entries.append(entry)
                except json.JSONDecodeError:
                    continue
        
        return {
            "volume": volume_number,
            "file_count": len(entries),
            "entries": entries
        }