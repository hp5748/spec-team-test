"""
pytest 配置文件

定义共享的 fixtures 和配置
"""

import pytest
import pandas as pd
import numpy as np
import sys
import os

# 添加项目根目录到路径
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)


@pytest.fixture
def sample_stock_data():
    """基础测试股票数据 fixture"""
    from tests.fixtures.kdj_test_data import get_normal_kdj_test_data
    return get_normal_kdj_test_data()


@pytest.fixture
def kdj_analyzer():
    """KDJ 分析器 fixture"""
    from src.analyzers.kdj_analyzer import KDJAnalyzer
    return KDJAnalyzer()


@pytest.fixture
def minimal_data():
    """最小数据量 fixture"""
    from tests.fixtures.kdj_test_data import get_minimal_kdj_test_data
    return get_minimal_kdj_test_data()


@pytest.fixture
def insufficient_data():
    """数据不足 fixture"""
    from tests.fixtures.kdj_test_data import get_insufficient_kdj_test_data
    return get_insufficient_kdj_test_data()


@pytest.fixture
def golden_cross_data():
    """金叉测试数据 fixture"""
    from tests.fixtures.kdj_test_data import get_golden_cross_test_data
    return get_golden_cross_test_data()


@pytest.fixture
def death_cross_data():
    """死叉测试数据 fixture"""
    from tests.fixtures.kdj_test_data import get_death_cross_test_data
    return get_death_cross_test_data()


@pytest.fixture
def overbought_data():
    """超买测试数据 fixture"""
    from tests.fixtures.kdj_test_data import get_overbought_test_data
    return get_overbought_test_data()


@pytest.fixture
def oversold_data():
    """超卖测试数据 fixture"""
    from tests.fixtures.kdj_test_data import get_oversold_test_data
    return get_oversold_test_data()


# ============== Bollinger Bands Fixtures ==============

@pytest.fixture
def bollinger_simple_data():
    """布林带简单测试数据 fixture"""
    from tests.fixtures.bollinger_test_data import get_simple_test_data
    return get_simple_test_data()


@pytest.fixture
def bollinger_constant_data():
    """布林带恒定价格测试数据 fixture"""
    from tests.fixtures.bollinger_test_data import get_constant_price_data
    return get_constant_price_data(30)


@pytest.fixture
def bollinger_volatile_data():
    """布林带高波动测试数据 fixture"""
    from tests.fixtures.bollinger_test_data import get_volatile_data
    return get_volatile_data()


@pytest.fixture
def bollinger_insufficient_data():
    """布林带数据不足 fixture"""
    from tests.fixtures.bollinger_test_data import get_insufficient_data
    return get_insufficient_data()


@pytest.fixture
def bollinger_empty_data():
    """布林带空数据 fixture"""
    from tests.fixtures.bollinger_test_data import get_empty_data
    return get_empty_data()


@pytest.fixture
def bollinger_nan_data():
    """布林带 NaN 数据 fixture"""
    from tests.fixtures.bollinger_test_data import get_nan_data
    return get_nan_data()


@pytest.fixture
def bollinger_breakout_upper_data():
    """布林带上轨突破测试数据 fixture"""
    from tests.fixtures.bollinger_test_data import get_breakout_upper_data
    return get_breakout_upper_data()


@pytest.fixture
def bollinger_breakout_lower_data():
    """布林带下轨突破测试数据 fixture"""
    from tests.fixtures.bollinger_test_data import get_breakout_lower_data
    return get_breakout_lower_data()


@pytest.fixture
def bollinger_analyzer():
    """布林带分析器 fixture"""
    from src.analyzers.bollinger_analyzer import BollingerBandsAnalyzer
    return BollingerBandsAnalyzer()


# ============== Alert Fixtures ==============

@pytest.fixture
def rise_alert_config():
    """涨幅预警配置 fixture"""
    from tests.fixtures.alert_test_data import get_rise_alert_config
    return get_rise_alert_config()


@pytest.fixture
def fall_alert_config():
    """跌幅预警配置 fixture"""
    from tests.fixtures.alert_test_data import get_fall_alert_config
    return get_fall_alert_config()


@pytest.fixture
def above_alert_config():
    """价格突破预警配置 fixture"""
    from tests.fixtures.alert_test_data import get_above_alert_config
    return get_above_alert_config()


@pytest.fixture
def below_alert_config():
    """价格跌破预警配置 fixture"""
    from tests.fixtures.alert_test_data import get_below_alert_config
    return get_below_alert_config()


@pytest.fixture
def paused_alert_config():
    """暂停状态的预警配置 fixture"""
    from tests.fixtures.alert_test_data import get_paused_alert_config
    return get_paused_alert_config()


@pytest.fixture
def expired_alert_config():
    """已过期的预警配置 fixture"""
    from tests.fixtures.alert_test_data import get_expired_alert_config
    return get_expired_alert_config()


@pytest.fixture
def stock_quote_rising():
    """上涨股票行情数据 fixture"""
    from tests.fixtures.alert_test_data import get_stock_quote_rising
    return get_stock_quote_rising()


@pytest.fixture
def stock_quote_falling():
    """下跌股票行情数据 fixture"""
    from tests.fixtures.alert_test_data import get_stock_quote_falling
    return get_stock_quote_falling()


@pytest.fixture
def stock_quote_flat():
    """波动较小的股票行情数据 fixture"""
    from tests.fixtures.alert_test_data import get_stock_quote_flat
    return get_stock_quote_flat()


@pytest.fixture
def alert_history_record():
    """预警历史记录 fixture"""
    from tests.fixtures.alert_test_data import get_alert_history_record
    return get_alert_history_record()


@pytest.fixture
def multiple_alert_configs():
    """多个预警配置 fixture"""
    from tests.fixtures.alert_test_data import get_multiple_alert_configs
    return get_multiple_alert_configs()
