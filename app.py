#!/usr/bin/env python3
"""
PyCos Web UI
Flask后端API服务
"""

import os
import json
import subprocess
import shutil
from pathlib import Path
from datetime import datetime
from flask import Flask, jsonify, send_file, request
from flask_cors import CORS
from config import Config
from apputils.database import DatabaseManager
from apputils.storage import StorageManager
from flask import Flask, send_from_directory, abort, send_file, jsonify, request

app = Flask(__name__)
CORS(app)  # 允许跨域请求

# 初始化配置和数据库连接
config = Config.from_env()
db_manager = DatabaseManager(config)
storage_manager = StorageManager(config)


def format_mtime(mtime_timestamp):
    """格式化时间戳为可读字符串"""
    import datetime
    return datetime.datetime.fromtimestamp(mtime_timestamp / 1000).strftime('%Y-%m-%d %H:%M:%S')


def format_size(size_bytes):
    """格式化文件大小"""
    for unit in ['B', 'KB', 'MB', 'GB']:
        if size_bytes < 1024.0:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.1f} TB"


root_folder = "./frontend/dist"


@app.route('/')
def index():
    # 确保index.html存在
    index_path = os.path.join(root_folder, 'index.html')
    if not os.path.exists(index_path):
        abort(404)  # 如果文件不存在，返回404错误

    # 返回index.html
    return send_from_directory(root_folder, 'index.html')


@app.route('/<path:filename>')
def get_file(filename):
    the_path = os.path.join(root_folder, filename)

    # 检查文件是否存在
    if not os.path.exists(the_path):
        abort(404)  # 如果文件不存在，返回404错误

        # 检查请求的文件是否为目录，如果是，则重定向到该目录下的index.html
    if os.path.isdir(the_path):
        index_path = os.path.join(the_path, 'index.html')
        if os.path.exists(index_path):
            return send_from_directory(root_folder, os.path.relpath(index_path, root_folder))

        # 返回请求的文件
    return send_from_directory(root_folder, filename)


@app.route('/get_projects')
def get_projects():
    """获取已备份的项目列表"""
    try:
        filelist_dir = config.FILELIST_DIR
        if not filelist_dir.exists():
            return jsonify({'projects': []})

        projects = []
        for item in filelist_dir.iterdir():
            if item.is_dir():
                projects.append({
                    'name': item.name,
                    'path': str(item)
                })

        return jsonify({'projects': sorted(projects, key=lambda x: x['name'])})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/project/<project_name>')
def get_project_files(project_name):
    """获取项目下的jsonl文件列表（支持分页）"""
    try:
        # 获取分页参数
        page = int(request.args.get('page', 1))
        page_size = int(request.args.get('page_size', 20))

        project_path = config.FILELIST_DIR / project_name
        if not project_path.exists():
            return jsonify({'error': '项目不存在'}), 404

        # 获取所有jsonl文件及其对应的summary
        all_files = []
        for item in project_path.iterdir():
            if item.is_file() and item.suffix == '.jsonl':
                file_info = {
                    'name': item.name,
                    'path': str(item),
                    'size': item.stat().st_size,
                    'mtime': item.stat().st_mtime
                }

                # 查找对应的summary文件
                summary_path = item.with_suffix('.json')
                if summary_path.exists():
                    try:
                        with open(summary_path, 'r', encoding='utf-8') as f:
                            summary_data = json.load(f)
                            file_info.update({
                                'source_path': summary_data.get('source_path', ''),
                                'backup_time': summary_data.get('backup_time', ''),
                                'total_files': summary_data.get('total_files', 0),
                                'total_size': summary_data.get('total_size', 0),
                                'total_size_formatted': summary_data.get('total_size_formatted', ''),
                                'new_files': summary_data.get('new_files', 0),
                                'duplicate_files': summary_data.get('duplicate_files', 0),
                                'skipped_files': summary_data.get('skipped_files', 0),
                                'error_count': summary_data.get('error_count', 0),
                                'duration_formatted': summary_data.get('duration_formatted', ''),
                                'has_summary': True
                            })
                    except Exception:
                        file_info.update({
                            'source_path': '',
                            'backup_time': '',
                            'total_files': 0,
                            'total_size': 0,
                            'total_size_formatted': '',
                            'new_files': 0,
                            'duplicate_files': 0,
                            'skipped_files': 0,
                            'error_count': 0,
                            'duration_formatted': '',
                            'has_summary': False
                        })
                else:
                    file_info.update({
                        'source_path': '',
                        'backup_time': '',
                        'total_files': 0,
                        'total_size': 0,
                        'total_size_formatted': '',
                        'new_files': 0,
                        'duplicate_files': 0,
                        'skipped_files': 0,
                        'error_count': 0,
                        'duration_formatted': '',
                        'has_summary': False
                    })

                all_files.append(file_info)

        # 按修改时间排序
        all_files.sort(key=lambda x: x['mtime'], reverse=True)

        # 计算分页
        total_files = len(all_files)
        total_pages = (total_files + page_size - 1) // page_size
        start_idx = (page - 1) * page_size
        end_idx = start_idx + page_size

        # 获取当前页的文件
        files = all_files[start_idx:end_idx]

        return jsonify({
            'files': files,
            'pagination': {
                'current_page': page,
                'page_size': page_size,
                'total_files': total_files,
                'total_pages': total_pages,
                'has_next': page < total_pages,
                'has_prev': page > 1
            }
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/project/<project_name>/<filename>')
def get_jsonl_content(project_name, filename):
    """获取jsonl文件内容（支持分页）"""
    try:
        # 获取分页参数
        page = int(request.args.get('page', 1))
        page_size = int(request.args.get('page_size', 50))

        file_path = config.FILELIST_DIR / project_name / filename
        if not file_path.exists():
            return jsonify({'error': '文件不存在'}), 404

        # 读取所有文件数据
        all_files_data = []
        with open(file_path, 'r', encoding='utf-8') as f:
            for line_num, line in enumerate(f, 1):
                try:
                    data = json.loads(line.strip())
                    all_files_data.append({
                        'line_num': line_num,
                        'filename': os.path.basename(data['fp']),
                        'filepath': data['fp'],
                        'size': data['size'],
                        'mtime': data['mtime'],
                        'md5': data['md5'],
                        'inode': data.get('inode', ''),
                        'size_formatted': format_size(data['size']),
                        'mtime_formatted': format_mtime(data['mtime'])
                    })
                except json.JSONDecodeError:
                    continue

        # 计算分页
        total_files = len(all_files_data)
        total_pages = (total_files + page_size - 1) // page_size
        start_idx = (page - 1) * page_size
        end_idx = start_idx + page_size

        # 获取当前页的文件数据
        files_data = all_files_data[start_idx:end_idx]

        return jsonify({
            'project_name': project_name,
            'filename': filename,
            'files': files_data,
            'pagination': {
                'current_page': page,
                'page_size': page_size,
                'total_files': total_files,
                'total_pages': total_pages,
                'has_next': page < total_pages,
                'has_prev': page > 1
            }
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/download/<md5>')
def download_file(md5):
    """下载文件"""
    try:
        # 从数据库获取文件信息
        file_info = db_manager.get_file_info(md5)
        if not file_info:
            return jsonify({'error': '文件不存在于数据库中'}), 404

        cos_key = file_info['cos_key']
        size = file_info['size']

        # 判断是大文件还是小文件
        if cos_key.startswith('big_files/'):
            # 大文件：直接读取
            file_path = Path(config.HDD_BASE_PATH) / 'md5_repo' / cos_key
            if not file_path.exists():
                return jsonify({'error': '文件不存在于存储中'}), 404

            # 从文件信息中获取原始文件名
            original_filename = os.path.basename(file_info['fp'])

            response = send_file(
                str(file_path),
                as_attachment=True,
                download_name=original_filename,
                mimetype='application/octet-stream',
                conditional=True,
                max_age=0
            )

            # 添加额外的响应头来确保浏览器正确处理下载
            response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
            response.headers['Pragma'] = 'no-cache'
            response.headers['Expires'] = '0'

            return response

        elif cos_key.startswith('small_files/'):
            # 小文件：从文件块中读取
            volume_number = int(cos_key.split('/')[1].split('.')[0])
            volume_info = storage_manager.get_volume_info(volume_number)

            if not volume_info:
                return jsonify({'error': '分卷信息不存在'}), 404

            # 查找文件在分卷中的位置
            file_entry = None
            for entry in volume_info['entries']:
                if entry['md5'] == md5:
                    file_entry = entry
                    break

            if not file_entry:
                return jsonify({'error': '文件在分卷中未找到'}), 404

            # 读取文件内容
            volume_path = Path(config.HDD_BASE_PATH) / 'md5_repo' / cos_key
            with open(volume_path, 'rb') as f:
                f.seek(file_entry['start'])
                content = f.read(file_entry['length'])

            # 创建临时文件用于下载
            import tempfile
            with tempfile.NamedTemporaryFile(delete=False) as tmp_file:
                tmp_file.write(content)
                tmp_file_path = tmp_file.name

            original_filename = os.path.basename(file_info['fp'])

            response = send_file(
                tmp_file_path,
                as_attachment=True,
                download_name=original_filename,
                mimetype='application/octet-stream',
                conditional=True,
                max_age=0
            )

            # 添加额外的响应头来确保浏览器正确处理下载
            response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
            response.headers['Pragma'] = 'no-cache'
            response.headers['Expires'] = '0'

            # 确保临时文件在响应完成后被清理
            @response.call_on_close
            def cleanup():
                try:
                    os.unlink(tmp_file_path)
                except Exception:
                    pass

            return response

        else:
            return jsonify({'error': '未知的文件存储类型'}), 400

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/db/stats')
def get_db_stats():
    """获取数据库统计信息"""
    try:
        # 获取集合统计信息
        hdd_files_count = db_manager.hdd_files.count_documents({})
        fast_md5_count = db_manager.fast_md5.count_documents({})

        return jsonify({
            'hdd_files_count': hdd_files_count,
            'fast_md5_count': fast_md5_count,
            'status': 'ok'
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/db/backup', methods=['POST'])
def backup_database():
    """一键备份数据库和文件列表"""
    try:
        # 创建备份目录
        backup_date = datetime.now().strftime('%Y%m%d_%H%M%S')
        backup_dir = Path(config.HDD_BASE_PATH) / 'meta_backup' / backup_date
        db_dump_dir = backup_dir / 'db_dump'
        filelist_dir = backup_dir / 'filelist'

        # 创建目录
        backup_dir.mkdir(parents=True, exist_ok=True)
        db_dump_dir.mkdir(parents=True, exist_ok=True)
        filelist_dir.mkdir(parents=True, exist_ok=True)

        result = {
            'backup_dir': str(backup_dir),
            'db_dump_success': False,
            'filelist_success': False,
            'db_dump_path': '',
            'filelist_path': '',
            'error': None
        }

        # 1. 备份数据库
        try:
            # 使用mongodump备份数据库
            cmd = [
                'mongodump',
                '--uri', config.MONGO_URI,
                '--db', config.MONGO_DB,
                '--out', str(db_dump_dir)
            ]

            process = subprocess.run(cmd, capture_output=True, text=True, timeout=300)

            if process.returncode == 0:
                result['db_dump_success'] = True
                result['db_dump_path'] = str(db_dump_dir / config.MONGO_DB)
            else:
                result['error'] = f"数据库备份失败: {process.stderr}"

        except subprocess.TimeoutExpired:
            result['error'] = "数据库备份超时"
        except Exception as e:
            result['error'] = f"数据库备份异常: {str(e)}"

        # 2. 备份文件列表
        try:
            if config.FILELIST_DIR.exists():
                # 复制整个FileList目录
                shutil.copytree(config.FILELIST_DIR, filelist_dir / 'FileList', dirs_exist_ok=True)
                result['filelist_success'] = True
                result['filelist_path'] = str(filelist_dir / 'FileList')
            else:
                result['error'] = "文件列表目录不存在"

        except Exception as e:
            if result['error']:
                result['error'] += f"; 文件列表备份失败: {str(e)}"
            else:
                result['error'] = f"文件列表备份失败: {str(e)}"

        return jsonify(result)

    except Exception as e:
        return jsonify({'error': f"备份过程中发生错误: {str(e)}"}), 500


@app.route('/health')
def health_check():
    """健康检查"""
    return jsonify({'status': 'ok'})


if __name__ == '__main__':
    print(f"启动PyCos Web UI服务...")
    print(f"FileList目录: {config.FILELIST_DIR}")
    print(f"HDD基础路径: {config.HDD_BASE_PATH}")
    app.run(host='0.0.0.0', port=5001, debug=True)
