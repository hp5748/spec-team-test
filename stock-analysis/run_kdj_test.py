"""
运行 KDJ 测试的脚本
"""
import sys
import os

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# 运行 pytest
if __name__ == "__main__":
    import pytest
    sys.exit(pytest.main([
        "tests/analyzers/test_kdj.py",
        "-v",
        "--tb=short"
    ]))
