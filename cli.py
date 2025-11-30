#!/usr/bin/env python3
import click
import sys
from pathlib import Path
from config import Config
from apputils.backup_engine import BackupEngine
import traceback
from apputils.database import DatabaseManager
from apputils.storage import StorageManager


@click.group()
@click.version_option(version='1.0.0')
def cli():
    """PyCos - 基于MD5查重的文件夹备份工具"""
    pass


@cli.command()
@click.argument('source_path', type=click.Path(exists=True, file_okay=False, dir_okay=True))
@click.option('--hdd-path', '-h', help='HDD基础路径 (覆盖配置文件设置)')
@click.option('--mongo-uri', '-m', help='MongoDB连接URI (覆盖配置文件设置)')
@click.option('--device-name', '-d', default='', help='设备名称，用作备份路径前缀')
@click.option('--dry-run', is_flag=True, help='仅扫描文件，不执行备份')
def backup(source_path, hdd_path, mongo_uri, device_name, dry_run):
    """备份指定目录到HDD"""

    # 加载配置
    config = Config.from_env()

    # 应用命令行参数覆盖
    if hdd_path:
        config.HDD_BASE_PATH = Path(hdd_path)
    if mongo_uri:
        config.MONGO_URI = mongo_uri

    # 检查HDD路径
    if not dry_run and not Path(config.HDD_BASE_PATH).exists():
        click.echo(f"错误: HDD路径不存在: {config.HDD_BASE_PATH}", err=True)
        click.echo("请确保HDD已挂载，或使用 --hdd-path 参数指定正确路径", err=True)
        sys.exit(1)

    if dry_run:
        click.echo("=== 干运行模式 ===")
        click.echo(f"源路径: {source_path}")
        click.echo(f"HDD路径: {config.HDD_BASE_PATH}")
        click.echo(f"MongoDB: {config.MONGO_URI}")
        click.echo("")

    try:
        engine = BackupEngine(config)

        if dry_run:
            # 仅扫描文件
            from apputils.utils import scan_files, format_bytes
            files = list(scan_files(Path(source_path), config.SKIP_PATTERNS, show_progress=True))
            total_size = sum(f.stat().st_size for f in files)

            click.echo(f"发现 {len(files)} 个文件")
            click.echo(f"总大小: {format_bytes(total_size)}")
            click.echo("\n前10个文件:")
            for f in files[:10]:
                size = f.stat().st_size
                click.echo(f"  {f} ({format_bytes(size)})")

            if len(files) > 10:
                click.echo(f"  ... 还有 {len(files) - 10} 个文件")
        else:
            # 执行备份
            stats = engine.backup_directory(source_path, device_name)

            if stats['errors']:
                sys.exit(1)

        engine.close()

    except Exception as e:
        traceback.print_exc()
        click.echo(f"备份失败: {str(e)}", err=True)
        sys.exit(1)


@cli.command()
@click.option('--hdd-path', '-h', help='HDD基础路径')
def status(hdd_path):
    """显示系统状态"""
    config = Config.from_env()
    if hdd_path:
        config.HDD_BASE_PATH = Path(hdd_path)

    try:

        db = DatabaseManager(config)
        storage = StorageManager(config)

        # 数据库统计
        total_files = db.hdd_files.count_documents({})
        total_size = sum(doc['size'] for doc in db.hdd_files.find({}, {'size': 1}))
        cached_md5 = db.fast_md5.count_documents({})

        click.echo("=== 系统状态 ===")
        click.echo(f"数据库文件数: {total_files}")
        click.echo(f"数据库总大小: {format_bytes(total_size)}")
        click.echo(f"缓存的MD5数: {cached_md5}")

        # 存储统计
        small_files_dir = Path(config.HDD_BASE_PATH) / 'md5_repo' / 'small_files'
        if small_files_dir.exists():
            volumes = list(small_files_dir.glob('*.binary'))
            click.echo(f"小文件分卷数: {len(volumes)}")

        big_files_dir = Path(config.HDD_BASE_PATH) / 'md5_repo' / 'big_files'
        if big_files_dir.exists():
            big_files = list(big_files_dir.rglob('*'))
            big_files = [f for f in big_files if f.is_file()]
            click.echo(f"大文件数: {len(big_files)}")

        db.close()
        storage.close()

    except Exception as e:
        click.echo(f"获取状态失败: {str(e)}", err=True)
        sys.exit(1)


@cli.command()
@click.argument('volume_number', type=int)
@click.option('--hdd-path', '-h', help='HDD基础路径')
def volume_info(volume_number, hdd_path):
    """显示分卷信息"""
    config = Config.from_env()
    if hdd_path:
        config.HDD_BASE_PATH = Path(hdd_path)

    storage = StorageManager(config)
    info = storage.get_volume_info(volume_number)

    if info is None:
        click.echo(f"分卷 {volume_number} 不存在", err=True)
        sys.exit(1)

    click.echo(f"=== 分卷 {volume_number} 信息 ===")
    click.echo(f"文件数量: {info['file_count']}")

    if info['entries']:
        click.echo("\n前10个文件:")
        for entry in info['entries'][:10]:
            click.echo(f"  MD5: {entry['md5'][:16]}... 位置: {entry['start']}-{entry['start'] + entry['length']}")

    storage.close()


def format_bytes(bytes_size: int) -> str:
    """格式化字节大小为可读格式"""
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if bytes_size < 1024.0:
            return f"{bytes_size:.2f} {unit}"
        bytes_size /= 1024.0
    return f"{bytes_size:.2f} PB"


if __name__ == '__main__':
    cli()
