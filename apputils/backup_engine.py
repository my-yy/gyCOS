import os
import json
import time
from pathlib import Path
from typing import Optional
from tqdm import tqdm
from config import Config
from .database import DatabaseManager
from .storage import StorageManager
from .utils import (
    scan_files, get_file_metadata, calculate_md5, 
    write_filelist_entry, ensure_dir, get_current_date_str,
    format_bytes
)

class BackupEngine:
    def __init__(self, config: Config):
        self.config = config
        self.db = DatabaseManager(config)
        self.storage = StorageManager(config)
    
    def _get_or_calculate_md5(self, file_path: Path, device_name: str = '') -> str:
        """获取或计算文件的MD5值"""
        inode, size, mtime = get_file_metadata(file_path)
        
        # 小文件直接计算
        if size < self.config.FAST_MD5_THRESHOLD:
            return calculate_md5(file_path)
        
        # 大文件先查缓存
        cached_md5 = self.db.get_fast_md5(inode, size, mtime, device_name)
        if cached_md5:
            return cached_md5
        
        # 计算MD5并缓存
        md5 = calculate_md5(file_path)
        self.db.cache_fast_md5(inode, size, mtime, md5, device_name)
        return md5
    
    def _create_filelist_path(self, source_path: Path, device_name: str = '') -> Path:
        """创建文件列表路径"""
        # 将路径转换为安全的文件名
        safe_path = str(source_path).replace('/', '_').replace(':', '_')
        
        # 如果有设备名，添加前缀
        if device_name:
            safe_path = f"{device_name}{safe_path}"
        
        date_str = get_current_date_str()
        
        filelist_dir = Path(self.config.FILELIST_DIR) / safe_path
        ensure_dir(filelist_dir)
        
        return filelist_dir / f"{date_str}.jsonl"
    
    def backup_directory(self, source_path: str, device_name: str = '') -> dict:
        """备份指定目录"""
        start_time = time.time()
        
        source_dir = Path(source_path)
        if not source_dir.exists() or not source_dir.is_dir():
            raise ValueError(f"源路径不存在或不是目录: {source_path}")
        
        print(f"开始备份目录: {source_dir}")
        
        # 扫描文件
        print("正在扫描文件...")
        files = list(scan_files(source_dir, self.config.SKIP_PATTERNS, show_progress=True))
        total_files = len(files)
        total_size = sum(f.stat().st_size for f in files)
        
        print(f"发现 {total_files} 个文件，总大小: {format_bytes(total_size)}")
        
        # 创建文件列表路径
        filelist_path = self._create_filelist_path(source_dir, device_name)
        
        # 统计信息
        stats = {
            "total_files": total_files,
            "total_size": total_size,
            "skipped_files": 0,
            "new_files": 0,
            "duplicate_files": 0,
            "errors": []
        }
        
        # 处理每个文件
        with tqdm(total=total_files, desc="备份进度", unit="文件") as pbar:
            for file_path in files:
                try:
                    # 获取文件元数据
                    inode, size, mtime = get_file_metadata(file_path)
                    
                    # 计算MD5
                    md5 = self._get_or_calculate_md5(file_path, device_name)
                    
                    # 检查文件是否已存在
                    if self.db.file_exists(md5):
                        stats["duplicate_files"] += 1
                        stats["skipped_files"] += 1
                    else:
                        # 存储文件
                        cos_key, stored_size = self.storage.store_file(file_path, md5)
                        
                        # 添加到数据库
                        self.db.add_file_record(md5, cos_key, stored_size, str(file_path))
                        stats["new_files"] += 1
                    
                    # 写入文件列表
                    entry = {
                        "fp": str(file_path),
                        "md5": md5,
                        "inode": inode,
                        "size": size,
                        "mtime": mtime
                    }
                    write_filelist_entry(filelist_path, entry)
                    
                except Exception as e:
                    error_msg = f"处理文件 {file_path} 时出错: {str(e)}"
                    stats["errors"].append(error_msg)
                    print(f"错误: {error_msg}")
                
                pbar.update(1)
        
        # 关闭资源
        self.storage.close()
        
        # 计算运行耗时
        end_time = time.time()
        duration = end_time - start_time
        
        # 创建统计信息JSON文件
        summary_path = filelist_path.with_suffix('.json')
        summary_data = {
            "source_path": str(source_dir),
            "backup_time": get_current_date_str(),
            "duration_seconds": round(duration, 2),
            "duration_formatted": f"{int(duration//60)}分{int(duration%60)}秒",
            "total_files": stats["total_files"],
            "total_size": stats["total_size"],
            "total_size_formatted": format_bytes(stats["total_size"]),
            "new_files": stats["new_files"],
            "duplicate_files": stats["duplicate_files"],
            "skipped_files": stats["skipped_files"],
            "error_count": len(stats["errors"]),
            "errors": stats["errors"],
            "filelist_path": str(filelist_path),
            "summary_path": str(summary_path)
        }
        
        # 保存统计信息到JSON文件
        with open(summary_path, 'w', encoding='utf-8') as f:
            json.dump(summary_data, f, ensure_ascii=False, indent=2)
        
        # 输出统计信息
        print("\n备份完成!")
        print(f"运行耗时: {summary_data['duration_formatted']}")
        print(f"总文件数: {stats['total_files']}")
        print(f"总大小: {summary_data['total_size_formatted']}")
        print(f"新增文件: {stats['new_files']}")
        print(f"重复文件: {stats['duplicate_files']}")
        print(f"错误数量: {len(stats['errors'])}")
        
        if stats['errors']:
            print("\n错误详情:")
            for error in stats['errors']:
                print(f"  - {error}")
        
        print(f"\n文件列表已保存到: {filelist_path}")
        print(f"统计信息已保存到: {summary_path}")
        
        return stats
    
    def close(self):
        """关闭引擎"""
        self.storage.close()
        self.db.close()