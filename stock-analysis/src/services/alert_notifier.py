"""
预警通知器
发送系统内预警通知
"""
from typing import List, Optional, Dict, Any
from datetime import datetime
from dataclasses import dataclass, field

from ..models.alert_config import AlertConfig, AlertType
from ..models.alert_history import AlertHistory


@dataclass
class Notification:
    """通知数据结构"""
    id: int
    title: str
    content: str
    alert_type: str
    symbol: str
    threshold: float
    actual_value: float
    timestamp: datetime
    sent_at: datetime
    type: str = "alert"
    read: bool = False


class SystemNotifier:
    """
    系统通知器 - 在系统内显示预警通知

    负责管理预警通知的发送、历史记录和状态管理
    """

    def __init__(
        self,
        enabled: bool = True,
        max_history: int = 100,
        sound: bool = False,
        config: Optional[Dict[str, Any]] = None
    ):
        """
        初始化系统通知器

        Args:
            enabled: 是否启用通知
            max_history: 最大历史记录数
            sound: 是否启用声音
            config: 配置字典（可选）
        """
        if config:
            self._enabled = config.get('enabled', enabled)
            self._max_history = config.get('max_history', max_history)
            self._sound = config.get('sound', sound)
        else:
            self._enabled = enabled
            self._max_history = max_history
            self._sound = sound

        self._notifications: List[Notification] = []
        self._next_id = 1

    @property
    def enabled(self) -> bool:
        """获取启用状态"""
        return self._enabled

    @enabled.setter
    def enabled(self, value: bool):
        """设置启用状态"""
        self._enabled = value

    @property
    def max_history(self) -> int:
        """获取最大历史记录数"""
        return self._max_history

    @max_history.setter
    def max_history(self, value: int):
        """设置最大历史记录数"""
        self._max_history = value

    @property
    def sound(self) -> bool:
        """获取声音设置"""
        return self._sound

    @sound.setter
    def sound(self, value: bool):
        """设置声音"""
        self._sound = value

    def notify(
        self,
        alert_record: AlertHistory,
        title: Optional[str] = None
    ) -> bool:
        """
        发送通知

        Args:
            alert_record: 预警历史记录
            title: 自定义标题（可选）

        Returns:
            bool: 发送成功返回 True，否则返回 False
        """
        # 检查是否启用
        if not self._enabled:
            return False

        # 验证记录
        if alert_record is None:
            raise ValueError("预警记录不能为空")

        try:
            # 构建通知
            notification = self._build_notification(alert_record, title)

            # 发送通知
            if self._send(notification):
                # 添加到历史记录
                self._add_to_history(notification)
                return True
            else:
                return False

        except Exception:
            return False

    def send(self, alert: AlertConfig, history: AlertHistory, stock_name: str = "") -> bool:
        """
        发送通知（兼容接口）

        Args:
            alert: 预警配置
            history: 预警历史
            stock_name: 股票名称

        Returns:
            bool: 发送成功返回 True
        """
        if not self._enabled:
            return False

        try:
            title = self._format_title(alert, stock_name)
            notification = self._build_notification(history, title)
            if self._send(notification):
                self._add_to_history(notification)
                return True
            return False
        except Exception:
            return False

    def get_history(self) -> List[Dict[str, Any]]:
        """
        获取通知历史

        Returns:
            List[Dict]: 通知历史列表
        """
        return [
            {
                'id': n.id,
                'title': n.title,
                'content': n.content,
                'alert_type': n.alert_type,
                'symbol': n.symbol,
                'threshold': n.threshold,
                'actual_value': n.actual_value,
                'timestamp': n.timestamp,
                'sent_at': n.sent_at,
                'type': n.type,
                'read': n.read,
            }
            for n in self._notifications
        ]

    def get_last_notification(self) -> Optional[Dict[str, Any]]:
        """
        获取最后一条通知

        Returns:
            Optional[Dict]: 最后一条通知，如果没有则返回 None
        """
        if not self._notifications:
            return None

        last = self._notifications[-1]
        return {
            'id': last.id,
            'title': last.title,
            'content': last.content,
            'alert_type': last.alert_type,
            'symbol': last.symbol,
            'threshold': last.threshold,
            'actual_value': last.actual_value,
            'timestamp': last.timestamp,
            'sent_at': last.sent_at,
            'type': last.type,
            'read': last.read,
        }

    def clear_history(self) -> None:
        """清除历史记录"""
        self._notifications.clear()

    def _send(self, notification: Notification) -> bool:
        """
        实际发送通知的方法

        这是一个内部方法，可以被 mock 覆盖用于测试

        Args:
            notification: 通知对象

        Returns:
            bool: 发送成功返回 True
        """
        # 默认实现：总是返回成功
        # 实际实现可能调用系统通知 API
        return True

    def _build_notification(
        self,
        alert_record: AlertHistory,
        custom_title: Optional[str] = None
    ) -> Notification:
        """
        构建通知对象

        Args:
            alert_record: 预警历史记录
            custom_title: 自定义标题

        Returns:
            Notification: 通知对象
        """
        now = datetime.now()

        # 格式化标题
        if custom_title:
            title = custom_title
        else:
            title = self._format_title_from_history(alert_record)

        # 格式化内容
        content = self._format_content(alert_record)

        notification = Notification(
            id=self._next_id,
            title=title,
            content=content,
            alert_type=alert_record.alert_type.value if alert_record.alert_type else "unknown",
            symbol=alert_record.symbol,
            threshold=alert_record.threshold,
            actual_value=alert_record.actual_value,
            timestamp=alert_record.triggered_at or now,
            sent_at=now,
            type="alert",
            read=False,
        )

        self._next_id += 1
        return notification

    def _format_title_from_history(self, alert_record: AlertHistory) -> str:
        """从历史记录格式化标题"""
        type_names = {
            AlertType.RISE: "涨幅预警",
            AlertType.FALL: "跌幅预警",
            AlertType.ABOVE: "价格突破",
            AlertType.BELOW: "价格跌破",
            AlertType.VOLUME: "成交量异常",
            AlertType.CUSTOM: "自定义预警",
        }
        type_name = type_names.get(alert_record.alert_type, "预警")
        return f"{type_name}: {alert_record.symbol}"

    def _format_title(self, alert: AlertConfig, stock_name: str = "") -> str:
        """格式化标题"""
        type_names = {
            AlertType.RISE: "涨幅预警",
            AlertType.FALL: "跌幅预警",
            AlertType.ABOVE: "价格突破",
            AlertType.BELOW: "价格跌破",
            AlertType.VOLUME: "成交量异常",
            AlertType.CUSTOM: "自定义预警",
        }
        type_name = type_names.get(alert.alert_type, "预警")
        name_part = f" ({stock_name})" if stock_name else ""
        return f"{type_name}: {alert.symbol}{name_part}"

    def _format_content(self, alert_record: AlertHistory) -> str:
        """
        格式化通知内容

        Args:
            alert_record: 预警历史记录

        Returns:
            str: 格式化后的内容
        """
        alert_type = alert_record.alert_type
        threshold = alert_record.threshold
        actual_value = alert_record.actual_value
        price = alert_record.price_at_trigger
        trigger_time = alert_record.triggered_at

        lines = []

        # 根据预警类型格式化内容
        if alert_type == AlertType.RISE:
            lines.append(f"股票 {alert_record.symbol} 涨幅达到 {actual_value:.2f}%")
            lines.append(f"阈值: {threshold}%")
        elif alert_type == AlertType.FALL:
            lines.append(f"股票 {alert_record.symbol} 跌幅达到 {actual_value:.2f}%")
            lines.append(f"阈值: {threshold}%")
        elif alert_type == AlertType.ABOVE:
            price_str = f"{price:.2f}" if price else "N/A"
            lines.append(f"股票 {alert_record.symbol} 价格突破至 {price_str} 元")
            lines.append(f"目标价: {threshold} 元")
        elif alert_type == AlertType.BELOW:
            price_str = f"{price:.2f}" if price else "N/A"
            lines.append(f"股票 {alert_record.symbol} 价格跌破至 {price_str} 元")
            lines.append(f"目标价: {threshold} 元")
        else:
            lines.append(f"股票 {alert_record.symbol} 触发预警")
            lines.append(f"实际值: {actual_value}, 阈值: {threshold}")

        # 添加时间信息
        if trigger_time:
            time_str = trigger_time.strftime("%Y-%m-%d %H:%M")
            lines.append(f"触发时间: {time_str}")

        return "\n".join(lines)

    def _add_to_history(self, notification: Notification) -> None:
        """
        添加通知到历史记录

        如果超过最大历史记录数，会移除最旧的记录

        Args:
            notification: 通知对象
        """
        self._notifications.append(notification)

        # 检查是否超过最大历史记录数
        while len(self._notifications) > self._max_history:
            self._notifications.pop(0)
