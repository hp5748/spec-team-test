"""
预警检查器
检查股票数据是否触发预警条件
"""
from typing import Optional, Dict, Any
from datetime import datetime, timedelta
import math

from ..models.alert_config import AlertConfig, AlertType, AlertStatus
from ..models.alert_history import AlertHistory


class AlertChecker:
    """
    预警检查器 - 检查股票数据是否触发预警

    支持的预警类型:
    - RISE: 涨幅预警，当涨幅 >= 阈值时触发
    - FALL: 跌幅预警，当跌幅 <= 阈值时触发
    - ABOVE: 价格突破预警，当价格 >= 阈值时触发
    - BELOW: 价格跌破预警，当价格 <= 阈值时触发
    """

    def __init__(self, alert_config: Optional[AlertConfig] = None):
        """
        初始化预警检查器

        Args:
            alert_config: 预警配置，可选
        """
        self._alert_config = alert_config
        self._last_trigger_time: Optional[datetime] = None

    @property
    def alert_config(self) -> Optional[AlertConfig]:
        """获取预警配置"""
        return self._alert_config

    @alert_config.setter
    def alert_config(self, config: Optional[AlertConfig]):
        """设置预警配置"""
        self._alert_config = config

    def check(self) -> Optional[AlertHistory]:
        """
        检查是否触发预警

        Returns:
            如果触发预警，返回 AlertHistory 对象（包含 triggered=True）；
            否则返回 None 或 triggered=False 的对象
        """
        # 验证配置
        if self._alert_config is None:
            raise ValueError("预警配置不能为空")

        config = self._alert_config

        # 检查配置状态
        if not self._is_config_active(config):
            return None

        # 获取股票行情
        try:
            quote = self._get_stock_quote(config.symbol)
        except Exception:
            return None

        # 检查行情数据有效性
        if not self._is_valid_quote(quote):
            return None

        # 检查冷却期
        if self._is_in_cooldown(config):
            return self._create_not_triggered_result(config, quote)

        # 评估条件
        if self.evaluate_condition(config, quote):
            # 触发预警
            return self._create_triggered_result(config, quote)
        else:
            return None

    def evaluate_condition(self, config: AlertConfig, quote: Optional[Dict[str, Any]]) -> bool:
        """
        评估是否满足预警条件

        Args:
            config: 预警配置
            quote: 股票行情数据

        Returns:
            bool: 是否满足条件
        """
        if quote is None or not quote:
            return False

        try:
            current_price = quote.get('current_price')
            change_percent = quote.get('change_percent')

            # 检查 NaN
            if current_price is not None and math.isnan(float(current_price)):
                return False
            if change_percent is not None and math.isnan(float(change_percent)):
                return False

            alert_type = config.alert_type
            threshold = config.threshold

            if alert_type == AlertType.RISE:
                # 涨幅预警: 涨幅 >= 阈值
                return change_percent is not None and change_percent >= threshold

            elif alert_type == AlertType.FALL:
                # 跌幅预警: 跌幅 <= 阈值（阈值通常为负数）
                return change_percent is not None and change_percent <= threshold

            elif alert_type == AlertType.ABOVE:
                # 价格突破: 价格 >= 阈值
                return current_price is not None and current_price >= threshold

            elif alert_type == AlertType.BELOW:
                # 价格跌破: 价格 <= 阈值
                return current_price is not None and current_price <= threshold

            elif alert_type == AlertType.VOLUME:
                # 成交量预警: 暂不支持
                return False

            else:
                return False

        except (TypeError, ValueError, KeyError):
            return False

    def _get_stock_quote(self, symbol: str) -> Dict[str, Any]:
        """
        获取股票行情数据

        这是一个抽象方法，应该被子类覆盖或通过 mock 注入

        Args:
            symbol: 股票代码

        Returns:
            Dict: 股票行情数据
        """
        # 默认返回空字典，实际使用时应该调用数据服务
        return {}

    def _get_last_trigger_time(self, config_id: int) -> Optional[datetime]:
        """
        获取上次触发时间

        这是一个抽象方法，应该被子类覆盖或通过 mock 注入

        Args:
            config_id: 配置ID

        Returns:
            Optional[datetime]: 上次触发时间，如果从未触发则返回 None
        """
        return self._last_trigger_time

    def _is_config_active(self, config: AlertConfig) -> bool:
        """检查配置是否处于激活状态"""
        if config.status != AlertStatus.ACTIVE:
            return False
        if config.expire_at and datetime.now() > config.expire_at:
            return False
        return True

    def _is_valid_quote(self, quote: Dict[str, Any]) -> bool:
        """检查行情数据是否有效"""
        if not quote:
            return False
        # 检查必要的字段
        if 'error' in quote:
            return False
        return True

    def _is_in_cooldown(self, config: AlertConfig) -> bool:
        """检查是否在冷却期内"""
        try:
            last_time = self._get_last_trigger_time(config.id)
            if last_time is None:
                return False

            cooldown_seconds = config.cooldown_period
            elapsed = (datetime.now() - last_time).total_seconds()

            return elapsed < cooldown_seconds
        except Exception:
            return False

    def _create_triggered_result(self, config: AlertConfig, quote: Dict[str, Any]) -> AlertHistory:
        """创建触发结果"""
        current_price = quote.get('current_price')
        change_percent = quote.get('change_percent')

        history = AlertHistory(
            config_id=config.id if config.id else 0,
            symbol=config.symbol,
            alert_type=config.alert_type,
            threshold=config.threshold,
            actual_value=change_percent if change_percent is not None else 0.0,
            price_at_trigger=current_price,
            triggered_at=datetime.now(),
            notified=0,
            acknowledged=0,
        )
        # 添加 triggered 属性标记
        history.triggered = True

        return history

    def _create_not_triggered_result(self, config: AlertConfig, quote: Dict[str, Any]) -> AlertHistory:
        """创建未触发结果"""
        current_price = quote.get('current_price')
        change_percent = quote.get('change_percent')

        history = AlertHistory(
            config_id=config.id if config.id else 0,
            symbol=config.symbol,
            alert_type=config.alert_type,
            threshold=config.threshold,
            actual_value=change_percent if change_percent is not None else 0.0,
            price_at_trigger=current_price,
            triggered_at=datetime.now(),
            notified=0,
            acknowledged=0,
        )
        # 添加 triggered 属性标记
        history.triggered = False

        return history
