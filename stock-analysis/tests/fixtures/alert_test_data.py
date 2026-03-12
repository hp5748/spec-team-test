"""
预警测试数据模块

提供预警触发测试所需的测试数据和 fixture
"""

from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
import math

# 添加项目路径
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from src.models.alert_config import AlertConfig, AlertType, AlertStatus
from src.models.alert_history import AlertHistory


# ============== 预警配置测试数据 ==============

def get_rise_alert_config(threshold: float = 5.0, symbol: str = "600519") -> AlertConfig:
    """
    获取涨幅预警配置

    Args:
        threshold: 涨幅阈值，默认 5%
        symbol: 股票代码，默认 600519（贵州茅台）

    Returns:
        AlertConfig: 涨幅预警配置
    """
    return AlertConfig(
        id=1,
        symbol=symbol,
        alert_type=AlertType.RISE,
        threshold=threshold,
        status=AlertStatus.ACTIVE,
        cooldown_period=3600,  # 1 小时冷却期
        note=f"涨幅超过 {threshold}% 预警"
    )


def get_fall_alert_config(threshold: float = -5.0, symbol: str = "600519") -> AlertConfig:
    """
    获取跌幅预警配置

    Args:
        threshold: 跌幅阈值，默认 -5%
        symbol: 股票代码

    Returns:
        AlertConfig: 跌幅预警配置
    """
    return AlertConfig(
        id=2,
        symbol=symbol,
        alert_type=AlertType.FALL,
        threshold=threshold,
        status=AlertStatus.ACTIVE,
        cooldown_period=3600,
        note=f"跌幅超过 {abs(threshold)}% 预警"
    )


def get_above_alert_config(threshold: float = 1800.0, symbol: str = "600519") -> AlertConfig:
    """
    获取价格突破预警配置

    Args:
        threshold: 目标价格，默认 1800 元
        symbol: 股票代码

    Returns:
        AlertConfig: 价格突破预警配置
    """
    return AlertConfig(
        id=3,
        symbol=symbol,
        alert_type=AlertType.ABOVE,
        threshold=threshold,
        status=AlertStatus.ACTIVE,
        cooldown_period=3600,
        note=f"价格突破 {threshold} 元预警"
    )


def get_below_alert_config(threshold: float = 1700.0, symbol: str = "600519") -> AlertConfig:
    """
    获取价格跌破预警配置

    Args:
        threshold: 目标价格，默认 1700 元
        symbol: 股票代码

    Returns:
        AlertConfig: 价格跌破预警配置
    """
    return AlertConfig(
        id=4,
        symbol=symbol,
        alert_type=AlertType.BELOW,
        threshold=threshold,
        status=AlertStatus.ACTIVE,
        cooldown_period=3600,
        note=f"价格跌破 {threshold} 元预警"
    )


def get_paused_alert_config(threshold: float = 5.0, symbol: str = "600519") -> AlertConfig:
    """
    获取暂停状态的预警配置

    Args:
        threshold: 涨幅阈值
        symbol: 股票代码

    Returns:
        AlertConfig: 暂停状态的预警配置
    """
    return AlertConfig(
        id=5,
        symbol=symbol,
        alert_type=AlertType.RISE,
        threshold=threshold,
        status=AlertStatus.PAUSED,
        cooldown_period=3600,
        note="暂停的预警配置"
    )


def get_expired_alert_config(threshold: float = 5.0, symbol: str = "600519") -> AlertConfig:
    """
    获取已过期的预警配置

    Args:
        threshold: 涨幅阈值
        symbol: 股票代码

    Returns:
        AlertConfig: 已过期的预警配置
    """
    return AlertConfig(
        id=6,
        symbol=symbol,
        alert_type=AlertType.RISE,
        threshold=threshold,
        status=AlertStatus.ACTIVE,
        expire_at=datetime.now() - timedelta(days=1),  # 昨天过期
        cooldown_period=3600,
        note="已过期的预警配置"
    )


def get_multiple_alert_configs() -> List[AlertConfig]:
    """
    获取多个预警配置（用于多预警同时触发测试）

    Returns:
        List[AlertConfig]: 预警配置列表
    """
    return [
        get_rise_alert_config(threshold=3.0),
        get_fall_alert_config(threshold=-3.0),
        get_above_alert_config(threshold=1750.0),
        get_below_alert_config(threshold=1700.0),
    ]


# ============== 股票数据模拟 ==============

def get_stock_quote_rising(symbol: str = "600519", rise_percent: float = 5.5) -> Dict[str, Any]:
    """
    获取上涨股票行情数据

    Args:
        symbol: 股票代码
        rise_percent: 涨幅百分比

    Returns:
        Dict: 股票行情数据
    """
    base_price = 1750.0
    current_price = base_price * (1 + rise_percent / 100)
    return {
        "symbol": symbol,
        "name": "贵州茅台",
        "current_price": current_price,
        "open_price": base_price,
        "high_price": current_price * 1.01,
        "low_price": base_price * 0.99,
        "previous_close": base_price,
        "change_percent": rise_percent,
        "change_amount": current_price - base_price,
        "volume": 1000000,
        "amount": current_price * 1000000,
        "time": datetime.now().strftime("%H:%M:%S"),
    }


def get_stock_quote_falling(symbol: str = "600519", fall_percent: float = -5.5) -> Dict[str, Any]:
    """
    获取下跌股票行情数据

    Args:
        symbol: 股票代码
        fall_percent: 跌幅百分比（负数）

    Returns:
        Dict: 股票行情数据
    """
    base_price = 1750.0
    current_price = base_price * (1 + fall_percent / 100)
    return {
        "symbol": symbol,
        "name": "贵州茅台",
        "current_price": current_price,
        "open_price": base_price,
        "high_price": base_price * 1.01,
        "low_price": current_price * 0.99,
        "previous_close": base_price,
        "change_percent": fall_percent,
        "change_amount": current_price - base_price,
        "volume": 1000000,
        "amount": current_price * 1000000,
        "time": datetime.now().strftime("%H:%M:%S"),
    }


def get_stock_quote_flat(symbol: str = "600519", change_percent: float = 0.5) -> Dict[str, Any]:
    """
    获取波动较小的股票行情数据

    Args:
        symbol: 股票代码
        change_percent: 涨跌幅百分比

    Returns:
        Dict: 股票行情数据
    """
    base_price = 1750.0
    current_price = base_price * (1 + change_percent / 100)
    return {
        "symbol": symbol,
        "name": "贵州茅台",
        "current_price": current_price,
        "open_price": base_price,
        "high_price": base_price * 1.01,
        "low_price": base_price * 0.99,
        "previous_close": base_price,
        "change_percent": change_percent,
        "change_amount": current_price - base_price,
        "volume": 1000000,
        "amount": current_price * 1000000,
        "time": datetime.now().strftime("%H:%M:%S"),
    }


def get_stock_quote_at_threshold(symbol: str = "600519", threshold: float = 5.0) -> Dict[str, Any]:
    """
    获取刚好达到阈值的股票行情数据

    Args:
        symbol: 股票代码
        threshold: 涨幅阈值

    Returns:
        Dict: 股票行情数据
    """
    return get_stock_quote_rising(symbol, threshold)


def get_stock_quote_above_price(symbol: str = "600519", price: float = 1850.0) -> Dict[str, Any]:
    """
    获取价格突破的股票行情数据

    Args:
        symbol: 股票代码
        price: 当前价格

    Returns:
        Dict: 股票行情数据
    """
    base_price = 1750.0
    rise_percent = (price - base_price) / base_price * 100
    return {
        "symbol": symbol,
        "name": "贵州茅台",
        "current_price": price,
        "open_price": base_price,
        "high_price": price * 1.01,
        "low_price": base_price * 0.99,
        "previous_close": base_price,
        "change_percent": rise_percent,
        "change_amount": price - base_price,
        "volume": 1000000,
        "amount": price * 1000000,
        "time": datetime.now().strftime("%H:%M:%S"),
    }


def get_stock_quote_below_price(symbol: str = "600519", price: float = 1650.0) -> Dict[str, Any]:
    """
    获取价格跌破的股票行情数据

    Args:
        symbol: 股票代码
        price: 当前价格

    Returns:
        Dict: 股票行情数据
    """
    base_price = 1750.0
    fall_percent = (price - base_price) / base_price * 100
    return {
        "symbol": symbol,
        "name": "贵州茅台",
        "current_price": price,
        "open_price": base_price,
        "high_price": base_price * 1.01,
        "low_price": price * 0.99,
        "previous_close": base_price,
        "change_percent": fall_percent,
        "change_amount": price - base_price,
        "volume": 1000000,
        "amount": price * 1000000,
        "time": datetime.now().strftime("%H:%M:%S"),
    }


def get_empty_stock_quote() -> Dict[str, Any]:
    """
    获取空股票行情数据（用于测试异常情况）

    Returns:
        Dict: 空字典
    """
    return {}


def get_invalid_stock_quote() -> Dict[str, Any]:
    """
    获取无效股票行情数据（用于测试异常情况）

    Returns:
        Dict: 包含无效值的字典
    """
    return {
        "symbol": "INVALID",
        "error": "股票代码不存在",
    }


def get_stock_quote_with_nan() -> Dict[str, Any]:
    """
    获取包含 NaN 值的股票行情数据

    Returns:
        Dict: 包含 NaN 值的字典
    """
    return {
        "symbol": "600519",
        "name": "贵州茅台",
        "current_price": float('nan'),
        "change_percent": float('nan'),
    }


# ============== 预警历史测试数据 ==============

def get_alert_history_record(
    config_id: int = 1,
    symbol: str = "600519",
    alert_type: AlertType = AlertType.RISE,
    threshold: float = 5.0,
    actual_value: float = 5.5,
    triggered_at: Optional[datetime] = None,
    price_at_trigger: Optional[float] = None
) -> AlertHistory:
    """
    获取预警历史记录

    Args:
        config_id: 配置 ID
        symbol: 股票代码
        alert_type: 预警类型
        threshold: 阈值
        actual_value: 实际触发值
        triggered_at: 触发时间

    Returns:
        AlertHistory: 预警历史记录
    """
    return AlertHistory(
        id=1,
        config_id=config_id,
        symbol=symbol,
        alert_type=alert_type,
        threshold=threshold,
        actual_value=actual_value,
        price_at_trigger=price_at_trigger if price_at_trigger is not None else (1750.0 * (1 + actual_value / 100) if alert_type in (AlertType.RISE, AlertType.FALL) else 1800.0),
        triggered_at=triggered_at or datetime.now(),
        notified=0,
        acknowledged=0,
    )


def get_recent_alert_history(minutes_ago: int = 30) -> AlertHistory:
    """
    获取最近触发的预警历史（在冷却期内）

    Args:
        minutes_ago: 几分钟前触发

    Returns:
        AlertHistory: 预警历史记录
    """
    triggered_at = datetime.now() - timedelta(minutes=minutes_ago)
    return get_alert_history_record(triggered_at=triggered_at)


def get_old_alert_history(hours_ago: int = 2) -> AlertHistory:
    """
    获取较早触发的预警历史（超过冷却期）

    Args:
        hours_ago: 几小时前触发

    Returns:
        AlertHistory: 预警历史记录
    """
    triggered_at = datetime.now() - timedelta(hours=hours_ago)
    return get_alert_history_record(triggered_at=triggered_at)


# ============== 预期结果常量 ==============

EXPECTED_RESULTS = {
    "rise_trigger": {
        "should_trigger": True,
        "reason": "涨幅 5.5% 超过阈值 5%",
    },
    "fall_trigger": {
        "should_trigger": True,
        "reason": "跌幅 -5.5% 低于阈值 -5%",
    },
    "no_trigger": {
        "should_trigger": False,
        "reason": "涨幅 0.5% 未达到阈值 5%",
    },
    "at_threshold": {
        "should_trigger": True,
        "reason": "刚好等于阈值，应触发",
    },
    "cooldown_active": {
        "should_trigger": False,
        "reason": "冷却期内，不应重复触发",
    },
    "cooldown_expired": {
        "should_trigger": True,
        "reason": "冷却期已过，可再次触发",
    },
}
