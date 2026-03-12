"""
预警配置数据模型
定义预警配置相关的数据结构和枚举类型
"""
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional


class AlertType(Enum):
    """
    预警类型枚举

    定义了系统支持的预警类型:
    - RISE: 涨幅预警，当股票涨幅超过阈值时触发
    - FALL: 跌幅预警，当股票跌幅超过阈值时触发（阈值为负数）
    - ABOVE: 价格突破预警，当股价突破目标价格时触发
    - BELOW: 价格跌破预警，当股价跌破目标价格时触发
    - VOLUME: 成交量异常预警，当成交量超过均量倍数时触发
    - CUSTOM: 自定义预警，预留扩展类型
    """
    RISE = "rise"           # 涨幅预警
    FALL = "fall"           # 跌幅预警
    ABOVE = "above"         # 价格突破
    BELOW = "below"         # 价格跌破
    VOLUME = "volume"       # 成交量异常
    CUSTOM = "custom"       # 自定义预警


class AlertStatus(Enum):
    """
    预警状态枚举

    定义了预警配置的生命周期状态:
    - ACTIVE: 激活状态，正常监控中
    - PAUSED: 暂停状态，临时停止监控
    - TRIGGERED: 已触发状态，预警已被触发
    - EXPIRED: 过期状态，预警已超过有效期
    """
    ACTIVE = "active"       # 激活中
    PAUSED = "paused"       # 已暂停
    TRIGGERED = "triggered" # 已触发
    EXPIRED = "expired"     # 已过期


@dataclass
class AlertConfig:
    """
    预警配置数据模型

    用于存储预警配置信息，包括监控的股票、预警类型、阈值等。

    Attributes:
        id: 配置唯一标识符，数据库自增主键
        symbol: 股票代码，如 '000001'、'600519'
        alert_type: 预警类型，参见 AlertType 枚举
        threshold: 触发阈值，含义随预警类型不同而变化
        status: 预警状态，默认为激活状态
        check_frequency: 检查频率（秒），默认 60 秒检查一次
        cooldown_period: 冷却期（秒），防止重复触发，默认 3600 秒
        expire_at: 过期时间，超过此时间后预警自动失效
        note: 用户备注信息
        created_at: 创建时间
        updated_at: 更新时间

    Example:
        >>> config = AlertConfig(
        ...     symbol="600519",
        ...     alert_type=AlertType.RISE,
        ...     threshold=5.0,
        ...     note="茅台涨幅超5%提醒"
        ... )
    """
    id: Optional[int] = None
    symbol: str = ""
    alert_type: AlertType = AlertType.RISE
    threshold: float = 0.0
    status: AlertStatus = AlertStatus.ACTIVE
    check_frequency: int = 60
    cooldown_period: int = 3600
    expire_at: Optional[datetime] = None
    note: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    def __post_init__(self):
        """初始化后处理"""
        # 如果传入的是字符串，转换为枚举类型
        if isinstance(self.alert_type, str):
            self.alert_type = AlertType(self.alert_type)
        if isinstance(self.status, str):
            self.status = AlertStatus(self.status)

        # 设置默认时间
        if self.created_at is None:
            self.created_at = datetime.now()
        if self.updated_at is None:
            self.updated_at = datetime.now()

    def is_active(self) -> bool:
        """
        检查预警配置是否处于激活状态

        Returns:
            bool: 如果配置激活且未过期返回 True，否则返回 False
        """
        if self.status != AlertStatus.ACTIVE:
            return False
        if self.expire_at and datetime.now() > self.expire_at:
            return False
        return True

    def to_dict(self) -> dict:
        """
        将配置转换为字典格式

        Returns:
            dict: 包含所有配置信息的字典
        """
        return {
            "id": self.id,
            "symbol": self.symbol,
            "alert_type": self.alert_type.value,
            "threshold": self.threshold,
            "status": self.status.value,
            "check_frequency": self.check_frequency,
            "cooldown_period": self.cooldown_period,
            "expire_at": self.expire_at.isoformat() if self.expire_at else None,
            "note": self.note,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "AlertConfig":
        """
        从字典创建配置实例

        Args:
            data: 包含配置信息的字典

        Returns:
            AlertConfig: 配置实例
        """
        # 处理枚举类型
        if "alert_type" in data and isinstance(data["alert_type"], str):
            data["alert_type"] = AlertType(data["alert_type"])
        if "status" in data and isinstance(data["status"], str):
            data["status"] = AlertStatus(data["status"])

        # 处理时间类型
        if "expire_at" in data and isinstance(data["expire_at"], str):
            data["expire_at"] = datetime.fromisoformat(data["expire_at"])
        if "created_at" in data and isinstance(data["created_at"], str):
            data["created_at"] = datetime.fromisoformat(data["created_at"])
        if "updated_at" in data and isinstance(data["updated_at"], str):
            data["updated_at"] = datetime.fromisoformat(data["updated_at"])

        return cls(**data)

    def get_trigger_description(self) -> str:
        """
        获取触发条件的描述文本

        Returns:
            str: 触发条件的中文描述
        """
        descriptions = {
            AlertType.RISE: f"涨幅 >= {self.threshold}%",
            AlertType.FALL: f"跌幅 <= {self.threshold}%",
            AlertType.ABOVE: f"价格 >= {self.threshold}元",
            AlertType.BELOW: f"价格 <= {self.threshold}元",
            AlertType.VOLUME: f"成交量 >= 均量 * {self.threshold}倍",
            AlertType.CUSTOM: "自定义条件",
        }
        return descriptions.get(self.alert_type, "未知条件")
