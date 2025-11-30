#!/usr/bin/env python3
"""
PyCos测试运行脚本
提供便捷的测试执行和报告生成
"""

import os
import sys
import subprocess
import argparse
from pathlib import Path


def run_command(cmd, description):
    """运行命令并处理结果"""
    print(f"\n{'='*60}")
    print(f"执行: {description}")
    print(f"命令: {' '.join(cmd)}")
    print(f"{'='*60}")
    
    try:
        result = subprocess.run(cmd, check=True, capture_output=True, text=True)
        print(result.stdout)
        if result.stderr:
            print("警告信息:")
            print(result.stderr)
        return True
    except subprocess.CalledProcessError as e:
        print(f"错误: {e}")
        print("标准输出:")
        print(e.stdout)
        print("错误输出:")
        print(e.stderr)
        return False


def main():
    parser = argparse.ArgumentParser(description="PyCos测试运行器")
    parser.add_argument('--unit', action='store_true', help='只运行单元测试')
    parser.add_argument('--integration', action='store_true', help='只运行集成测试')
    parser.add_argument('--coverage', action='store_true', help='生成覆盖率报告')
    parser.add_argument('--html', action='store_true', help='生成HTML覆盖率报告')
    parser.add_argument('--verbose', '-v', action='store_true', help='详细输出')
    parser.add_argument('--fast', action='store_true', help='跳过慢速测试')
    parser.add_argument('--file', '-f', help='运行特定测试文件')
    parser.add_argument('--function', '-k', help='运行匹配名称的测试函数')
    parser.add_argument('--skip-quality-check', action='store_true', help='跳过代码质量检查')
    
    args = parser.parse_args()
    
    # 基础pytest命令
    cmd = ['python', '-m', 'pytest']
    
    # 添加测试文件或目录
    if args.file:
        cmd.append(args.file)
    elif args.unit:
        cmd.extend(['-m', 'unit or not integration'])
    elif args.integration:
        cmd.extend(['-m', 'integration'])
    else:
        cmd.append('tests/')
    
    # 添加选项
    if args.verbose:
        cmd.append('-v')
    else:
        cmd.append('-q')
    
    if args.fast:
        cmd.extend(['-m', 'not slow'])
    
    if args.function:
        cmd.extend(['-k', args.function])
    
    # 覆盖率选项
    if args.coverage or args.html:
        cmd.extend(['--cov=.'])
        if args.html:
            cmd.extend(['--cov-report=html:htmlcov'])
        cmd.extend(['--cov-report=term-missing'])
    
    # 运行测试
    success = run_command(cmd, "运行PyCos测试")
    
    if success and args.html:
        print(f"\nHTML覆盖率报告已生成: {Path.cwd()}/htmlcov/index.html")

    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()