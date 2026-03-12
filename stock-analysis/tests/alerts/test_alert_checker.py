"""
AlertChecker 预警检查器测试用例

测试场景覆盖：
1. AlertChecker 类基础测试
   - 初始化测试
   - 属性验证

2. 涨幅预警触发测试
   - 涨幅超过阈值触发
   - 涨幅未达阈值不触发
   - 刚好等于阈值触发

3. 跌幅预警触发测试
   - 跌幅超过阈值触发
   - 跌幅未达阈值不触发
   - 刚好等于阈值触发

4. 价格突破预警测试
   - 价格突破目标价触发
   - 价格未达目标价不触发

5. 价格跌破预警测试
   - 价格跌破目标价触发
   - 价格未达目标价不触发

6. 多预警同时触发测试

7. 冷却期测试
   - 冷却期内不重复触发
   - 冷却期过后可再次触发

8. 边界条件测试
   - 空数据检查
   - 无效配置检查
   - 数据缺失检查
   - 暂停状态配置
   - 过期配置
"""

import pytest
from datetime import datetime, timedelta
from unittest.mock import Mock, patch, MagicMock
import pandas as pd
import numpy as np

# 添加项目路径
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from tests.fixtures.alert_test_data import (
    get_rise_alert_config,
    get_fall_alert_config,
    get_above_alert_config,
    get_below_alert_config,
    get_paused_alert_config,
    get_expired_alert_config,
    get_multiple_alert_configs,
    get_stock_quote_rising,
    get_stock_quote_falling,
    get_stock_quote_flat,
    get_stock_quote_at_threshold,
    get_stock_quote_above_price,
    get_stock_quote_below_price,
    get_empty_stock_quote,
    get_invalid_stock_quote,
    get_stock_quote_with_nan,
    get_alert_history_record,
    get_recent_alert_history,
    get_old_alert_history,
    EXPECTED_RESULTS,
)

from src.models.alert_config import AlertConfig, AlertType, AlertStatus
from src.models.alert_history import AlertHistory


# ============== AlertChecker 类基础测试 ==============

class TestAlertCheckerBasic:
    """AlertChecker 基础功能测试"""

    def test_alert_checker_initialization(self):
        """测试 AlertChecker 初始化"""
        # TDD: 此测试期望 AlertChecker 类存在
        from src.services.alert_checker import AlertChecker

        checker = AlertChecker()
        assert checker is not None

    def test_alert_checker_with_config(self):
        """测试带配置初始化 AlertChecker"""
        from src.services.alert_checker import AlertChecker

        config = get_rise_alert_config()
        checker = AlertChecker(alert_config=config)
        assert checker.alert_config == config

    def test_alert_checker_has_check_method(self):
        """测试 AlertChecker 有 check 方法"""
        from src.services.alert_checker import AlertChecker

        checker = AlertChecker()
        assert hasattr(checker, 'check')

    def test_alert_checker_has_evaluate_method(self):
        """测试 AlertChecker 有 evaluate_condition 方法"""
        from src.services.alert_checker import AlertChecker

        checker = AlertChecker()
        assert hasattr(checker, 'evaluate_condition')


# ============== 涨幅预警触发测试 ==============

class TestRiseAlertTrigger:
    """涨幅预警触发测试"""

    @patch('src.services.alert_checker.AlertChecker._get_stock_quote')
    def test_rise_alert_triggers_when_exceeds_threshold(self, mock_get_quote):
        """测试涨幅超过阈值时触发预警"""
        from src.services.alert_checker import AlertChecker

        # 准备数据
        config = get_rise_alert_config(threshold=5.0)
        mock_get_quote.return_value = get_stock_quote_rising(rise_percent=5.5)

        checker = AlertChecker(alert_config=config)
        result = checker.check()

        assert result is not None
        assert result.triggered is True
        assert result.config_id == config.id
        assert result.actual_value == 5.5

    @patch('src.services.alert_checker.AlertChecker._get_stock_quote')
    def test_rise_alert_not_triggers_when_below_threshold(self, mock_get_quote):
        """测试涨幅未达阈值时不触发预警"""
        from src.services.alert_checker import AlertChecker

        # 准备数据
        config = get_rise_alert_config(threshold=5.0)
        mock_get_quote.return_value = get_stock_quote_flat(change_percent=3.0)

        checker = AlertChecker(alert_config=config)
        result = checker.check()

        assert result is None or result.triggered is False

    @patch('src.services.alert_checker.AlertChecker._get_stock_quote')
    def test_rise_alert_triggers_at_exact_threshold(self, mock_get_quote):
        """测试涨幅刚好等于阈值时触发预警"""
        from src.services.alert_checker import AlertChecker

        # 准备数据
        config = get_rise_alert_config(threshold=5.0)
        mock_get_quote.return_value = get_stock_quote_at_threshold(threshold=5.0)

        checker = AlertChecker(alert_config=config)
        result = checker.check()

        # 刚好等于阈值也应该触发
        assert result is not None
        assert result.triggered is True
        assert result.actual_value == 5.0

    @patch('src.services.alert_checker.AlertChecker._get_stock_quote')
    def test_rise_alert_with_negative_threshold(self, mock_get_quote):
        """测试涨幅预警阈值为负数的情况"""
        from src.services.alert_checker import AlertChecker

        # 涨幅预警阈值通常为正数，但测试边界情况
        config = get_rise_alert_config(threshold=-1.0)
        mock_get_quote.return_value = get_stock_quote_rising(rise_percent=0.5)

        checker = AlertChecker(alert_config=config)
        result = checker.check()

        # 负阈值时，任何正涨幅都应该触发
        assert result is not None
        assert result.triggered is True

    @patch('src.services.alert_checker.AlertChecker._get_stock_quote')
    def test_rise_alert_with_zero_threshold(self, mock_get_quote):
        """测试涨幅预警阈值为 0 的情况"""
        from src.services.alert_checker import AlertChecker

        config = get_rise_alert_config(threshold=0.0)
        mock_get_quote.return_value = get_stock_quote_flat(change_percent=0.01)

        checker = AlertChecker(alert_config=config)
        result = checker.check()

        # 零阈值时，任何正涨幅都应该触发
        assert result is not None
        assert result.triggered is True


# ============== 跌幅预警触发测试 ==============

class TestFallAlertTrigger:
    """跌幅预警触发测试"""

    @patch('src.services.alert_checker.AlertChecker._get_stock_quote')
    def test_fall_alert_triggers_when_exceeds_threshold(self, mock_get_quote):
        """测试跌幅超过阈值时触发预警"""
        from src.services.alert_checker import AlertChecker

        # 跌幅预警：当跌幅 <= 阈值时触发（阈值通常为负数）
        config = get_fall_alert_config(threshold=-5.0)
        mock_get_quote.return_value = get_stock_quote_falling(fall_percent=-5.5)

        checker = AlertChecker(alert_config=config)
        result = checker.check()

        assert result is not None
        assert result.triggered is True
        assert result.config_id == config.id
        assert result.actual_value == -5.5

    @patch('src.services.alert_checker.AlertChecker._get_stock_quote')
    def test_fall_alert_not_triggers_when_above_threshold(self, mock_get_quote):
        """测试跌幅未达阈值时不触发预警"""
        from src.services.alert_checker import AlertChecker

        config = get_fall_alert_config(threshold=-5.0)
        mock_get_quote.return_value = get_stock_quote_flat(change_percent=-3.0)

        checker = AlertChecker(alert_config=config)
        result = checker.check()

        assert result is None or result.triggered is False

    @patch('src.services.alert_checker.AlertChecker._get_stock_quote')
    def test_fall_alert_triggers_at_exact_threshold(self, mock_get_quote):
        """测试跌幅刚好等于阈值时触发预警"""
        from src.services.alert_checker import AlertChecker

        config = get_fall_alert_config(threshold=-5.0)
        mock_get_quote.return_value = get_stock_quote_falling(fall_percent=-5.0)

        checker = AlertChecker(alert_config=config)
        result = checker.check()

        assert result is not None
        assert result.triggered is True
        assert result.actual_value == -5.0

    @patch('src.services.alert_checker.AlertChecker._get_stock_quote')
    def test_fall_alert_with_positive_stock(self, mock_get_quote):
        """测试股票上涨时跌幅预警不触发"""
        from src.services.alert_checker import AlertChecker

        config = get_fall_alert_config(threshold=-5.0)
        mock_get_quote.return_value = get_stock_quote_rising(rise_percent=3.0)

        checker = AlertChecker(alert_config=config)
        result = checker.check()

        assert result is None or result.triggered is False


# ============== 价格突破预警测试 ==============

class TestAboveAlertTrigger:
    """价格突破预警测试"""

    @patch('src.services.alert_checker.AlertChecker._get_stock_quote')
    def test_above_alert_triggers_when_price_exceeds_threshold(self, mock_get_quote):
        """测试价格突破目标价时触发预警"""
        from src.services.alert_checker import AlertChecker

        config = get_above_alert_config(threshold=1800.0)
        mock_get_quote.return_value = get_stock_quote_above_price(price=1850.0)

        checker = AlertChecker(alert_config=config)
        result = checker.check()

        assert result is not None
        assert result.triggered is True
        assert result.price_at_trigger == 1850.0

    @patch('src.services.alert_checker.AlertChecker._get_stock_quote')
    def test_above_alert_not_triggers_when_price_below_threshold(self, mock_get_quote):
        """测试价格未达目标价时不触发预警"""
        from src.services.alert_checker import AlertChecker

        config = get_above_alert_config(threshold=1800.0)
        mock_get_quote.return_value = get_stock_quote_flat(change_percent=1.0)  # 价格约 1767.5

        checker = AlertChecker(alert_config=config)
        result = checker.check()

        assert result is None or result.triggered is False

    @patch('src.services.alert_checker.AlertChecker._get_stock_quote')
    def test_above_alert_triggers_at_exact_threshold(self, mock_get_quote):
        """测试价格刚好等于目标价时触发预警"""
        from src.services.alert_checker import AlertChecker

        config = get_above_alert_config(threshold=1800.0)
        mock_get_quote.return_value = get_stock_quote_above_price(price=1800.0)

        checker = AlertChecker(alert_config=config)
        result = checker.check()

        assert result is not None
        assert result.triggered is True


# ============== 价格跌破预警测试 ==============

class TestBelowAlertTrigger:
    """价格跌破预警测试"""

    @patch('src.services.alert_checker.AlertChecker._get_stock_quote')
    def test_below_alert_triggers_when_price_falls_below_threshold(self, mock_get_quote):
        """测试价格跌破目标价时触发预警"""
        from src.services.alert_checker import AlertChecker

        config = get_below_alert_config(threshold=1700.0)
        mock_get_quote.return_value = get_stock_quote_below_price(price=1650.0)

        checker = AlertChecker(alert_config=config)
        result = checker.check()

        assert result is not None
        assert result.triggered is True
        assert result.price_at_trigger == 1650.0

    @patch('src.services.alert_checker.AlertChecker._get_stock_quote')
    def test_below_alert_not_triggers_when_price_above_threshold(self, mock_get_quote):
        """测试价格未达目标价时不触发预警"""
        from src.services.alert_checker import AlertChecker

        config = get_below_alert_config(threshold=1700.0)
        mock_get_quote.return_value = get_stock_quote_flat(change_percent=-1.0)  # 价格约 1732.5

        checker = AlertChecker(alert_config=config)
        result = checker.check()

        assert result is None or result.triggered is False

    @patch('src.services.alert_checker.AlertChecker._get_stock_quote')
    def test_below_alert_triggers_at_exact_threshold(self, mock_get_quote):
        """测试价格刚好等于目标价时触发预警"""
        from src.services.alert_checker import AlertChecker

        config = get_below_alert_config(threshold=1700.0)
        mock_get_quote.return_value = get_stock_quote_below_price(price=1700.0)

        checker = AlertChecker(alert_config=config)
        result = checker.check()

        assert result is not None
        assert result.triggered is True


# ============== 多预警同时触发测试 ==============

class TestMultipleAlertsTrigger:
    """多预警同时触发测试"""

    @patch('src.services.alert_checker.AlertChecker._get_stock_quote')
    def test_multiple_alerts_can_trigger_simultaneously(self, mock_get_quote):
        """测试多个预警配置可以同时触发"""
        from src.services.alert_checker import AlertChecker

        configs = get_multiple_alert_configs()
        # 设置行情数据满足多个条件
        mock_get_quote.return_value = {
            "symbol": "600519",
            "name": "贵州茅台",
            "current_price": 1850.0,
            "change_percent": 5.7,  # 超过 3% 涨幅阈值
            "previous_close": 1750.0,
        }

        triggered_count = 0
        for config in configs:
            checker = AlertChecker(alert_config=config)
            result = checker.check()
            if result and result.triggered:
                triggered_count += 1

        # 至少应该有涨幅预警和价格突破预警触发
        assert triggered_count >= 2

    @patch('src.services.alert_checker.AlertChecker._get_stock_quote')
    def test_no_alerts_trigger_when_conditions_not_met(self, mock_get_quote):
        """测试条件不满足时所有预警都不触发"""
        from src.services.alert_checker import AlertChecker

        configs = get_multiple_alert_configs()
        # 设置行情数据不满足任何条件
        mock_get_quote.return_value = get_stock_quote_flat(change_percent=0.5)

        triggered_count = 0
        for config in configs:
            checker = AlertChecker(alert_config=config)
            result = checker.check()
            if result and result.triggered:
                triggered_count += 1

        assert triggered_count == 0


# ============== 冷却期测试 ==============

class TestCooldownPeriod:
    """冷却期测试"""

    @patch('src.services.alert_checker.AlertChecker._get_stock_quote')
    @patch('src.services.alert_checker.AlertChecker._get_last_trigger_time')
    def test_no_trigger_during_cooldown_period(self, mock_get_last_time, mock_get_quote):
        """测试冷却期内不重复触发"""
        from src.services.alert_checker import AlertChecker

        config = get_rise_alert_config(threshold=5.0)
        config.cooldown_period = 3600  # 1 小时

        # 设置最近 30 分钟前触发过
        mock_get_last_time.return_value = datetime.now() - timedelta(minutes=30)
        mock_get_quote.return_value = get_stock_quote_rising(rise_percent=5.5)

        checker = AlertChecker(alert_config=config)
        result = checker.check()

        # 冷却期内不应触发
        assert result is None or result.triggered is False

    @patch('src.services.alert_checker.AlertChecker._get_stock_quote')
    @patch('src.services.alert_checker.AlertChecker._get_last_trigger_time')
    def test_can_trigger_after_cooldown_period(self, mock_get_last_time, mock_get_quote):
        """测试冷却期过后可再次触发"""
        from src.services.alert_checker import AlertChecker

        config = get_rise_alert_config(threshold=5.0)
        config.cooldown_period = 3600  # 1 小时

        # 设置 2 小时前触发过（超过冷却期）
        mock_get_last_time.return_value = datetime.now() - timedelta(hours=2)
        mock_get_quote.return_value = get_stock_quote_rising(rise_percent=5.5)

        checker = AlertChecker(alert_config=config)
        result = checker.check()

        # 冷却期过后应该触发
        assert result is not None
        assert result.triggered is True

    @patch('src.services.alert_checker.AlertChecker._get_stock_quote')
    @patch('src.services.alert_checker.AlertChecker._get_last_trigger_time')
    def test_no_trigger_when_never_triggered_before(self, mock_get_last_time, mock_get_quote):
        """测试从未触发过的预警可以触发"""
        from src.services.alert_checker import AlertChecker

        config = get_rise_alert_config(threshold=5.0)
        config.cooldown_period = 3600

        # 设置从未触发过
        mock_get_last_time.return_value = None
        mock_get_quote.return_value = get_stock_quote_rising(rise_percent=5.5)

        checker = AlertChecker(alert_config=config)
        result = checker.check()

        assert result is not None
        assert result.triggered is True

    @patch('src.services.alert_checker.AlertChecker._get_stock_quote')
    @patch('src.services.alert_checker.AlertChecker._get_last_trigger_time')
    def test_custom_cooldown_period(self, mock_get_last_time, mock_get_quote):
        """测试自定义冷却期"""
        from src.services.alert_checker import AlertChecker

        config = get_rise_alert_config(threshold=5.0)
        config.cooldown_period = 1800  # 30 分钟

        # 设置 45 分钟前触发过（超过自定义冷却期）
        mock_get_last_time.return_value = datetime.now() - timedelta(minutes=45)
        mock_get_quote.return_value = get_stock_quote_rising(rise_percent=5.5)

        checker = AlertChecker(alert_config=config)
        result = checker.check()

        assert result is not None
        assert result.triggered is True


# ============== 边界条件测试 ==============

class TestBoundaryConditions:
    """边界条件测试"""

    @patch('src.services.alert_checker.AlertChecker._get_stock_quote')
    def test_empty_stock_data(self, mock_get_quote):
        """测试空股票数据"""
        from src.services.alert_checker import AlertChecker

        config = get_rise_alert_config()
        mock_get_quote.return_value = get_empty_stock_quote()

        checker = AlertChecker(alert_config=config)
        result = checker.check()

        # 空数据不应触发
        assert result is None or result.triggered is False

    @patch('src.services.alert_checker.AlertChecker._get_stock_quote')
    def test_invalid_stock_data(self, mock_get_quote):
        """测试无效股票数据"""
        from src.services.alert_checker import AlertChecker

        config = get_rise_alert_config()
        mock_get_quote.return_value = get_invalid_stock_quote()

        checker = AlertChecker(alert_config=config)
        result = checker.check()

        assert result is None or result.triggered is False

    @patch('src.services.alert_checker.AlertChecker._get_stock_quote')
    def test_nan_in_stock_data(self, mock_get_quote):
        """测试股票数据包含 NaN"""
        from src.services.alert_checker import AlertChecker

        config = get_rise_alert_config()
        mock_get_quote.return_value = get_stock_quote_with_nan()

        checker = AlertChecker(alert_config=config)
        result = checker.check()

        # NaN 数据不应触发，也不应崩溃
        assert result is None or result.triggered is False

    def test_paused_config_does_not_trigger(self):
        """测试暂停状态的配置不触发"""
        from src.services.alert_checker import AlertChecker

        config = get_paused_alert_config()

        checker = AlertChecker(alert_config=config)
        result = checker.check()

        # 暂停状态不应检查
        assert result is None or result.triggered is False

    def test_expired_config_does_not_trigger(self):
        """测试过期配置不触发"""
        from src.services.alert_checker import AlertChecker

        config = get_expired_alert_config()

        checker = AlertChecker(alert_config=config)
        result = checker.check()

        # 过期配置不应检查
        assert result is None or result.triggered is False

    def test_none_config_raises_error(self):
        """测试空配置抛出异常"""
        from src.services.alert_checker import AlertChecker

        checker = AlertChecker(alert_config=None)

        with pytest.raises(ValueError):
            checker.check()

    @patch('src.services.alert_checker.AlertChecker._get_stock_quote')
    def test_stock_data_fetch_failure(self, mock_get_quote):
        """测试股票数据获取失败"""
        from src.services.alert_checker import AlertChecker

        config = get_rise_alert_config()
        mock_get_quote.side_effect = Exception("网络错误")

        checker = AlertChecker(alert_config=config)
        result = checker.check()

        # 获取失败不应触发，也不应崩溃
        assert result is None or result.triggered is False

    @patch('src.services.alert_checker.AlertChecker._get_stock_quote')
    def test_very_large_threshold(self, mock_get_quote):
        """测试非常大的阈值"""
        from src.services.alert_checker import AlertChecker

        config = get_rise_alert_config(threshold=1000.0)  # 1000% 涨幅
        mock_get_quote.return_value = get_stock_quote_rising(rise_percent=10.0)

        checker = AlertChecker(alert_config=config)
        result = checker.check()

        # 正常涨幅不应触发超大阈值
        assert result is None or result.triggered is False

    @patch('src.services.alert_checker.AlertChecker._get_stock_quote')
    def test_very_small_threshold(self, mock_get_quote):
        """测试非常小的阈值"""
        from src.services.alert_checker import AlertChecker

        config = get_rise_alert_config(threshold=0.01)  # 0.01% 涨幅
        mock_get_quote.return_value = get_stock_quote_flat(change_percent=0.02)

        checker = AlertChecker(alert_config=config)
        result = checker.check()

        # 微小涨幅也应该触发
        assert result is not None
        assert result.triggered is True


# ============== evaluate_condition 方法测试 ==============

class TestEvaluateCondition:
    """evaluate_condition 方法测试"""

    def test_evaluate_rise_condition_true(self):
        """测试评估涨幅条件为真"""
        from src.services.alert_checker import AlertChecker

        checker = AlertChecker()
        config = get_rise_alert_config(threshold=5.0)
        quote = get_stock_quote_rising(rise_percent=5.5)

        result = checker.evaluate_condition(config, quote)

        assert result is True

    def test_evaluate_rise_condition_false(self):
        """测试评估涨幅条件为假"""
        from src.services.alert_checker import AlertChecker

        checker = AlertChecker()
        config = get_rise_alert_config(threshold=5.0)
        quote = get_stock_quote_flat(change_percent=3.0)

        result = checker.evaluate_condition(config, quote)

        assert result is False

    def test_evaluate_fall_condition_true(self):
        """测试评估跌幅条件为真"""
        from src.services.alert_checker import AlertChecker

        checker = AlertChecker()
        config = get_fall_alert_config(threshold=-5.0)
        quote = get_stock_quote_falling(fall_percent=-5.5)

        result = checker.evaluate_condition(config, quote)

        assert result is True

    def test_evaluate_above_condition_true(self):
        """测试评估价格突破条件为真"""
        from src.services.alert_checker import AlertChecker

        checker = AlertChecker()
        config = get_above_alert_config(threshold=1800.0)
        quote = get_stock_quote_above_price(price=1850.0)

        result = checker.evaluate_condition(config, quote)

        assert result is True

    def test_evaluate_below_condition_true(self):
        """测试评估价格跌破条件为真"""
        from src.services.alert_checker import AlertChecker

        checker = AlertChecker()
        config = get_below_alert_config(threshold=1700.0)
        quote = get_stock_quote_below_price(price=1650.0)

        result = checker.evaluate_condition(config, quote)

        assert result is True

    def test_evaluate_with_none_quote(self):
        """测试空行情数据评估"""
        from src.services.alert_checker import AlertChecker

        checker = AlertChecker()
        config = get_rise_alert_config()

        result = checker.evaluate_condition(config, None)

        assert result is False

    def test_evaluate_with_empty_quote(self):
        """测试空字典行情数据评估"""
        from src.services.alert_checker import AlertChecker

        checker = AlertChecker()
        config = get_rise_alert_config()

        result = checker.evaluate_condition(config, {})

        assert result is False


# ============== 预警记录生成测试 ==============

class TestAlertRecordGeneration:
    """预警记录生成测试"""

    @patch('src.services.alert_checker.AlertChecker._get_stock_quote')
    @patch('src.services.alert_checker.AlertChecker._get_last_trigger_time')
    def test_alert_record_contains_correct_info(self, mock_get_last_time, mock_get_quote):
        """测试预警记录包含正确信息"""
        from src.services.alert_checker import AlertChecker

        config = get_rise_alert_config(threshold=5.0, symbol="600519")
        mock_get_last_time.return_value = None
        mock_get_quote.return_value = get_stock_quote_rising(rise_percent=5.5)

        checker = AlertChecker(alert_config=config)
        result = checker.check()

        assert result is not None
        assert result.config_id == config.id
        assert result.symbol == "600519"
        assert result.alert_type == AlertType.RISE
        assert result.threshold == 5.0
        assert result.actual_value == 5.5
        assert result.triggered_at is not None

    @patch('src.services.alert_checker.AlertChecker._get_stock_quote')
    @patch('src.services.alert_checker.AlertChecker._get_last_trigger_time')
    def test_alert_record_with_price_info(self, mock_get_last_time, mock_get_quote):
        """测试预警记录包含价格信息"""
        from src.services.alert_checker import AlertChecker

        config = get_above_alert_config(threshold=1800.0)
        mock_get_last_time.return_value = None
        mock_get_quote.return_value = get_stock_quote_above_price(price=1850.0)

        checker = AlertChecker(alert_config=config)
        result = checker.check()

        assert result is not None
        assert result.price_at_trigger == 1850.0


# ============== 集成测试 ==============

class TestAlertCheckerIntegration:
    """AlertChecker 集成测试"""

    def test_alert_checker_interface_compatibility(self):
        """测试 AlertChecker 接口兼容性"""
        from src.services.alert_checker import AlertChecker

        checker = AlertChecker()

        # 应该有必要的属性和方法
        assert hasattr(checker, 'check')
        assert hasattr(checker, 'evaluate_condition')
        assert hasattr(checker, '_get_stock_quote')
        assert hasattr(checker, '_get_last_trigger_time')

    @patch('src.services.alert_checker.AlertChecker._get_stock_quote')
    @patch('src.services.alert_checker.AlertChecker._get_last_trigger_time')
    def test_full_workflow(self, mock_get_last_time, mock_get_quote):
        """测试完整工作流程"""
        from src.services.alert_checker import AlertChecker

        config = get_rise_alert_config(threshold=5.0)
        mock_get_last_time.return_value = None
        mock_get_quote.return_value = get_stock_quote_rising(rise_percent=6.0)

        checker = AlertChecker(alert_config=config)

        # 1. 检查预警
        result = checker.check()

        # 2. 验证结果
        assert result is not None
        assert result.triggered is True

        # 3. 验证记录内容
        assert result.symbol == config.symbol
        assert result.alert_type == config.alert_type
        assert result.threshold == config.threshold
