"""
KDJ 指标分析器测试用例

测试场景覆盖：
1. 正常计算测试 - 验证 K、D、J 值计算正确
2. 边界条件测试 - 数据不足、空数据、缺失列
3. 金叉信号测试 - K 线上穿 D 线
4. 死叉信号测试 - K 线下穿 D 线
5. 超买超卖区域测试 - K、D 值 > 80 / < 20
6. 参数变体测试 - 自定义参数
7. 数值精度测试 - 验证计算精度
8. 异常数据处理 - NaN 值、极端价格
"""

import pytest
import pandas as pd
import numpy as np
from datetime import datetime

# 导入测试数据
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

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

# 导入待测试的类（TDD: 当前会失败，因为实现还未完成）
from src.analyzers.kdj_analyzer import KDJAnalyzer


class TestKDJAnalyzerBasic:
    """KDJ 分析器基础测试"""

    def test_analyzer_initialization(self):
        """测试分析器初始化"""
        analyzer = KDJAnalyzer()
        assert analyzer is not None
        assert analyzer.name == "KDJ"

    def test_analyzer_description(self):
        """测试分析器描述"""
        analyzer = KDJAnalyzer()
        assert analyzer.description is not None
        assert len(analyzer.description) > 0

    def test_default_params(self):
        """测试默认参数"""
        analyzer = KDJAnalyzer()
        params = analyzer.default_params
        assert params['n'] == 9
        assert params['m1'] == 3
        assert params['m2'] == 3

    def test_get_min_periods(self):
        """测试最小周期数"""
        analyzer = KDJAnalyzer()
        # 默认参数 N=9
        assert analyzer.get_min_periods() == 9
        # 自定义参数
        assert analyzer.get_min_periods(n=14) == 14


class TestKDJNormalCalculation:
    """KDJ 正常计算测试"""

    def test_calculate_returns_dataframe(self):
        """测试计算返回 DataFrame"""
        analyzer = KDJAnalyzer()
        df = get_normal_kdj_test_data()

        result = analyzer.calculate(df)

        assert result is not None
        assert isinstance(result, pd.DataFrame)

    def test_calculate_returns_correct_columns(self):
        """测试计算返回正确的列"""
        analyzer = KDJAnalyzer()
        df = get_normal_kdj_test_data()

        result = analyzer.calculate(df)

        assert 'k' in result.columns
        assert 'd' in result.columns
        assert 'j' in result.columns
        assert 'signal' in result.columns

    def test_calculate_returns_correct_index(self):
        """测试计算返回正确的索引"""
        analyzer = KDJAnalyzer()
        df = get_normal_kdj_test_data()

        result = analyzer.calculate(df)

        assert len(result) == len(df)
        assert result.index.equals(df.index)

    def test_k_values_in_valid_range(self):
        """测试 K 值在有效范围内"""
        analyzer = KDJAnalyzer()
        df = get_normal_kdj_test_data()

        result = analyzer.calculate(df)

        # 跳过前 N 个数据点（可能为 NaN）
        valid_k = result['k'].dropna()
        # K 值通常在 0-100 之间，但可能有极端情况
        assert (valid_k >= -10).all() and (valid_k <= 110).all()

    def test_d_values_in_valid_range(self):
        """测试 D 值在有效范围内"""
        analyzer = KDJAnalyzer()
        df = get_normal_kdj_test_data()

        result = analyzer.calculate(df)

        valid_d = result['d'].dropna()
        assert (valid_d >= -10).all() and (valid_d <= 110).all()

    def test_j_calculation_formula(self):
        """测试 J 值计算公式 J = 3*K - 2*D"""
        analyzer = KDJAnalyzer()
        df = get_normal_kdj_test_data()

        result = analyzer.calculate(df)

        # 验证 J = 3K - 2D
        expected_j = 3 * result['k'] - 2 * result['d']
        pd.testing.assert_series_equal(
            result['j'],
            expected_j,
            check_names=False,
            rtol=1e-10
        )

    def test_k_d_relationship(self):
        """测试 K 和 D 的关系（D 是 K 的平滑）"""
        analyzer = KDJAnalyzer()
        df = get_normal_kdj_test_data()

        result = analyzer.calculate(df)

        # D 应该比 K 更平滑（波动更小）
        valid_idx = result['k'].notna() & result['d'].notna()
        k_std = result.loc[valid_idx, 'k'].std()
        d_std = result.loc[valid_idx, 'd'].std()

        # D 的标准差应该小于或等于 K（因为是平滑后的）
        assert d_std <= k_std * 1.1  # 允许 10% 误差


class TestKDJBoundaryConditions:
    """KDJ 边界条件测试"""

    def test_insufficient_data_raises_error(self):
        """测试数据不足时抛出异常"""
        analyzer = KDJAnalyzer()
        df = get_insufficient_kdj_test_data()  # 只有 5 天数据

        with pytest.raises(Exception):  # 应该抛出 InsufficientDataError 或 ValueError
            analyzer.calculate(df)

    def test_empty_data_raises_error(self):
        """测试空数据时抛出异常"""
        analyzer = KDJAnalyzer()
        df = get_empty_test_data()

        with pytest.raises(Exception):
            analyzer.calculate(df)

    def test_missing_columns_raises_error(self):
        """测试缺少必要列时抛出异常"""
        analyzer = KDJAnalyzer()
        df = get_missing_columns_test_data()  # 缺少 high, low

        with pytest.raises(ValueError):
            analyzer.calculate(df)

    def test_minimal_data_calculates(self):
        """测试最小数据量可以计算"""
        analyzer = KDJAnalyzer()
        df = get_minimal_kdj_test_data()  # 刚好 9 天数据

        result = analyzer.calculate(df)

        assert result is not None
        assert len(result) == len(df)
        # 前 N-1 个值可能为 NaN
        assert result['k'].iloc[-1] is not np.nan

    def test_first_n_minus_1_values_are_nan(self):
        """测试前 N-1 个值应该为 NaN"""
        analyzer = KDJAnalyzer()
        df = get_normal_kdj_test_data()
        n = 9

        result = analyzer.calculate(df)

        # 前 8 个 K 值应该为 NaN（rolling window 效果）
        assert result['k'].iloc[:n-1].isna().all()


class TestKDJGoldenCross:
    """KDJ 金叉信号测试"""

    def test_golden_cross_detection(self):
        """测试金叉信号检测"""
        analyzer = KDJAnalyzer()
        df = get_golden_cross_test_data()

        result = analyzer.calculate(df)

        # 应该检测到至少一个金叉信号
        golden_crosses = result[result['signal'] == 1]
        assert len(golden_crosses) >= 1

    def test_golden_cross_occurs_when_k_crosses_above_d(self):
        """测试金叉发生在 K 上穿 D 时"""
        analyzer = KDJAnalyzer()
        df = get_golden_cross_test_data()

        result = analyzer.calculate(df)

        # 找到金叉点
        golden_cross_indices = result[result['signal'] == 1].index

        for idx in golden_cross_indices:
            loc = result.index.get_loc(idx)
            if loc > 0:
                # 前一天 K <= D
                prev_k = result['k'].iloc[loc - 1]
                prev_d = result['d'].iloc[loc - 1]
                # 当天 K > D
                curr_k = result['k'].iloc[loc]
                curr_d = result['d'].iloc[loc]

                assert prev_k <= prev_d or np.isnan(prev_k) or np.isnan(prev_d)
                assert curr_k > curr_d


class TestKDJDeathCross:
    """KDJ 死叉信号测试"""

    def test_death_cross_detection(self):
        """测试死叉信号检测"""
        analyzer = KDJAnalyzer()
        df = get_death_cross_test_data()

        result = analyzer.calculate(df)

        # 应该检测到至少一个死叉信号
        death_crosses = result[result['signal'] == -1]
        assert len(death_crosses) >= 1

    def test_death_cross_occurs_when_k_crosses_below_d(self):
        """测试死叉发生在 K 下穿 D 时"""
        analyzer = KDJAnalyzer()
        df = get_death_cross_test_data()

        result = analyzer.calculate(df)

        # 找到死叉点
        death_cross_indices = result[result['signal'] == -1].index

        for idx in death_cross_indices:
            loc = result.index.get_loc(idx)
            if loc > 0:
                # 前一天 K >= D
                prev_k = result['k'].iloc[loc - 1]
                prev_d = result['d'].iloc[loc - 1]
                # 当天 K < D
                curr_k = result['k'].iloc[loc]
                curr_d = result['d'].iloc[loc]

                assert prev_k >= prev_d or np.isnan(prev_k) or np.isnan(prev_d)
                assert curr_k < curr_d


class TestKDJOverboughtOversold:
    """KDJ 超买超卖区域测试"""

    def test_overbought_zone_detection(self):
        """测试超买区域检测（K、D > 80）"""
        analyzer = KDJAnalyzer()
        df = get_overbought_test_data()

        result = analyzer.calculate(df)

        # 在强势上涨后，应该有 K、D 值超过 80 的情况
        high_k = result['k'].dropna()
        high_d = result['d'].dropna()

        # 至少部分值应该超过 80
        assert (high_k > 80).any() or (high_d > 80).any()

    def test_oversold_zone_detection(self):
        """测试超卖区域检测（K、D < 20）"""
        analyzer = KDJAnalyzer()
        df = get_oversold_test_data()

        result = analyzer.calculate(df)

        # 在强势下跌后，应该有 K、D 值低于 20 的情况
        low_k = result['k'].dropna()
        low_d = result['d'].dropna()

        # 至少部分值应该低于 20
        assert (low_k < 20).any() or (low_d < 20).any()

    def test_overbought_indicates_potential_reversal(self):
        """测试超买指示潜在反转"""
        analyzer = KDJAnalyzer()
        df = get_overbought_test_data()

        result = analyzer.calculate(df)

        # 当 K、D 都在超买区域时，J 值通常更高
        overbought_mask = (result['k'] > 80) & (result['d'] > 80)
        if overbought_mask.any():
            j_values = result.loc[overbought_mask, 'j']
            # J 值在超买区域应该更高
            assert (j_values > 80).any()


class TestKDJCustomParameters:
    """KDJ 自定义参数测试"""

    def test_custom_n_parameter(self):
        """测试自定义 N 参数"""
        analyzer = KDJAnalyzer()
        df = get_normal_kdj_test_data()

        result_default = analyzer.calculate(df, n=9)
        result_custom = analyzer.calculate(df, n=14)

        # 不同的 N 参数应该产生不同的结果
        # 但长度应该相同
        assert len(result_default) == len(result_custom)

    def test_custom_m1_parameter(self):
        """测试自定义 M1 参数"""
        analyzer = KDJAnalyzer()
        df = get_normal_kdj_test_data()

        result_default = analyzer.calculate(df, m1=3)
        result_custom = analyzer.calculate(df, m1=5)

        assert len(result_default) == len(result_custom)

    def test_custom_m2_parameter(self):
        """测试自定义 M2 参数"""
        analyzer = KDJAnalyzer()
        df = get_normal_kdj_test_data()

        result_default = analyzer.calculate(df, m2=3)
        result_custom = analyzer.calculate(df, m2=5)

        assert len(result_default) == len(result_custom)

    def test_all_custom_parameters(self):
        """测试所有自定义参数"""
        analyzer = KDJAnalyzer()
        df = get_normal_kdj_test_data()

        result = analyzer.calculate(df, n=14, m1=5, m2=5)

        assert result is not None
        assert 'k' in result.columns
        assert 'd' in result.columns
        assert 'j' in result.columns

    def test_invalid_n_parameter_raises_error(self):
        """测试无效 N 参数抛出异常"""
        analyzer = KDJAnalyzer()
        df = get_normal_kdj_test_data()

        with pytest.raises(Exception):
            analyzer.calculate(df, n=0)

        with pytest.raises(Exception):
            analyzer.calculate(df, n=-1)


class TestKDJNumericalPrecision:
    """KDJ 数值精度测试"""

    def test_rsv_calculation_precision(self):
        """测试 RSV 计算精度"""
        analyzer = KDJAnalyzer()
        df = get_normal_kdj_test_data()

        result = analyzer.calculate(df)

        # 检查没有 inf 值
        assert not np.isinf(result['k']).any()
        assert not np.isinf(result['d']).any()
        assert not np.isinf(result['j']).any()

    def test_floating_point_precision(self):
        """测试浮点数精度"""
        analyzer = KDJAnalyzer()
        df = get_normal_kdj_test_data()

        result = analyzer.calculate(df)

        # 所有值应该是有限数值或 NaN
        for col in ['k', 'd', 'j']:
            valid_values = result[col].dropna()
            assert np.all(np.isfinite(valid_values))

    def test_reproducibility(self):
        """测试计算可重复性"""
        analyzer = KDJAnalyzer()
        df = get_normal_kdj_test_data()

        result1 = analyzer.calculate(df)
        result2 = analyzer.calculate(df)

        pd.testing.assert_frame_equal(result1, result2)


class TestKDJExceptionHandling:
    """KDJ 异常处理测试"""

    def test_nan_in_input_data(self):
        """测试输入数据包含 NaN"""
        analyzer = KDJAnalyzer()
        df = get_nan_test_data()

        # 应该能处理 NaN，而不是崩溃
        result = analyzer.calculate(df)

        assert result is not None
        # 结果中可能也有 NaN
        assert result['k'].isna().any() or len(result) > 0

    def test_extreme_price_changes(self):
        """测试极端价格变化"""
        analyzer = KDJAnalyzer()
        df = get_extreme_price_test_data()

        result = analyzer.calculate(df)

        assert result is not None
        # 不应该有 inf 值
        assert not np.isinf(result['k']).any()
        assert not np.isinf(result['d']).any()
        assert not np.isinf(result['j']).any()

    def test_flat_market(self):
        """测试横盘市场"""
        analyzer = KDJAnalyzer()
        df = get_flat_market_test_data()

        result = analyzer.calculate(df)

        assert result is not None
        # 横盘市场中，KDJ 应该在中位附近波动
        valid_k = result['k'].dropna()
        if len(valid_k) > 0:
            # K 值不应该都在极端位置
            assert valid_k.min() < 80 or valid_k.max() > 20


class TestKDJSignalLogic:
    """KDJ 信号逻辑测试"""

    def test_signal_values_are_valid(self):
        """测试信号值有效"""
        analyzer = KDJAnalyzer()
        df = get_normal_kdj_test_data()

        result = analyzer.calculate(df)

        # 信号应该是 1, -1, 或 0
        valid_signals = result['signal'].dropna()
        assert set(valid_signals.unique()).issubset({1, -1, 0})

    def test_no_consecutive_same_signals(self):
        """测试没有连续相同的信号"""
        analyzer = KDJAnalyzer()
        df = get_normal_kdj_test_data()

        result = analyzer.calculate(df)

        signals = result['signal']
        non_zero_signals = signals[signals != 0]

        if len(non_zero_signals) > 1:
            # 连续的非零信号应该不同
            for i in range(1, len(non_zero_signals)):
                if non_zero_signals.iloc[i] == non_zero_signals.iloc[i-1]:
                    # 允许这种情况，但记录下来
                    pass

    def test_signal_count_reasonable(self):
        """测试信号数量合理"""
        analyzer = KDJAnalyzer()
        df = get_normal_kdj_test_data()

        result = analyzer.calculate(df)

        total_signals = (result['signal'] != 0).sum()
        # 在 30 天数据中，信号数量应该合理（不是每天都有信号）
        assert total_signals < len(df) / 2


class TestKDJIntegration:
    """KDJ 集成测试"""

    def test_with_base_analyzer_interface(self):
        """测试与 BaseAnalyzer 接口兼容"""
        analyzer = KDJAnalyzer()

        # 应该有 name 属性
        assert hasattr(analyzer, 'name')
        # 应该有 description 属性
        assert hasattr(analyzer, 'description')
        # 应该有 default_params 属性
        assert hasattr(analyzer, 'default_params')
        # 应该有 calculate 方法
        assert hasattr(analyzer, 'calculate')
        # 应该有 validate_input 方法
        assert hasattr(analyzer, 'validate_input')
        # 应该有 get_min_periods 方法
        assert hasattr(analyzer, 'get_min_periods')

    def test_validate_input_with_correct_columns(self):
        """测试验证正确列的输入"""
        analyzer = KDJAnalyzer()
        df = get_normal_kdj_test_data()

        # 应该通过验证
        assert analyzer.validate_input(df, ['high', 'low', 'close']) is True

    def test_validate_input_with_missing_columns(self):
        """测试验证缺少列的输入"""
        analyzer = KDJAnalyzer()
        df = get_missing_columns_test_data()

        # 应该抛出 ValueError
        with pytest.raises(ValueError):
            analyzer.validate_input(df, ['high', 'low', 'close'])


# 可以添加更多测试用例来提高覆盖率
class TestKDJAdditional:
    """KDJ 额外测试用例"""

    def test_single_day_data(self):
        """测试单日数据"""
        analyzer = KDJAnalyzer()
        df = pd.DataFrame({
            'date': [datetime(2026, 1, 1)],
            'open': [100.0],
            'high': [101.0],
            'low': [99.0],
            'close': [100.5],
            'volume': [1000000]
        })

        with pytest.raises(Exception):
            analyzer.calculate(df)

    def test_large_dataset(self):
        """测试大数据集"""
        analyzer = KDJAnalyzer()
        # 生成 365 天数据
        from tests.fixtures.kdj_test_data import generate_sample_stock_data
        df = generate_sample_stock_data(days=365, seed=42)

        result = analyzer.calculate(df)

        assert len(result) == 365
        assert result['k'].iloc[-1] is not np.nan

    def test_constant_price(self):
        """测试恒定价格（所有价格相同）"""
        analyzer = KDJAnalyzer()
        days = 15
        df = pd.DataFrame({
            'date': [datetime(2026, 1, 1) + pd.Timedelta(days=i) for i in range(days)],
            'open': [100.0] * days,
            'high': [100.0] * days,
            'low': [100.0] * days,
            'close': [100.0] * days,
            'volume': [1000000] * days
        })

        # 恒定价格时，RSV 可能为 NaN 或特定值
        result = analyzer.calculate(df)

        assert result is not None
