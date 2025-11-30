# gyCOS - 基于MD5查重的文件夹备份工具

适用于macOS的高效文件备份程序，通过MD5查重机制节约磁盘空间，采用小文件分卷备份策略。

## 核心功能

- **MD5查重**: 通过MD5值避免重复存储相同文件
- **分卷存储**: 小文件合并存储到1GB分卷，大文件独立存储
- **命令行界面**: 通过CLI工具进行备份，实时显示备份进度和统计信息
- **Web GUI界面**: 图形化界面查看备份内容

## 环境要求

- Python 3.10+
- MongoDB服务（默认运行在 `mongodb://localhost:27017/`）

```bash
pip install -r requirements.txt
```

## 使用方法

### 备份目录

```bash
# 设置环境变量
export GYCOS_MONGO_URI="mongodb://localhost:27017"  # MongoDB数据库
export GYCOS_HDD_BASE_PATH="/Volumes/ExternalDrive/backup"  # 备份存储目录

# 基本备份
python main.py backup /path/to/source/directory

# 指定设备名称
python main.py backup /path/to/source --device-name "MyMacBook"
```

### Web GUI界面

项目提供Web图形界面，用于查看备份内容和下载文件：

```bash
# 1. 构建前端（仅需运行一次）
cd frontend && npm run build

# 2. 启动Flask服务器
export GYCOS_MONGO_URI="mongodb://localhost:27017"
export GYCOS_HDD_BASE_PATH="/Volumes/ExternalDrive/backup"
python app.py

# 3. 浏览器访问
# 默认地址: http://localhost:5001
```


## 存储策略

### 小文件 (< 200MB)
- 存储位置: `/hdd_path/md5_repo/small_files/<序号>.binary`
- 索引文件: `/hdd_path/md5_repo/small_files/<序号>.index`
- 分卷大小: 每个分卷最大1GB，超出时自动创建新分卷

### 大文件 (>= 200MB)
- 存储位置: `/hdd_path/md5_repo/big_files/<md5前2位>/<md5>`

## 数据库设计

### HDD文件映射表 (hdd_files)
```javascript
{
  "md5": "文件MD5值",
  "cos_key": "存储位置标识",
  "size": "文件大小",
  "fp": "原始文件路径",
  "created_at": "创建时间"
}
```

### FastMD5表 (fast_md5)
```javascript
{
  "inode_size_mtime": "device_name-inode-size-mtime字符串",
  "md5": "缓存的MD5值",
  "created_at": "缓存时间"
}
```
原理：inode是文件的唯一标识，修改文件路径\内容均不会改变inode，因此可以用来区分文件。
若文件大小（size）、修改时间（mtime）都没变化，则认为文件未发生变动，复用之前计算的MD5值。

> **注意：**
> 1. 移动硬盘需为APFS格式（或Linux的ext4格式），Windows的NTFS、exFAT均**不支持inode** （不清楚运行结果会如何）
> 2. inode唯一性仅存在于单个磁盘，不同硬盘inode相互独立。因此多磁盘备份时建议设置不同的device-name以避免inode重复 （后续版本会考虑自动获取device-name）

## 文件列表

备份过程中生成文件列表:
```
~/gyCOS/FileList/<路径>/<日期YMD>.jsonl
```

每行包含:
```json
{
  "fp": "文件路径",
  "md5": "MD5值",
  "inode": "inode号",
  "size": "文件大小",
  "mtime": "修改时间(ms)"
}
```

## 默认跳过

以下文件和目录会被自动跳过:
- `.DS_Store`
- `node_modules`
- `.git`
- `__pycache__`
- `.pytest_cache`
- `.venv`, `venv`
- `.idea`, `.vscode`

## 许可证

GNU AGPLv3