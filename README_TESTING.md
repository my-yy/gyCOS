# gyCOS 测试文档

## 概述

gyCOS项目包含完整的单元测试和集成测试套件，确保代码质量和功能正确性。

## 测试结构

```
tests/
├── __init__.py              # 测试包初始化
├── conftest.py              # 测试配置和夹具
├── test_config.py           # 配置管理测试
├── test_utils.py            # 工具函数测试
├── test_database.py         # 数据库管理测试
├── test_storage.py          # 存储管理测试
├── test_backup_engine.py    # 备份引擎测试
├── test_cli.py              # CLI接口测试
└── test_integration.py      # 集成测试
```

## 测试覆盖范围

### 1. 配置管理测试 (`test_config.py`)
- ✅ 默认配置加载
- ✅ 环境变量覆盖
- ✅ 配置属性验证
- ✅ 跳过模式验证

### 2. 工具函数测试 (`test_utils.py`)
- ✅ MD5计算（小文件、大文件、空文件）
- ✅ 文件元数据获取
- ✅ 路径跳过判断
- ✅ 文件扫描（递归、跳过模式）
- ✅ 文件列表写入
- ✅ 目录创建
- ✅ 字节格式化
- ✅ 日期字符串生成

### 3. 数据库管理测试 (`test_database.py`)
- ✅ 数据库连接和初始化
- ✅ 集合和索引创建
- ✅ 快速MD5缓存（查询、添加、重复处理）
- ✅ 文件存在检查
- ✅ 文件记录管理（添加、更新、查询）
- ✅ 大数据集操作
- ✅ 错误处理

### 4. 存储管理测试 (`test_storage.py`)
- ✅ 目录初始化
- ✅ 分卷管理（创建、轮换）
- ✅ 小文件存储（分卷存储）
- ✅ 大文件存储（独立存储）
- ✅ 文件路由逻辑
- ✅ 索引文件管理
- ✅ 内容完整性验证
- ✅ 错误处理

### 5. 备份引擎测试 (`test_backup_engine.py`)
- ✅ 引擎初始化
- ✅ MD5获取策略（小文件直接计算、大文件缓存）
- ✅ 文件列表路径创建
- ✅ 备份流程（成功、重复、错误）
- ✅ 统计信息生成
- ✅ 输出格式验证
- ✅ 资源清理

### 6. CLI接口测试 (`test_cli.py`)
- ✅ 命令行参数解析
- ✅ 备份命令（基本、带参数、干运行）
- ✅ 状态命令
- ✅ 分卷信息命令
- ✅ 错误处理和用户反馈
- ✅ 帮助和版本信息

### 7. 集成测试 (`test_integration.py`)
- ✅ 完整备份工作流程
- ✅ 重复文件处理
- ✅ 大小文件存储策略
- ✅ 文件跳过模式
- ✅ MD5缓存机制
- ✅ 分卷轮换
- ✅ 文件列表生成
- ✅ 配置环境变量覆盖

## 安装测试依赖

```bash
# 安装测试依赖
pip install -r test-requirements.txt

# 或者安装完整依赖（包括测试依赖）
pip install -r requirements.txt
pip install -r test-requirements.txt
```

## 运行测试

### 使用便捷脚本

```bash
# 运行所有测试
python run_tests.py

# 只运行单元测试
python run_tests.py --unit

# 只运行集成测试
python run_tests.py --integration

# 生成覆盖率报告
python run_tests.py --coverage

# 生成HTML覆盖率报告
python run_tests.py --html

# 详细输出
python run_tests.py --verbose

# 跳过慢速测试
python run_tests.py --fast

# 运行特定测试文件
python run_tests.py --file tests/test_config.py

# 运行匹配名称的测试
python run_tests.py --function "test_md5"
```

### 直接使用pytest

```bash
# 运行所有测试
pytest

# 运行特定测试文件
pytest tests/test_config.py

# 运行特定测试类
pytest tests/test_utils.py::TestUtils

# 运行特定测试函数
pytest tests/test_utils.py::TestUtils::test_calculate_md5_small_file

# 生成覆盖率报告
pytest --cov=. --cov-report=html

# 详细输出
pytest -v

# 只运行失败的测试
pytest --lf

# 并行运行（需要pytest-xdist）
pytest -n auto
```

## 测试配置

### pytest.ini
- 配置测试发现模式
- 设置覆盖率阈值（80%）
- 定义测试标记
- 配置输出格式

### conftest.py
- 提供测试夹具（fixtures）
- 模拟MongoDB连接
- 创建临时目录
- 生成测试文件

## 测试标记

```python
@pytest.mark.unit          # 单元测试
@pytest.mark.integration   # 集成测试
@pytest.mark.slow          # 慢速测试
@pytest.mark.database      # 需要数据库的测试
@pytest.mark.storage       # 需要存储的测试
```

## 覆盖率报告

运行测试后，覆盖率报告会生成在：
- 终端输出：`--cov-report=term-missing`
- HTML报告：`htmlcov/index.html`

## 持续集成

测试可以在CI/CD流水线中运行：

```yaml
# GitHub Actions示例
- name: Run Tests
  run: |
    pip install -r test-requirements.txt
    python run_tests.py --coverage --html
```

## 调试测试

```bash
# 在测试中进入调试模式
pytest --pdb

# 只在第一个失败时停止
pytest -x

# 显示本地变量
pytest -l

# 捕获输出
pytest -s
```

## 编写新测试

1. 在相应的测试文件中添加测试函数
2. 使用描述性的函数名：`test_功能_场景`
3. 使用AAA模式：Arrange（准备）、Act（执行）、Assert（验证）
4. 使用适当的夹具和模拟
5. 添加必要的标记

```python
def test_new_feature_should_work(self, test_config):
    # Arrange - 准备测试数据
    config = test_config
    
    # Act - 执行被测试的功能
    result = function_to_test(config)
    
    # Assert - 验证结果
    assert result.is_success
    assert result.data == expected_data
```

## 测试最佳实践

1. **独立性**：每个测试应该独立运行
2. **可重复性**：测试结果应该一致
3. **快速执行**：单元测试应该快速完成
4. **清晰描述**：测试名称和断言应该清晰
5. **适当模拟**：使用模拟对象隔离依赖
6. **边界测试**：测试边界条件和错误情况
7. **覆盖率**：保持高测试覆盖率（目标80%+）

## 故障排除

### 常见问题

1. **MongoDB连接失败**
   - 确保MongoDB服务运行
   - 检查连接字符串
   - 使用mongomock进行测试

2. **权限错误**
   - 检查文件权限
   - 使用临时目录进行测试

3. **依赖缺失**
   - 安装所有测试依赖
   - 检查Python版本兼容性

4. **测试超时**
   - 增加超时时间
   - 优化测试数据大小

## 性能测试

对于性能敏感的操作，可以使用pytest-benchmark：

```bash
pip install pytest-benchmark
pytest --benchmark-only
```

## 测试数据管理

- 使用临时目录避免污染文件系统
- 使用已知MD5值的测试文件
- 在测试后清理资源
- 使用固定大小的测试数据