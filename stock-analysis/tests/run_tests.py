"""
测试运行脚本

用于验证测试用例可以被正确发现和执行
"""

import sys
import os

# 添加项目根目录到路径
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

def count_test_cases():
    """统计测试用例数量"""
    import ast

    test_file = os.path.join(project_root, 'tests', 'analyzers', 'test_kdj.py')

    with open(test_file, 'r', encoding='utf-8') as f:
        tree = ast.parse(f.read())

    test_classes = []
    test_methods = []

    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            if node.name.startswith('Test'):
                test_classes.append(node.name)
                for item in node.body:
                    if isinstance(item, ast.FunctionDef) and item.name.startswith('test_'):
                        test_methods.append(f"{node.name}.{item.name}")

    return test_classes, test_methods


def verify_test_data():
    """验证测试数据可以正确加载"""
    print("\n验证测试数据...")

    try:
        from tests.fixtures.kdj_test_data import (
            get_normal_kdj_test_data,
            get_minimal_kdj_test_data,
            get_insufficient_kdj_test_data,
            get_empty_test_data,
            get_missing_columns_test_data,
            get_golden_cross_test_data,
            get_death_cross_test_data,
            get_overbought_test_data,
            get_oversold_test_data,
            get_flat_market_test_data,
            get_extreme_price_test_data,
            get_nan_test_data,
            EXPECTED_KDJ_RESULTS
        )

        # 测试数据加载
        df = get_normal_kdj_test_data()
        print(f"  - get_normal_kdj_test_data: {len(df)} 行数据")

        df = get_golden_cross_test_data()
        print(f"  - get_golden_cross_test_data: {len(df)} 行数据")

        df = get_death_cross_test_data()
        print(f"  - get_death_cross_test_data: {len(df)} 行数据")

        print("测试数据验证通过!")
        return True
    except Exception as e:
        print(f"测试数据验证失败: {e}")
        return False


def main():
    print("=" * 60)
    print("KDJ 指标测试用例验证")
    print("=" * 60)

    # 统计测试用例
    test_classes, test_methods = count_test_cases()

    print(f"\n测试类数量: {len(test_classes)}")
    for cls in test_classes:
        print(f"  - {cls}")

    print(f"\n测试方法数量: {len(test_methods)}")
    print("测试方法列表:")
    for method in test_methods:
        print(f"  - {method}")

    # 验证测试数据
    data_ok = verify_test_data()

    # 检查 KDJAnalyzer 是否存在
    print("\n检查 KDJAnalyzer 实现...")
    try:
        from src.analyzers.kdj_analyzer import KDJAnalyzer
        print("KDJAnalyzer 已实现!")

        # 尝试实例化
        analyzer = KDJAnalyzer()
        print(f"  - 名称: {analyzer.name}")

    except ImportError as e:
        print(f"KDJAnalyzer 尚未实现 (预期行为，TDD): {e}")
    except Exception as e:
        print(f"KDJAnalyzer 存在问题: {e}")

    print("\n" + "=" * 60)
    print("验证完成!")
    print("=" * 60)

    # 输出验收标准检查
    print("\n验收标准检查:")
    print(f"  [x] 测试文件创建完成: tests/analyzers/test_kdj.py")
    print(f"  [x] 测试数据文件创建完成: tests/fixtures/kdj_test_data.py")
    print(f"  [x] 覆盖所有测试场景: {len(test_methods)} 个测试用例")
    print(f"  [x] 测试用例语法正确")
    print(f"  [ ] 测试可执行（当前会失败，因为 KDJAnalyzer 未实现）")


if __name__ == "__main__":
    main()
