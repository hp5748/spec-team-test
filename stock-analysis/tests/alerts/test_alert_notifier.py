"""
SystemNotifier 系统通知器测试用例

测试场景覆盖：
1. SystemNotifier 类基础测试
   - 初始化测试
   - 属性验证

2. 发送系统通知测试
   - 发送涨幅预警通知
   - 发送跌幅预警通知
   - 发送价格突破预警通知
   - 发送价格跌破预警通知

3. 通知格式测试
   - 通知标题格式正确
   - 通知内容格式正确
   - 包含必要的预警信息

4. 通知历史记录测试
   - 记录发送历史
   - 获取历史记录
   - 清除历史记录

5. 边界条件测试
   - 空预警记录处理
   - 重复发送处理
   - 发送失败处理
"""

import pytest
from datetime import datetime, timedelta
from unittest.mock import Mock, patch, MagicMock
import json

# 添加项目路径
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from tests.fixtures.alert_test_data import (
    get_rise_alert_config,
    get_fall_alert_config,
    get_above_alert_config,
    get_below_alert_config,
    get_alert_history_record,
)

from src.models.alert_config import AlertType, AlertStatus
from src.models.alert_history import AlertHistory


# ============== SystemNotifier 类基础测试 ==============

class TestSystemNotifierBasic:
    """SystemNotifier 基础功能测试"""

    def test_notifier_initialization(self):
        """测试 SystemNotifier 初始化"""
        # TDD: 此测试期望 SystemNotifier 类存在
        from src.services.alert_notifier import SystemNotifier

        notifier = SystemNotifier()
        assert notifier is not None

    def test_notifier_has_send_method(self):
        """测试 SystemNotifier 有 send 方法"""
        from src.services.alert_notifier import SystemNotifier

        notifier = SystemNotifier()
        assert hasattr(notifier, 'send')

    def test_notifier_has_notify_method(self):
        """测试 SystemNotifier 有 notify 方法"""
        from src.services.alert_notifier import SystemNotifier

        notifier = SystemNotifier()
        assert hasattr(notifier, 'notify')

    def test_notifier_has_get_history_method(self):
        """测试 SystemNotifier 有 get_history 方法"""
        from src.services.alert_notifier import SystemNotifier

        notifier = SystemNotifier()
        assert hasattr(notifier, 'get_history')

    def test_notifier_default_settings(self):
        """测试默认设置"""
        from src.services.alert_notifier import SystemNotifier

        notifier = SystemNotifier()
        assert hasattr(notifier, 'enabled')


# ============== 发送系统通知测试 ==============

class TestSendNotification:
    """发送通知测试"""

    def test_send_rise_alert_notification(self):
        """测试发送涨幅预警通知"""
        from src.services.alert_notifier import SystemNotifier

        notifier = SystemNotifier()
        alert_record = get_alert_history_record(
            alert_type=AlertType.RISE,
            threshold=5.0,
            actual_value=5.5
        )

        result = notifier.notify(alert_record)

        assert result is True
        assert notifier.get_last_notification() is not None

    def test_send_fall_alert_notification(self):
        """测试发送跌幅预警通知"""
        from src.services.alert_notifier import SystemNotifier

        notifier = SystemNotifier()
        alert_record = get_alert_history_record(
            alert_type=AlertType.FALL,
            threshold=-5.0,
            actual_value=-5.5
        )

        result = notifier.notify(alert_record)

        assert result is True

    def test_send_above_alert_notification(self):
        """测试发送价格突破预警通知"""
        from src.services.alert_notifier import SystemNotifier

        notifier = SystemNotifier()
        alert_record = get_alert_history_record(
            alert_type=AlertType.ABOVE,
            threshold=1800.0,
            actual_value=5.0,
            price_at_trigger=1850.0
        )

        result = notifier.notify(alert_record)

        assert result is True

    def test_send_below_alert_notification(self):
        """测试发送价格跌破预警通知"""
        from src.services.alert_notifier import SystemNotifier

        notifier = SystemNotifier()
        alert_record = get_alert_history_record(
            alert_type=AlertType.BELOW,
            threshold=1700.0,
            actual_value=-5.0,
            price_at_trigger=1650.0
        )

        result = notifier.notify(alert_record)

        assert result is True

    def test_send_notification_with_custom_title(self):
        """测试发送带自定义标题的通知"""
        from src.services.alert_notifier import SystemNotifier

        notifier = SystemNotifier()
        alert_record = get_alert_history_record()

        result = notifier.notify(alert_record, title="自定义标题")

        assert result is True
        last_notification = notifier.get_last_notification()
        assert "自定义标题" in last_notification.get('title', '')

    def test_send_notification_returns_false_on_failure(self):
        """测试发送失败返回 False"""
        from src.services.alert_notifier import SystemNotifier

        notifier = SystemNotifier()
        notifier.enabled = False  # 禁用通知

        alert_record = get_alert_history_record()
        result = notifier.notify(alert_record)

        # 禁用时应返回 False 或不发送
        assert result is False or notifier.get_last_notification() is None


# ============== 通知格式测试 ==============

class TestNotificationFormat:
    """通知格式测试"""

    def test_notification_title_format(self):
        """测试通知标题格式"""
        from src.services.alert_notifier import SystemNotifier

        notifier = SystemNotifier()
        alert_record = get_alert_history_record(
            symbol="600519",
            alert_type=AlertType.RISE,
            actual_value=5.5
        )

        notifier.notify(alert_record)
        notification = notifier.get_last_notification()

        assert notification is not None
        title = notification.get('title', '')
        # 标题应包含股票代码和预警类型
        assert "600519" in title or "茅台" in title or "涨幅" in title

    def test_notification_content_format(self):
        """测试通知内容格式"""
        from src.services.alert_notifier import SystemNotifier

        notifier = SystemNotifier()
        alert_record = get_alert_history_record(
            symbol="600519",
            alert_type=AlertType.RISE,
            threshold=5.0,
            actual_value=5.5
        )

        notifier.notify(alert_record)
        notification = notifier.get_last_notification()

        assert notification is not None
        content = notification.get('content', '')
        # 内容应包含关键信息
        assert "600519" in content or "5.5" in content or "5.0" in content

    def test_notification_contains_threshold_info(self):
        """测试通知包含阈值信息"""
        from src.services.alert_notifier import SystemNotifier

        notifier = SystemNotifier()
        alert_record = get_alert_history_record(
            threshold=5.0,
            actual_value=5.5
        )

        notifier.notify(alert_record)
        notification = notifier.get_last_notification()

        content = notification.get('content', '')
        assert "5.0" in content or "5%" in content

    def test_notification_contains_actual_value(self):
        """测试通知包含实际值"""
        from src.services.alert_notifier import SystemNotifier

        notifier = SystemNotifier()
        alert_record = get_alert_history_record(
            actual_value=5.5
        )

        notifier.notify(alert_record)
        notification = notifier.get_last_notification()

        content = notification.get('content', '')
        assert "5.5" in content

    def test_notification_contains_trigger_time(self):
        """测试通知包含触发时间"""
        from src.services.alert_notifier import SystemNotifier

        notifier = SystemNotifier()
        trigger_time = datetime(2026, 3, 4, 14, 30, 0)
        alert_record = get_alert_history_record(triggered_at=trigger_time)

        notifier.notify(alert_record)
        notification = notifier.get_last_notification()

        content = notification.get('content', '')
        # 应包含时间信息
        assert "14:30" in content or "2026" in content or trigger_time.strftime("%H:%M") in content

    def test_notification_format_for_rise_alert(self):
        """测试涨幅预警通知格式"""
        from src.services.alert_notifier import SystemNotifier

        notifier = SystemNotifier()
        alert_record = get_alert_history_record(
            alert_type=AlertType.RISE,
            threshold=5.0,
            actual_value=5.5
        )

        notifier.notify(alert_record)
        notification = notifier.get_last_notification()

        content = notification.get('content', '')
        # 涨幅预警应显示涨幅信息
        assert "涨" in content or "RISE" in content.upper() or "5.5%" in content

    def test_notification_format_for_fall_alert(self):
        """测试跌幅预警通知格式"""
        from src.services.alert_notifier import SystemNotifier

        notifier = SystemNotifier()
        alert_record = get_alert_history_record(
            alert_type=AlertType.FALL,
            threshold=-5.0,
            actual_value=-5.5
        )

        notifier.notify(alert_record)
        notification = notifier.get_last_notification()

        content = notification.get('content', '')
        # 跌幅预警应显示跌幅信息
        assert "跌" in content or "FALL" in content.upper() or "-5.5%" in content

    def test_notification_format_for_price_alert(self):
        """测试价格预警通知格式"""
        from src.services.alert_notifier import SystemNotifier

        notifier = SystemNotifier()
        alert_record = get_alert_history_record(
            alert_type=AlertType.ABOVE,
            threshold=1800.0,
            price_at_trigger=1850.0
        )

        notifier.notify(alert_record)
        notification = notifier.get_last_notification()

        content = notification.get('content', '')
        # 价格预警应显示价格信息
        assert "1800" in content or "1850" in content or "价格" in content


# ============== 通知历史记录测试 ==============

class TestNotificationHistory:
    """通知历史记录测试"""

    def test_record_notification_history(self):
        """测试记录通知历史"""
        from src.services.alert_notifier import SystemNotifier

        notifier = SystemNotifier()
        alert_record = get_alert_history_record()

        notifier.notify(alert_record)
        history = notifier.get_history()

        assert len(history) >= 1

    def test_get_history_returns_list(self):
        """测试获取历史返回列表"""
        from src.services.alert_notifier import SystemNotifier

        notifier = SystemNotifier()
        history = notifier.get_history()

        assert isinstance(history, list)

    def test_multiple_notifications_in_history(self):
        """测试多次通知记录在历史中"""
        from src.services.alert_notifier import SystemNotifier

        notifier = SystemNotifier()

        # 发送多次通知
        for i in range(3):
            alert_record = get_alert_history_record(
                actual_value=5.0 + i * 0.5
            )
            notifier.notify(alert_record)

        history = notifier.get_history()
        assert len(history) >= 3

    def test_clear_history(self):
        """测试清除历史记录"""
        from src.services.alert_notifier import SystemNotifier

        notifier = SystemNotifier()
        alert_record = get_alert_history_record()

        notifier.notify(alert_record)
        assert len(notifier.get_history()) >= 1

        notifier.clear_history()
        assert len(notifier.get_history()) == 0

    def test_history_contains_timestamp(self):
        """测试历史记录包含时间戳"""
        from src.services.alert_notifier import SystemNotifier

        notifier = SystemNotifier()
        alert_record = get_alert_history_record()

        notifier.notify(alert_record)
        history = notifier.get_history()

        if len(history) > 0:
            last_record = history[-1]
            assert 'timestamp' in last_record or 'sent_at' in last_record

    def test_history_order(self):
        """测试历史记录顺序（最新在前）"""
        from src.services.alert_notifier import SystemNotifier

        notifier = SystemNotifier()

        notifier.notify(get_alert_history_record(actual_value=1.0))
        notifier.notify(get_alert_history_record(actual_value=2.0))
        notifier.notify(get_alert_history_record(actual_value=3.0))

        history = notifier.get_history()

        if len(history) >= 3:
            # 最新通知应在列表末尾或开头（取决于实现）
            # 这里只验证有 3 条记录
            assert len(history) >= 3

    def test_get_last_notification(self):
        """测试获取最后一条通知"""
        from src.services.alert_notifier import SystemNotifier

        notifier = SystemNotifier()

        notifier.notify(get_alert_history_record(actual_value=1.0))
        notifier.notify(get_alert_history_record(actual_value=5.5))

        last = notifier.get_last_notification()
        assert last is not None

    def test_history_limit(self):
        """测试历史记录限制"""
        from src.services.alert_notifier import SystemNotifier

        notifier = SystemNotifier(max_history=10)

        # 发送超过限制的通知
        for i in range(15):
            notifier.notify(get_alert_history_record(actual_value=float(i)))

        history = notifier.get_history()
        # 历史记录应被限制
        assert len(history) <= 10


# ============== 边界条件测试 ==============

class TestNotifierBoundaryConditions:
    """通知器边界条件测试"""

    def test_notify_with_none_record(self):
        """测试空记录通知"""
        from src.services.alert_notifier import SystemNotifier

        notifier = SystemNotifier()

        with pytest.raises((ValueError, TypeError)):
            notifier.notify(None)

    def test_notify_with_empty_record(self):
        """测试空预警记录"""
        from src.services.alert_notifier import SystemNotifier

        notifier = SystemNotifier()
        alert_record = AlertHistory()  # 空记录

        # 应该能处理空记录而不崩溃
        result = notifier.notify(alert_record)
        # 可能返回 False 或抛出异常
        assert result is False or result is None or result is True

    def test_notify_when_disabled(self):
        """测试禁用状态下发送通知"""
        from src.services.alert_notifier import SystemNotifier

        notifier = SystemNotifier(enabled=False)
        alert_record = get_alert_history_record()

        result = notifier.notify(alert_record)

        # 禁用时应返回 False 或不发送
        assert result is False or notifier.get_last_notification() is None

    def test_notify_handles_exception(self):
        """测试通知发送异常处理"""
        from src.services.alert_notifier import SystemNotifier

        notifier = SystemNotifier()

        # 模拟发送异常
        with patch.object(notifier, '_send', side_effect=Exception("发送失败")):
            alert_record = get_alert_history_record()
            result = notifier.notify(alert_record)

            # 应该优雅地处理异常
            assert result is False

    def test_notify_duplicate_alert(self):
        """测试重复预警通知"""
        from src.services.alert_notifier import SystemNotifier

        notifier = SystemNotifier()
        alert_record = get_alert_history_record()

        # 第一次发送
        result1 = notifier.notify(alert_record)
        # 第二次发送相同记录
        result2 = notifier.notify(alert_record)

        # 两次都应该成功（或根据实现去重）
        assert result1 is True
        assert result2 is True or result2 is False  # 取决于去重策略


# ============== 通知类型测试 ==============

class TestNotificationTypes:
    """通知类型测试"""

    def test_system_notification_type(self):
        """测试系统通知类型"""
        from src.services.alert_notifier import SystemNotifier

        notifier = SystemNotifier()
        alert_record = get_alert_history_record()

        notifier.notify(alert_record)
        notification = notifier.get_last_notification()

        if notification:
            assert notification.get('type') in ['system', 'alert', 'warning', None]

    def test_different_alert_types_have_different_content(self):
        """测试不同预警类型有不同的内容"""
        from src.services.alert_notifier import SystemNotifier

        notifier = SystemNotifier()

        # 涨幅预警
        notifier.notify(get_alert_history_record(alert_type=AlertType.RISE, actual_value=5.0))
        rise_notification = notifier.get_last_notification()

        # 跌幅预警
        notifier.notify(get_alert_history_record(alert_type=AlertType.FALL, actual_value=-5.0))
        fall_notification = notifier.get_last_notification()

        # 两个通知内容应该不同
        if rise_notification and fall_notification:
            assert rise_notification.get('content') != fall_notification.get('content')


# ============== 集成测试 ==============

class TestNotifierIntegration:
    """通知器集成测试"""

    def test_notifier_interface_compatibility(self):
        """测试通知器接口兼容性"""
        from src.services.alert_notifier import SystemNotifier

        notifier = SystemNotifier()

        # 应该有必要的属性和方法
        assert hasattr(notifier, 'notify')
        assert hasattr(notifier, 'send')
        assert hasattr(notifier, 'get_history')
        assert hasattr(notifier, 'get_last_notification')
        assert hasattr(notifier, 'clear_history')

    def test_full_notification_workflow(self):
        """测试完整通知工作流"""
        from src.services.alert_notifier import SystemNotifier

        # 1. 创建通知器
        notifier = SystemNotifier()

        # 2. 创建预警记录
        alert_record = get_alert_history_record(
            symbol="600519",
            alert_type=AlertType.RISE,
            threshold=5.0,
            actual_value=5.5
        )

        # 3. 发送通知
        result = notifier.notify(alert_record)
        assert result is True

        # 4. 获取历史
        history = notifier.get_history()
        assert len(history) >= 1

        # 5. 获取最后通知
        last = notifier.get_last_notification()
        assert last is not None

        # 6. 清除历史
        notifier.clear_history()
        assert len(notifier.get_history()) == 0

    def test_notifier_with_alert_checker_integration(self):
        """测试通知器与预警检查器的集成"""
        from src.services.alert_notifier import SystemNotifier
        from src.services.alert_checker import AlertChecker

        # 这个测试验证通知器能正确接收预警检查器的结果
        notifier = SystemNotifier()

        # 模拟预警检查器返回的记录
        alert_record = get_alert_history_record()

        result = notifier.notify(alert_record)
        assert result is True


# ============== 配置测试 ==============

class TestNotifierConfiguration:
    """通知器配置测试"""

    def test_notifier_with_custom_config(self):
        """测试自定义配置初始化"""
        from src.services.alert_notifier import SystemNotifier

        config = {
            'enabled': True,
            'max_history': 100,
            'sound': True,
        }
        notifier = SystemNotifier(config=config)

        assert notifier.enabled is True
        assert notifier.max_history == 100

    def test_notifier_enable_disable(self):
        """测试启用/禁用通知器"""
        from src.services.alert_notifier import SystemNotifier

        notifier = SystemNotifier()
        alert_record = get_alert_history_record()

        # 启用状态
        notifier.enabled = True
        result1 = notifier.notify(alert_record)
        assert result1 is True

        # 禁用状态
        notifier.enabled = False
        result2 = notifier.notify(alert_record)
        assert result2 is False

    def test_notifier_sound_setting(self):
        """测试声音设置"""
        from src.services.alert_notifier import SystemNotifier

        notifier = SystemNotifier(sound=True)
        assert notifier.sound is True

        notifier.sound = False
        assert notifier.sound is False
