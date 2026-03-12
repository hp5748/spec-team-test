"""
预警历史数据模型
定义预警触发记录的数据结构
"""
from dataclasses import dataclass
from datetime import datetime
from typing import Optional

from src.models.alert_config import AlertType


@dataclass
class AlertHistory:
    """
    预警历史记录数据模型

    用于记录每次预警触发的详细信息，包括触发时间、触发值等。

    Attributes:
        id: 记录唯一标识符，数据库自增主键
        config_id: 关联的预警配置 ID
        symbol: 股票代码
        alert_type: 预警类型
        threshold: 配置的阈值
        actual_value: 实际触发值（涨跌幅或价格等）
        price_at_trigger: 触发时的股票价格
        triggered_at: 触发时间
        notified: 是否已发送通知，0-未通知，1-已通知
        acknowledged: 是否已被用户确认，0-未确认，1-已确认
        acknowledged_at: 用户确认时间

    Example:
        >>> history = AlertHistory(
        ...     config_id=1,
        ...     symbol="600519",
        ...     alert_type=AlertType.RISE,
        ...     threshold=5.0,
        ...     actual_value=5.23,
        ...     price_at_trigger=1850.50
        ... )
    """
    id: Optional[int] = None
    config_id: int = 0
    symbol: str = ""
    alert_type: AlertType = AlertType.RISE
    threshold: float = 0.0
    actual_value: float = 0.0
    price_at_trigger: Optional[float] = None
    triggered_at: Optional[datetime] = None
    notified: int = 0
    acknowledged: int = 0
    acknowledged_at: Optional[datetime] = None

    def __post_init__(self):
        """初始化后处理"""
        # 如果传入的是字符串，转换为枚举类型
        if isinstance(self.alert_type, str):
            self.alert_type = AlertType(self.alert_type)

        # 设置默认触发时间
        if self.triggered_at is None:
            self.triggered_at = datetime.now()

    def mark_notified(self) -> None:
        """标记为已通知"""
        self.notified = 1

    def mark_acknowledged(self) -> None:
        """标记为已确认"""
        self.acknowledged = 1
        self.acknowledged_at = datetime.now()

    def is_notified(self) -> bool:
        """
        检查是否已通知

        Returns:
            bool: 已通知返回 True
        """
        return self.notified == 1

    def is_acknowledged(self) -> bool:
        """
        检查是否已确认

        Returns:
            bool: 已确认返回 True
        """
        return self.acknowledged == 1

    def get_exceed_amount(self) -> Optional[float]:
        """
        计算超出阈值的幅度

        根据不同的预警类型计算超出量:
        - 涨跌幅预警: 实际值 - 阈值
        - 价格突破预警: 触发价格 - 阈值
        - 价格跌破预警: 阈值 - 触发价格

        Returns:
            Optional[float]: 超出幅度，无法计算时返回 None
        """
        if self.alert_type in (AlertType.RISE, AlertType.FALL):
            return self.actual_value - self.threshold
        elif self.alert_type == AlertType.ABOVE and self.price_at_trigger:
            return self.price_at_trigger - self.threshold
        elif self.alert_type == AlertType.BELOW and self.price_at_trigger:
            return self.threshold - self.price_at_trigger
        return None

    def to_dict(self) -> dict:
        """
        将记录转换为字典格式

        Returns:
            dict: 包含所有记录信息的字典
        """
        return {
            "id": self.id,
            "config_id": self.config_id,
            "symbol": self.symbol,
            "alert_type": self.alert_type.value,
            "threshold": self.threshold,
            "actual_value": self.actual_value,
            "price_at_trigger": self.price_at_trigger,
            "triggered_at": self.triggered_at.isoformat() if self.triggered_at else None,
            "notified": self.notified,
            "acknowledged": self.acknowledged,
            "acknowledged_at": self.acknowledged_at.isoformat() if self.acknowledged_at else None,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "AlertHistory":
        """
        从字典创建记录实例

        Args:
            data: 包含记录信息的字典

        Returns:
            AlertHistory: 记录实例
        """
        # 处理枚举类型
        if "alert_type" in data and isinstance(data["alert_type"], str):
            data["alert_type"] = AlertType(data["alert_type"])

        # 处理时间类型
        if "triggered_at" in data and isinstance(data["triggered_at"], str):
            data["triggered_at"] = datetime.fromisoformat(data["triggered_at"])
        if "acknowledged_at" in data and isinstance(data["acknowledged_at"], str):
            data["acknowledged_at"] = datetime.fromisoformat(data["acknowledged_at"])

        return cls(**data)

    def get_summary(self) -> str:
        """
        获取预警摘要信息

        Returns:
            str: 预警触发的摘要文本
        """
        type_names = {
            AlertType.RISE: "涨幅预警",
            AlertType.FALL: "跌幅预警",
            AlertType.ABOVE: "价格突破",
            AlertType.BELOW: "价格跌破",
            AlertType.VOLUME: "成交量异常",
            AlertType.CUSTOM: "自定义预警",
        }
        type_name = type_names.get(self.alert_type, "未知预警")

        if self.alert_type in (AlertType.RISE, AlertType.FALL):
            return f"{type_name}: {self.symbol} 触发值 {self.actual_value:.2f}% (阈值 {self.threshold}%)"
        elif self.alert_type in (AlertType.ABOVE, AlertType.BELOW):
            price_str = f"{self.price_at_trigger:.2f}" if self.price_at_trigger else "N/A"
            return f"{type_name}: {self.symbol} 价格 {price_str} (阈值 {self.threshold})"
        else:
            return f"{type_name}: {self.symbol} 触发值 {self.actual_value}"
