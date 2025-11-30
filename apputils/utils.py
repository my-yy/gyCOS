import os
import hashlib
import json
import fnmatch
import pdb
import time
from pathlib import Path
from typing import Generator, Tuple, Optional
from datetime import datetime
from config import Config

def calculate_md5(file_path: Path) -> str:
    """计算文件的MD5值"""
    hash_md5 = hashlib.md5()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            hash_md5.update(chunk)
    return hash_md5.hexdigest()

def get_file_metadata(file_path: Path) -> Tuple[int, int, int]:
    """获取文件元数据：inode, size, mtime"""
    stat = file_path.stat()
    return stat.st_ino, stat.st_size, int(stat.st_mtime * 1000)

def should_skip_path(path: Path, skip_patterns: list) -> bool:
    """判断是否应该跳过该路径"""
    path_str = str(path)
    path_name = path.name
    
    for pattern in skip_patterns:
        # 检查完整路径是否匹配模式
        if fnmatch.fnmatch(path_str, f"*{pattern}*"):
            return True
        # 检查文件名是否匹配模式（支持通配符）

        if fnmatch.fnmatch(path_name, pattern):
            return True
        # 为了向后兼容，保留简单的字符串包含检查
        if pattern in path_str:
            return True
    return False

def scan_files(directory: Path, skip_patterns: list, show_progress: bool = False) -> Generator[Path, None, None]:
    """递归扫描目录下的所有文件
    
    Args:
        directory: 要扫描的目录路径
        skip_patterns: 跳过的文件/目录模式列表
        show_progress: 是否显示扫描进度（文件数量和扫描速度）
    """
    scanned_count = 0
    start_time = time.time()
    last_update_time = start_time
    
    for item in directory.rglob('*'):
        if item.is_file() and not should_skip_path(item, skip_patterns):
            scanned_count += 1
            
            # 每秒更新一次进度显示
            if show_progress:
                current_time = time.time()
                if current_time - last_update_time >= 1.0:  # 每秒更新一次
                    elapsed_time = current_time - start_time
                    scan_speed = scanned_count / elapsed_time if elapsed_time > 0 else 0
                    print(f"\r已扫描: {scanned_count} 个文件 (速度: {scan_speed:.1f} 文件/秒)", end='', flush=True)
                    last_update_time = current_time
            
            yield item
    
    # 扫描完成后显示最终统计
    if show_progress:
        total_time = time.time() - start_time
        avg_speed = scanned_count / total_time if total_time > 0 else 0
        print(f"\r扫描完成: 共 {scanned_count} 个文件 (平均速度: {avg_speed:.1f} 文件/秒，耗时: {total_time:.1f}秒)")

def write_filelist_entry(file_list_path: Path, entry: dict):
    """写入文件列表条目"""
    with open(file_list_path, 'a', encoding='utf-8') as f:
        f.write(json.dumps(entry, ensure_ascii=False) + '\n')

def ensure_dir(path: Path):
    """确保目录存在"""
    path.mkdir(parents=True, exist_ok=True)

def format_bytes(bytes_size: int) -> str:
    """格式化字节大小为可读格式"""
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if bytes_size < 1024.0:
            return f"{bytes_size:.2f} {unit}"
        bytes_size /= 1024.0
    return f"{bytes_size:.2f} PB"

def get_current_date_str() -> str:
    # 2021-07-06_14-35-01
    return datetime.now().strftime('%Y-%m-%d_%H-%M-%S')