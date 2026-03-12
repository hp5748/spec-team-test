"""
KDJ 指标测试数据

提供用于测试 KDJ 指标计算的模拟股票数据。
数据设计原则：
1. 数据可重复使用
2. 覆盖各种测试场景
3. 包含已知的预期结果便于验证
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta


def generate_sample_stock_data(days: int = 30, seed: int = 42) -> pd.DataFrame:
    """
    生成模拟股票数据

    Args:
        days: 生成的天数
        seed: 随机种子，确保可重复性

    Returns:
        pd.DataFrame: 包含 date, open, high, low, close, volume 列的 DataFrame
    """
    np.random.seed(seed)

    # 基准日期
    start_date = datetime(2026, 1, 1)
    dates = [start_date + timedelta(days=i) for i in range(days)]

    # 生成价格数据 - 模拟一个温和上涨的股票
    base_price = 100.0
    prices = []
    for i in range(days):
        # 添加趋势和随机波动
        trend = i * 0.5  # 温和上涨趋势
        noise = np.random.normal(0, 2)  # 随机波动
        price = base_price + trend + noise
        prices.append(price)

    # 生成 OHLC 数据
    data = []
    for i, (date, close) in enumerate(zip(dates, prices)):
        # High 和 Low 在收盘价附近波动
        high_offset = abs(np.random.normal(1.5, 0.5))
        low_offset = abs(np.random.normal(1.5, 0.5))

        high = close + high_offset
        low = close - low_offset
        open_price = low + (high - low) * np.random.random()

        # 成交量
        volume = int(np.random.normal(1000000, 200000))

        data.append({
            'date': date,
            'open': round(open_price, 2),
            'high': round(high, 2),
            'low': round(low, 2),
            'close': round(close, 2),
            'volume': max(volume, 100000)  # 确保成交量为正
        })

    return pd.DataFrame(data)


def get_normal_kdj_test_data() -> pd.DataFrame:
    """
    获取正常 KDJ 测试数据

    包含足够的数据量用于标准 KDJ 计算（N=9）

    Returns:
        pd.DataFrame: 30 天的模拟股票数据
    """
    return generate_sample_stock_data(days=30, seed=42)


def get_minimal_kdj_test_data() -> pd.DataFrame:
    """
    获取最小数据量测试数据

    刚好满足 N=9 的最小计算需求

    Returns:
        pd.DataFrame: 9 天的模拟股票数据
    """
    return generate_sample_stock_data(days=9, seed=42)


def get_insufficient_kdj_test_data() -> pd.DataFrame:
    """
    获取数据不足的测试数据

    数据量少于 N=9，用于测试边界条件

    Returns:
        pd.DataFrame: 5 天的模拟股票数据
    """
    return generate_sample_stock_data(days=5, seed=42)


def get_empty_test_data() -> pd.DataFrame:
    """
    获取空数据测试用例

    Returns:
        pd.DataFrame: 空 DataFrame
    """
    return pd.DataFrame()


def get_missing_columns_test_data() -> pd.DataFrame:
    """
    获取缺少必要列的测试数据

    Returns:
        pd.DataFrame: 只包含 close 列的数据
    """
    return pd.DataFrame({
        'date': [datetime(2026, 1, 1)],
        'close': [100.0]
    })


def get_golden_cross_test_data() -> pd.DataFrame:
    """
    获取金叉信号测试数据

    构造一个 K 线从下方向上穿过 D 线的场景

    Returns:
        pd.DataFrame: 包含金叉信号的数据
    """
    np.random.seed(100)

    # 构造一个先下跌后上涨的场景
    # 前期下跌：K 值较低
    # 后期上涨：K 值上升穿过 D 值
    days = 20
    start_date = datetime(2026, 1, 1)
    dates = [start_date + timedelta(days=i) for i in range(days)]

    # 构造价格：先跌后涨
    data = []
    base_price = 100.0

    for i, date in enumerate(dates):
        if i < 10:
            # 下跌阶段
            trend = -i * 0.8
        else:
            # 上涨阶段
            trend = (i - 10) * 1.5

        close = base_price + trend + np.random.normal(0, 0.5)
        high = close + abs(np.random.normal(1.0, 0.3))
        low = close - abs(np.random.normal(1.0, 0.3))
        open_price = (high + low) / 2
        volume = int(np.random.normal(1000000, 100000))

        data.append({
            'date': date,
            'open': round(open_price, 2),
            'high': round(high, 2),
            'low': round(low, 2),
            'close': round(close, 2),
            'volume': max(volume, 100000)
        })

    return pd.DataFrame(data)


def get_death_cross_test_data() -> pd.DataFrame:
    """
    获取死叉信号测试数据

    构造一个 K 线从上方向下穿过 D 线的场景

    Returns:
        pd.DataFrame: 包含死叉信号的数据
    """
    np.random.seed(200)

    # 构造一个先上涨后下跌的场景
    # 前期上涨：K 值较高
    # 后期下跌：K 值下降穿过 D 值
    days = 20
    start_date = datetime(2026, 1, 1)
    dates = [start_date + timedelta(days=i) for i in range(days)]

    data = []
    base_price = 100.0

    for i, date in enumerate(dates):
        if i < 10:
            # 上涨阶段
            trend = i * 1.2
        else:
            # 下跌阶段
            trend = 12 - (i - 10) * 1.0

        close = base_price + trend + np.random.normal(0, 0.5)
        high = close + abs(np.random.normal(1.0, 0.3))
        low = close - abs(np.random.normal(1.0, 0.3))
        open_price = (high + low) / 2
        volume = int(np.random.normal(1000000, 100000))

        data.append({
            'date': date,
            'open': round(open_price, 2),
            'high': round(high, 2),
            'low': round(low, 2),
            'close': round(close, 2),
            'volume': max(volume, 100000)
        })

    return pd.DataFrame(data)


def get_overbought_test_data() -> pd.DataFrame:
    """
    获取超买区域测试数据

    构造 K、D 值 > 80 的场景（持续上涨）

    Returns:
        pd.DataFrame: K、D 值在超买区域的数据
    """
    np.random.seed(300)

    days = 15
    start_date = datetime(2026, 1, 1)
    dates = [start_date + timedelta(days=i) for i in range(days)]

    data = []
    base_price = 100.0

    for i, date in enumerate(dates):
        # 持续强势上涨
        trend = i * 2.0  # 强势上涨
        close = base_price + trend + np.random.normal(0, 0.3)
        high = close + abs(np.random.normal(0.5, 0.2))
        low = close - abs(np.random.normal(0.5, 0.2))
        open_price = low + (high - low) * 0.3  # 开盘价较低，表示强势
        volume = int(np.random.normal(1500000, 100000))

        data.append({
            'date': date,
            'open': round(open_price, 2),
            'high': round(high, 2),
            'low': round(low, 2),
            'close': round(close, 2),
            'volume': max(volume, 100000)
        })

    return pd.DataFrame(data)


def get_oversold_test_data() -> pd.DataFrame:
    """
    获取超卖区域测试数据

    构造 K、D 值 < 20 的场景（持续下跌）

    Returns:
        pd.DataFrame: K、D 值在超卖区域的数据
    """
    np.random.seed(400)

    days = 15
    start_date = datetime(2026, 1, 1)
    dates = [start_date + timedelta(days=i) for i in range(days)]

    data = []
    base_price = 100.0

    for i, date in enumerate(dates):
        # 持续强势下跌
        trend = -i * 2.0  # 强势下跌
        close = base_price + trend + np.random.normal(0, 0.3)
        high = close + abs(np.random.normal(0.5, 0.2))
        low = close - abs(np.random.normal(0.5, 0.2))
        open_price = high - (high - low) * 0.3  # 开盘价较高，表示弱势
        volume = int(np.random.normal(1500000, 100000))

        data.append({
            'date': date,
            'open': round(open_price, 2),
            'high': round(high, 2),
            'low': round(low, 2),
            'close': round(close, 2),
            'volume': max(volume, 100000)
        })

    return pd.DataFrame(data)


def get_flat_market_test_data() -> pd.DataFrame:
    """
    获取横盘震荡测试数据

    价格在一个区间内波动，用于测试震荡市场中的 KDJ 表现

    Returns:
        pd.DataFrame: 横盘震荡的数据
    """
    np.random.seed(500)

    days = 20
    start_date = datetime(2026, 1, 1)
    dates = [start_date + timedelta(days=i) for i in range(days)]

    data = []
    base_price = 100.0

    for i, date in enumerate(dates):
        # 横盘震荡
        close = base_price + np.random.normal(0, 1.5)
        high = close + abs(np.random.normal(1.0, 0.3))
        low = close - abs(np.random.normal(1.0, 0.3))
        open_price = (high + low) / 2
        volume = int(np.random.normal(1000000, 150000))

        data.append({
            'date': date,
            'open': round(open_price, 2),
            'high': round(high, 2),
            'low': round(low, 2),
            'close': round(close, 2),
            'volume': max(volume, 100000)
        })

    return pd.DataFrame(data)


def get_extreme_price_test_data() -> pd.DataFrame:
    """
    获取极端价格测试数据

    包含涨停/跌停等极端价格变化

    Returns:
        pd.DataFrame: 包含极端价格变化的数据
    """
    np.random.seed(600)

    days = 15
    start_date = datetime(2026, 1, 1)
    dates = [start_date + timedelta(days=i) for i in range(days)]

    data = []
    base_price = 100.0

    for i, date in enumerate(dates):
        if i == 5:
            # 模拟涨停（约10%涨幅）
            close = base_price * 1.1
            high = close
            low = base_price * 1.05
        elif i == 10:
            # 模拟跌停（约10%跌幅）
            close = base_price * 0.9
            high = base_price * 0.95
            low = close
        else:
            close = base_price + np.random.normal(0, 1)
            high = close + abs(np.random.normal(1.0, 0.3))
            low = close - abs(np.random.normal(1.0, 0.3))

        open_price = (high + low) / 2
        volume = int(np.random.normal(2000000, 300000))

        data.append({
            'date': date,
            'open': round(open_price, 2),
            'high': round(high, 2),
            'low': round(low, 2),
            'close': round(close, 2),
            'volume': max(volume, 100000)
        })

    return pd.DataFrame(data)


def get_nan_test_data() -> pd.DataFrame:
    """
    获取包含 NaN 值的测试数据

    用于测试数据中包含缺失值时的处理

    Returns:
        pd.DataFrame: 包含 NaN 值的数据
    """
    data = get_normal_kdj_test_data()

    # 在某些位置插入 NaN
    data.loc[5, 'high'] = np.nan
    data.loc[10, 'low'] = np.nan
    data.loc[15, 'close'] = np.nan

    return data


# 预期的 KDJ 计算结果（用于验证）
# 这些值是基于标准 KDJ 计算公式的预期结果
EXPECTED_KDJ_RESULTS = {
    'normal_data': {
        'description': '30 天正常数据的预期 KDJ 范围',
        'k_range': (0, 100),
        'd_range': (0, 100),
        'j_can_exceed_bounds': True,  # J 值可能超过 0-100 范围
    },
    'signal_types': {
        'golden_cross': 1,    # 金叉信号
        'death_cross': -1,    # 死叉信号
        'no_signal': 0,       # 无信号
    },
    'thresholds': {
        'overbought': 80,     # 超买阈值
        'oversold': 20,       # 超卖阈值
    },
    'default_params': {
        'n': 9,               # RSV 周期
        'm1': 3,              # K 平滑周期
        'm2': 3,              # D 平滑周期
    }
}
