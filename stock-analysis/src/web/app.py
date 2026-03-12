"""
Streamlit Web App - Stock Analysis Platform
"""
import streamlit as st
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots

# Import analyzers and services
import sys
src_path = str(Path(__file__).resolve().parent.parent)
if src_path not in sys.path:
    sys.path.insert(0, src_path)

# Import using absolute paths to avoid relative import issues
from analyzers.bollinger_analyzer import BollingerBandsAnalyzer
from analyzers.kdj_analyzer import KDJAnalyzer

# Import stock collector for real-time market data
from collectors.stock_collector import StockCollector

# Import i18n module
from i18n import init_i18n, t, render_language_selector

# Import notification components directly to avoid circular imports
from dataclasses import dataclass
from datetime import datetime as dt
from typing import List, Optional, Dict, Any

# Define AlertType locally to avoid import issues
from enum import Enum

class AlertType(Enum):
    """预警类型枚举"""
    RISE = "rise"
    FALL = "fall"
    ABOVE = "above"
    BELOW = "below"
    VOLUME = "volume"
    CUSTOM = "custom"


class AlertStatus(Enum):
    """预警状态枚举"""
    ACTIVE = "active"
    PAUSED = "paused"
    TRIGGERED = "triggered"
    EXPIRED = "expired"


@dataclass
class AlertConfig:
    """预警配置数据模型"""
    id: Optional[int] = None
    symbol: str = ""
    alert_type: AlertType = AlertType.RISE
    threshold: float = 0.0
    status: AlertStatus = AlertStatus.ACTIVE
    check_frequency: int = 60
    cooldown_period: int = 3600
    expire_at: Optional[dt] = None
    note: Optional[str] = None
    created_at: Optional[dt] = None
    updated_at: Optional[dt] = None

    def __post_init__(self):
        if isinstance(self.alert_type, str):
            self.alert_type = AlertType(self.alert_type)
        if isinstance(self.status, str):
            self.status = AlertStatus(self.status)
        if self.created_at is None:
            self.created_at = dt.now()
        if self.updated_at is None:
            self.updated_at = dt.now()

    def get_trigger_description(self) -> str:
        """获取触发条件的描述文本"""
        descriptions = {
            AlertType.RISE: f"涨幅 >= {self.threshold}%",
            AlertType.FALL: f"跌幅 <= {self.threshold}%",
            AlertType.ABOVE: f"价格 >= {self.threshold}元",
            AlertType.BELOW: f"价格 <= {self.threshold}元",
            AlertType.VOLUME: f"成交量 >= 均量 * {self.threshold}倍",
            AlertType.CUSTOM: "自定义条件",
        }
        return descriptions.get(self.alert_type, "未知条件")


@dataclass
class AlertHistory:
    """预警历史记录数据模型"""
    id: Optional[int] = None
    config_id: int = 0
    symbol: str = ""
    alert_type: AlertType = AlertType.RISE
    threshold: float = 0.0
    actual_value: float = 0.0
    price_at_trigger: Optional[float] = None
    triggered_at: Optional[dt] = None
    notified: int = 0
    acknowledged: int = 0
    acknowledged_at: Optional[dt] = None

    def __post_init__(self):
        if isinstance(self.alert_type, str):
            self.alert_type = AlertType(self.alert_type)
        if self.triggered_at is None:
            self.triggered_at = dt.now()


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
    timestamp: dt
    sent_at: dt
    type: str = "alert"
    read: bool = False


class SystemNotifier:
    """系统通知器 - 在系统内显示预警通知"""

    def __init__(self, enabled: bool = True, max_history: int = 100):
        self._enabled = enabled
        self._max_history = max_history
        self._notifications: List[Notification] = []
        self._next_id = 1

    @property
    def enabled(self) -> bool:
        return self._enabled

    def notify(self, alert_record: AlertHistory, title: Optional[str] = None) -> bool:
        if not self._enabled:
            return False

        notification = self._build_notification(alert_record, title)
        self._notifications.append(notification)

        while len(self._notifications) > self._max_history:
            self._notifications.pop(0)

        return True

    def _build_notification(self, alert_record: AlertHistory, custom_title: Optional[str] = None) -> Notification:
        now = dt.now()

        if custom_title:
            title = custom_title
        else:
            type_names = {
                AlertType.RISE: "涨幅预警",
                AlertType.FALL: "跌幅预警",
                AlertType.ABOVE: "价格突破",
                AlertType.BELOW: "价格跌破",
                AlertType.VOLUME: "成交量异常",
                AlertType.CUSTOM: "自定义预警",
            }
            type_name = type_names.get(alert_record.alert_type, "预警")
            title = f"{type_name}: {alert_record.symbol}"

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

    def _format_content(self, alert_record: AlertHistory) -> str:
        lines = []

        if alert_record.alert_type == AlertType.RISE:
            lines.append(f"股票 {alert_record.symbol} 涨幅达到 {alert_record.actual_value:.2f}%")
            lines.append(f"阈值: {alert_record.threshold}%")
        elif alert_record.alert_type == AlertType.FALL:
            lines.append(f"股票 {alert_record.symbol} 跌幅达到 {alert_record.actual_value:.2f}%")
            lines.append(f"阈值: {alert_record.threshold}%")
        elif alert_record.alert_type == AlertType.ABOVE:
            price_str = f"{alert_record.price_at_trigger:.2f}" if alert_record.price_at_trigger else "N/A"
            lines.append(f"股票 {alert_record.symbol} 价格突破至 {price_str} 元")
            lines.append(f"目标价: {alert_record.threshold} 元")
        elif alert_record.alert_type == AlertType.BELOW:
            price_str = f"{alert_record.price_at_trigger:.2f}" if alert_record.price_at_trigger else "N/A"
            lines.append(f"股票 {alert_record.symbol} 价格跌破至 {price_str} 元")
            lines.append(f"目标价: {alert_record.threshold} 元")
        else:
            lines.append(f"股票 {alert_record.symbol} 触发预警")
            lines.append(f"实际值: {alert_record.actual_value}, 阈值: {alert_record.threshold}")

        if alert_record.triggered_at:
            time_str = alert_record.triggered_at.strftime("%Y-%m-%d %H:%M")
            lines.append(f"触发时间: {time_str}")

        return "\n".join(lines)

# Database path
DB_PATH = Path(__file__).resolve().parent.parent.parent / "data" / "stock_analysis.db"

st.set_page_config(
    page_title="Stock Analysis",
    page_icon="chart",
    layout="wide"
)

def get_connection():
    """Get database connection"""
    conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Initialize database tables"""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS stocks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            symbol TEXT UNIQUE NOT NULL,
            name TEXT,
            industry TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS watchlist (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            symbol TEXT UNIQUE NOT NULL,
            added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS news (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT,
            source TEXT,
            publish_time TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            content TEXT NOT NULL,
            alert_type TEXT NOT NULL,
            symbol TEXT NOT NULL,
            threshold REAL NOT NULL,
            actual_value REAL NOT NULL,
            timestamp TIMESTAMP NOT NULL,
            sent_at TIMESTAMP NOT NULL,
            type TEXT DEFAULT 'alert',
            read INTEGER DEFAULT 0
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS quotes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            symbol TEXT NOT NULL,
            trade_date TEXT NOT NULL,
            open REAL,
            close REAL,
            high REAL,
            low REAL,
            volume REAL,
            amount REAL,
            turnover_rate REAL,
            pe_ratio REAL,
            pb_ratio REAL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(symbol, trade_date)
        )
    ''')

    # 预警配置表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS alert_configs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            symbol TEXT NOT NULL,
            alert_type TEXT NOT NULL,
            threshold REAL NOT NULL,
            status TEXT NOT NULL DEFAULT 'active',
            check_frequency INTEGER DEFAULT 60,
            cooldown_period INTEGER DEFAULT 3600,
            expire_at TIMESTAMP,
            note TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # 预警历史表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS alert_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            config_id INTEGER NOT NULL,
            symbol TEXT NOT NULL,
            alert_type TEXT NOT NULL,
            threshold REAL NOT NULL,
            actual_value REAL NOT NULL,
            price_at_trigger REAL,
            triggered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            notified INTEGER DEFAULT 0,
            acknowledged INTEGER DEFAULT 0,
            acknowledged_at TIMESTAMP,
            FOREIGN KEY (config_id) REFERENCES alert_configs(id)
        )
    ''')

    conn.commit()
    return conn


def init_session_state():
    """Initialize session state for notifications"""
    if 'notifier' not in st.session_state:
        st.session_state.notifier = SystemNotifier(enabled=True, max_history=100)
    if 'notifications_loaded' not in st.session_state:
        st.session_state.notifications_loaded = False
    if 'selected_stock' not in st.session_state:
        st.session_state.selected_stock = None


def load_notifications_from_db(conn):
    """Load notifications from database into session state"""
    if not st.session_state.notifications_loaded:
        cursor = conn.cursor()
        cursor.execute('''
            SELECT id, title, content, alert_type, symbol, threshold,
                   actual_value, timestamp, sent_at, type, read
            FROM notifications
            ORDER BY timestamp DESC
        ''')
        rows = cursor.fetchall()

        notifications = []
        for row in rows:
            notification = Notification(
                id=row['id'],
                title=row['title'],
                content=row['content'],
                alert_type=row['alert_type'],
                symbol=row['symbol'],
                threshold=row['threshold'],
                actual_value=row['actual_value'],
                timestamp=datetime.fromisoformat(row['timestamp']) if isinstance(row['timestamp'], str) else row['timestamp'],
                sent_at=datetime.fromisoformat(row['sent_at']) if isinstance(row['sent_at'], str) else row['sent_at'],
                type=row['type'],
                read=bool(row['read'])
            )
            notifications.append(notification)

        st.session_state.notifier._notifications = notifications
        st.session_state.notifier._next_id = max([n.id for n in notifications], default=0) + 1
        st.session_state.notifications_loaded = True


def save_notification_to_db(conn, notification):
    """Save a notification to database"""
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO notifications (id, title, content, alert_type, symbol, threshold,
                                   actual_value, timestamp, sent_at, type, read)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        notification.id,
        notification.title,
        notification.content,
        notification.alert_type,
        notification.symbol,
        notification.threshold,
        notification.actual_value,
        notification.timestamp.isoformat(),
        notification.sent_at.isoformat(),
        notification.type,
        1 if notification.read else 0
    ))
    conn.commit()


def update_notification_read_status(conn, notification_id, read=True):
    """Update notification read status in database"""
    cursor = conn.cursor()
    cursor.execute('''
        UPDATE notifications SET read = ? WHERE id = ?
    ''', (1 if read else 0, notification_id))
    conn.commit()


def clear_all_notifications_db(conn):
    """Clear all notifications from database"""
    cursor = conn.cursor()
    cursor.execute('DELETE FROM notifications')
    conn.commit()


def get_notification_count(conn):
    """Get total and unread notification counts"""
    cursor = conn.cursor()
    cursor.execute('SELECT COUNT(*) FROM notifications')
    total = cursor.fetchone()[0]
    cursor.execute('SELECT COUNT(*) FROM notifications WHERE read = 0')
    unread = cursor.fetchone()[0]
    return total, unread


def render_notification_sidebar(conn):
    """Render notification center in sidebar"""
    st.sidebar.markdown("---")
    st.sidebar.markdown(f"### {t('notification.title', 'Notifications')}")

    total, unread = get_notification_count(conn)

    if unread > 0:
        st.sidebar.markdown(f":bell: **{unread} {t('notification.unread', 'unread notifications')}**")
    else:
        st.sidebar.markdown(f":bell: {t('notification.no_unread', 'No unread notifications')}")

    # Quick actions
    if unread > 0:
        if st.sidebar.button(t("notification.mark_all_read", "Mark All Read"), key="mark_all_read_sidebar"):
            cursor = conn.cursor()
            cursor.execute('UPDATE notifications SET read = 1')
            conn.commit()
            for n in st.session_state.notifier._notifications:
                n.read = True
            st.rerun()


def render_notifications_page(conn):
    """Render the notifications page"""
    st.header(t("notification.title", "Notifications"))

    # Load notifications
    load_notifications_from_db(conn)

    # Get notifications
    notifications = st.session_state.notifier._notifications
    notifications = sorted(notifications, key=lambda x: x.timestamp, reverse=True)

    # Statistics
    total_count = len(notifications)
    unread_count = len([n for n in notifications if not n.read])

    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric(t("notification.title", "Total"), total_count)
    with col2:
        st.metric(t("notification.unread", "Unread").split()[0], unread_count)
    with col3:
        st.metric(t("notification.mark_read", "Read"), total_count - unread_count)

    st.markdown("---")

    # Filter options
    filter_col1, filter_col2 = st.columns([1, 3])
    with filter_col1:
        filter_status = st.selectbox(
            t("alert.filter_status", "Filter by Status"),
            [t("alert.all", "All"), t("notification.unread", "Unread").split()[0], t("notification.mark_read", "Read")],
            key="notification_filter"
        )
    with filter_col2:
        if notifications:
            symbols = list(set([n.symbol for n in notifications]))
            filter_symbol = st.multiselect(
                t("watchlist.my_watchlist", "Filter by Stock"),
                options=symbols,
                default=[],
                key="notification_symbol_filter"
            )
        else:
            filter_symbol = []

    # Apply filters
    filtered_notifications = notifications
    if filter_status == t("notification.unread", "Unread").split()[0]:
        filtered_notifications = [n for n in filtered_notifications if not n.read]
    elif filter_status == t("notification.mark_read", "Read"):
        filtered_notifications = [n for n in filtered_notifications if n.read]

    if filter_symbol:
        filtered_notifications = [n for n in filtered_notifications if n.symbol in filter_symbol]

    # Action buttons
    action_col1, action_col2, action_col3 = st.columns([1, 1, 2])
    with action_col1:
        if st.button(t("notification.mark_all_read", "Mark All Read"), key="mark_all_read"):
            cursor = conn.cursor()
            cursor.execute('UPDATE notifications SET read = 1')
            conn.commit()
            for n in st.session_state.notifier._notifications:
                n.read = True
            st.success(f"{t('notification.mark_all_read', 'Mark All Read')} - OK")
            st.rerun()

    with action_col2:
        if st.button(t("notification.clear_all", "Clear All"), key="clear_all_notifications"):
            clear_all_notifications_db(conn)
            st.session_state.notifier._notifications.clear()
            st.session_state.notifications_loaded = False
            st.success(f"{t('notification.clear_all', 'Clear All')} - OK")
            st.rerun()

    st.markdown("---")

    # Notification list
    if not filtered_notifications:
        st.info(t("notification.no_notifications", "No notifications"))
    else:
        for notif in filtered_notifications:
            with st.container():
                # Use different background color for unread
                if not notif.read:
                    container_style = "background-color: #fff3cd; padding: 10px; border-radius: 5px; margin-bottom: 10px;"
                else:
                    container_style = "background-color: #f8f9fa; padding: 10px; border-radius: 5px; margin-bottom: 10px;"

                st.markdown(f"<div style='{container_style}'>", unsafe_allow_html=True)

                col1, col2, col3 = st.columns([4, 2, 1])

                with col1:
                    # Alert type icon
                    type_icons = {
                        "rise": "📈",
                        "fall": "📉",
                        "above": "⬆️",
                        "below": "⬇️",
                        "volume": "📊",
                        "custom": "⚠️"
                    }
                    icon = type_icons.get(notif.alert_type.lower(), "🔔")

                    read_indicator = "" if notif.read else "**[未读]** "
                    st.markdown(f"{read_indicator}{icon} **{notif.title}**")
                    st.markdown(notif.content)
                    st.caption(f"触发时间: {notif.timestamp.strftime('%Y-%m-%d %H:%M')}")

                with col2:
                    st.markdown(f"股票: **{notif.symbol}**")
                    st.markdown(f"阈值: {notif.threshold}")
                    st.markdown(f"实际值: {notif.actual_value}")

                with col3:
                    if not notif.read:
                        if st.button("标为已读", key=f"read_{notif.id}"):
                            update_notification_read_status(conn, notif.id, True)
                            notif.read = True
                            st.rerun()

                    if st.button("详情", key=f"detail_{notif.id}"):
                        st.session_state.selected_notification = notif.id

                st.markdown("</div>", unsafe_allow_html=True)

    # Show notification detail in expander
    if 'selected_notification' in st.session_state:
        selected_id = st.session_state.selected_notification
        selected_notif = next((n for n in notifications if n.id == selected_id), None)

        if selected_notif:
            with st.expander("通知详情", expanded=True):
                st.markdown(f"**标题:** {selected_notif.title}")
                st.markdown(f"**类型:** {selected_notif.alert_type}")
                st.markdown(f"**股票:** {selected_notif.symbol}")
                st.markdown(f"**阈值:** {selected_notif.threshold}")
                st.markdown(f"**实际值:** {selected_notif.actual_value}")
                st.markdown(f"**触发时间:** {selected_notif.timestamp.strftime('%Y-%m-%d %H:%M:%S')}")
                st.markdown(f"**发送时间:** {selected_notif.sent_at.strftime('%Y-%m-%d %H:%M:%S')}")
                st.markdown(f"**状态:** {'已读' if selected_notif.read else '未读'}")
                st.markdown("---")
                st.markdown("**详细内容:**")
                st.text(selected_notif.content)

                if st.button("关闭详情", key="close_detail"):
                    del st.session_state.selected_notification
                    st.rerun()


# ============================================
# 预警配置页面函数
# ============================================

def get_alert_configs(conn) -> List[AlertConfig]:
    """获取所有预警配置"""
    cursor = conn.cursor()
    cursor.execute('''
        SELECT id, symbol, alert_type, threshold, status,
               check_frequency, cooldown_period, expire_at, note,
               created_at, updated_at
        FROM alert_configs
        ORDER BY created_at DESC
    ''')
    rows = cursor.fetchall()

    configs = []
    for row in rows:
        expire_at = None
        if row['expire_at']:
            expire_at = datetime.fromisoformat(row['expire_at'])

        created_at = None
        if row['created_at']:
            created_at = datetime.fromisoformat(row['created_at'])

        updated_at = None
        if row['updated_at']:
            updated_at = datetime.fromisoformat(row['updated_at'])

        config = AlertConfig(
            id=row['id'],
            symbol=row['symbol'],
            alert_type=AlertType(row['alert_type']),
            threshold=row['threshold'],
            status=AlertStatus(row['status']),
            check_frequency=row['check_frequency'],
            cooldown_period=row['cooldown_period'],
            expire_at=expire_at,
            note=row['note'],
            created_at=created_at,
            updated_at=updated_at
        )
        configs.append(config)

    return configs


def create_alert_config(conn, config: AlertConfig) -> int:
    """创建预警配置"""
    cursor = conn.cursor()
    now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    expire_at_str = None
    if config.expire_at:
        expire_at_str = config.expire_at.strftime('%Y-%m-%d %H:%M:%S')

    cursor.execute('''
        INSERT INTO alert_configs
        (symbol, alert_type, threshold, status, check_frequency,
         cooldown_period, expire_at, note, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        config.symbol,
        config.alert_type.value,
        config.threshold,
        config.status.value,
        config.check_frequency,
        config.cooldown_period,
        expire_at_str,
        config.note,
        now,
        now
    ))
    conn.commit()
    return cursor.lastrowid


def delete_alert_config(conn, config_id: int) -> bool:
    """删除预警配置"""
    cursor = conn.cursor()
    cursor.execute('DELETE FROM alert_configs WHERE id = ?', (config_id,))
    conn.commit()
    return cursor.rowcount > 0


def update_alert_status(conn, config_id: int, status: AlertStatus) -> bool:
    """更新预警配置状态"""
    cursor = conn.cursor()
    now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    cursor.execute('''
        UPDATE alert_configs SET status = ?, updated_at = ? WHERE id = ?
    ''', (status.value, now, config_id))
    conn.commit()
    return cursor.rowcount > 0


def render_alert_config_page(conn):
    """渲染预警配置页面"""
    st.header(t("alert.title", "Alert Configuration"))

    # 统计信息
    configs = get_alert_configs(conn)
    active_count = len([c for c in configs if c.status == AlertStatus.ACTIVE])
    paused_count = len([c for c in configs if c.status == AlertStatus.PAUSED])
    total_count = len(configs)

    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric(t("alert.title", "Total"), total_count)
    with col2:
        st.metric(t("alert.active", "Active"), active_count)
    with col3:
        st.metric(t("alert.paused", "Paused"), paused_count)

    st.markdown("---")

    # 新增预警表单
    st.subheader(t("alert.add_new", "Add Alert"))

    with st.form("add_alert_form", clear_on_submit=True):
        col1, col2 = st.columns(2)

        with col1:
            new_symbol = st.text_input(t("alert.stock_code", "Stock Code"), placeholder=t("watchlist.code_placeholder", "e.g. 000001 or 600519"))
            new_alert_type = st.selectbox(
                t("alert.alert_type", "Alert Type"),
                options=[
                    (AlertType.RISE, f"{t('alert.rise', 'Rise')} - {t('alert.threshold', 'Threshold')}%"),
                    (AlertType.FALL, f"{t('alert.fall', 'Fall')} - {t('alert.threshold', 'Threshold')}%"),
                    (AlertType.ABOVE, f"{t('alert.above', 'Above')} - {t('alert.threshold', 'Threshold')}"),
                    (AlertType.BELOW, f"{t('alert.below', 'Below')} - {t('alert.threshold', 'Threshold')}"),
                    (AlertType.VOLUME, f"{t('alert.volume', 'Volume')} - {t('alert.threshold', 'Threshold')}x"),
                ],
                format_func=lambda x: x[1]
            )

        with col2:
            new_threshold = st.number_input(t("alert.threshold", "Threshold"), value=5.0, step=0.1)
            new_note = st.text_input(t("alert.note", "Note (optional)"), placeholder=t("alert.note_placeholder", "e.g. Alert when stock rises 5%"))

        # 高级设置（可折叠）
        with st.expander(t("alert.advanced_settings", "Advanced Settings")):
            col_adv1, col_adv2 = st.columns(2)
            with col_adv1:
                new_check_frequency = st.number_input(
                    t("alert.check_frequency", "Check Frequency (seconds)"), min_value=10, max_value=3600, value=60, step=10
                )
            with col_adv2:
                new_cooldown_period = st.number_input(
                    t("alert.cooldown_period", "Cooldown Period (seconds)"), min_value=60, max_value=86400, value=3600, step=60
                )

            enable_expire = st.checkbox(t("alert.set_expire", "Set Expiration"))
            new_expire_at = None
            if enable_expire:
                new_expire_at = st.date_input(t("alert.expire_date", "Expiration Date"))

        submitted = st.form_submit_button(t("alert.add_new", "Add Alert"), type="primary")

        if submitted:
            if not new_symbol:
                st.error(t("alert.enter_code", "Please enter stock code"))
            else:
                # 创建配置对象
                expire_dt = None
                if enable_expire and new_expire_at:
                    expire_dt = datetime.combine(new_expire_at, datetime.min.time())

                new_config = AlertConfig(
                    symbol=new_symbol.strip(),
                    alert_type=new_alert_type[0],
                    threshold=new_threshold,
                    status=AlertStatus.ACTIVE,
                    check_frequency=new_check_frequency,
                    cooldown_period=new_cooldown_period,
                    expire_at=expire_dt,
                    note=new_note if new_note else None
                )

                try:
                    config_id = create_alert_config(conn, new_config)
                    st.success(f"{t('alert.add_new', 'Alert created')}! ID: {config_id}")
                    st.rerun()
                except Exception as e:
                    st.error(f"{t('alert.create_failed', 'Creation failed')}: {e}")

    st.markdown("---")

    # 预警列表
    st.subheader(t("alert.list", "Alert List"))

    # 筛选选项
    filter_col1, filter_col2 = st.columns([1, 3])
    with filter_col1:
        status_filter = st.selectbox(
            t("alert.filter_status", "Filter by Status"),
            [t("alert.all", "All"), t("alert.active", "Active"), t("alert.paused", "Paused"), t("alert.triggered", "Triggered"), t("alert.expired", "Expired")],
            key="alert_status_filter"
        )

    # 应用筛选
    filtered_configs = configs
    if status_filter == t("alert.active", "Active"):
        filtered_configs = [c for c in configs if c.status == AlertStatus.ACTIVE]
    elif status_filter == t("alert.paused", "Paused"):
        filtered_configs = [c for c in configs if c.status == AlertStatus.PAUSED]
    elif status_filter == t("alert.triggered", "Triggered"):
        filtered_configs = [c for c in configs if c.status == AlertStatus.TRIGGERED]
    elif status_filter == t("alert.expired", "Expired"):
        filtered_configs = [c for c in configs if c.status == AlertStatus.EXPIRED]

    # 显示预警列表
    if not filtered_configs:
        st.info(t("alert.no_alerts", "No alerts configured"))
    else:
        for config in filtered_configs:
            with st.container():
                # 根据状态设置背景色
                status_colors = {
                    AlertStatus.ACTIVE: "#d4edda",     # 浅绿色
                    AlertStatus.PAUSED: "#fff3cd",     # 浅黄色
                    AlertStatus.TRIGGERED: "#cce5ff",  # 浅蓝色
                    AlertStatus.EXPIRED: "#f8d7da",    # 浅红色
                }
                bg_color = status_colors.get(config.status, "#f8f9fa")
                container_style = f"background-color: {bg_color}; padding: 15px; border-radius: 8px; margin-bottom: 10px; border: 1px solid #dee2e6;"

                st.markdown(f"<div style='{container_style}'>", unsafe_allow_html=True)

                # 第一行：基本信息
                col1, col2, col3, col4 = st.columns([2, 2, 2, 3])

                with col1:
                    # 预警类型图标
                    type_icons = {
                        AlertType.RISE: "📈",
                        AlertType.FALL: "📉",
                        AlertType.ABOVE: "⬆️",
                        AlertType.BELOW: "⬇️",
                        AlertType.VOLUME: "📊",
                        AlertType.CUSTOM: "⚠️"
                    }
                    icon = type_icons.get(config.alert_type, "🔔")

                    type_names = {
                        AlertType.RISE: "涨幅预警",
                        AlertType.FALL: "跌幅预警",
                        AlertType.ABOVE: "价格突破",
                        AlertType.BELOW: "价格跌破",
                        AlertType.VOLUME: "成交量异常",
                        AlertType.CUSTOM: "自定义",
                    }
                    type_name = type_names.get(config.alert_type, "未知")
                    st.markdown(f"{icon} **{type_name}**")
                    st.caption(f"ID: {config.id}")

                with col2:
                    st.markdown(f"**股票代码:** {config.symbol}")
                    st.markdown(f"**阈值:** {config.threshold}")

                with col3:
                    status_names = {
                        AlertStatus.ACTIVE: "启用中",
                        AlertStatus.PAUSED: "已暂停",
                        AlertStatus.TRIGGERED: "已触发",
                        AlertStatus.EXPIRED: "已过期",
                    }
                    status_name = status_names.get(config.status, "未知")
                    st.markdown(f"**状态:** {status_name}")
                    if config.expire_at:
                        st.caption(f"过期: {config.expire_at.strftime('%Y-%m-%d')}")

                with col4:
                    # 操作按钮
                    btn_col1, btn_col2, btn_col3 = st.columns(3)

                    with btn_col1:
                        if config.status == AlertStatus.ACTIVE:
                            if st.button("暂停", key=f"pause_{config.id}", help="暂停此预警"):
                                update_alert_status(conn, config.id, AlertStatus.PAUSED)
                                st.success("已暂停")
                                st.rerun()
                        elif config.status == AlertStatus.PAUSED:
                            if st.button("启用", key=f"enable_{config.id}", help="启用此预警"):
                                update_alert_status(conn, config.id, AlertStatus.ACTIVE)
                                st.success("已启用")
                                st.rerun()
                        else:
                            # 已触发或过期的可以重新启用
                            if st.button("重新启用", key=f"reactivate_{config.id}"):
                                update_alert_status(conn, config.id, AlertStatus.ACTIVE)
                                st.success("已重新启用")
                                st.rerun()

                    with btn_col2:
                        if st.button("删除", key=f"delete_{config.id}", help="删除此预警"):
                            delete_alert_config(conn, config.id)
                            st.success("已删除")
                            st.rerun()

                    with btn_col3:
                        # 详情按钮
                        if st.button("详情", key=f"detail_alert_{config.id}"):
                            st.session_state.selected_alert_config = config.id

                # 备注显示
                if config.note:
                    st.caption(f"备注: {config.note}")

                st.markdown("</div>", unsafe_allow_html=True)

        # 显示配置详情
        if 'selected_alert_config' in st.session_state:
            selected_id = st.session_state.selected_alert_config
            selected_config = next((c for c in configs if c.id == selected_id), None)

            if selected_config:
                with st.expander("预警配置详情", expanded=True):
                    col1, col2 = st.columns(2)

                    with col1:
                        st.markdown(f"**ID:** {selected_config.id}")
                        st.markdown(f"**股票代码:** {selected_config.symbol}")
                        st.markdown(f"**预警类型:** {selected_config.alert_type.value}")
                        st.markdown(f"**阈值:** {selected_config.threshold}")
                        st.markdown(f"**状态:** {selected_config.status.value}")

                    with col2:
                        st.markdown(f"**检查频率:** {selected_config.check_frequency} 秒")
                        st.markdown(f"**冷却期:** {selected_config.cooldown_period} 秒")
                        if selected_config.expire_at:
                            st.markdown(f"**过期时间:** {selected_config.expire_at.strftime('%Y-%m-%d %H:%M')}")
                        else:
                            st.markdown("**过期时间:** 永不过期")
                        st.markdown(f"**创建时间:** {selected_config.created_at.strftime('%Y-%m-%d %H:%M') if selected_config.created_at else 'N/A'}")
                        st.markdown(f"**更新时间:** {selected_config.updated_at.strftime('%Y-%m-%d %H:%M') if selected_config.updated_at else 'N/A'}")

                    if selected_config.note:
                        st.markdown("---")
                        st.markdown(f"**备注:** {selected_config.note}")

                    st.markdown("---")
                    st.markdown(f"**触发条件:** {selected_config.get_trigger_description()}")

                    if st.button("关闭详情", key="close_alert_detail"):
                        del st.session_state.selected_alert_config
                        st.rerun()


def add_demo_notification(conn):
    """Add a demo notification for testing"""
    demo_history = AlertHistory(
        config_id=1,
        symbol="600519",
        alert_type=AlertType.RISE,
        threshold=5.0,
        actual_value=5.23,
        price_at_trigger=1850.50,
        triggered_at=datetime.now()
    )

    notifier = st.session_state.notifier
    notifier.notify(demo_history, "测试预警通知")

    # Save to database
    if notifier._notifications:
        save_notification_to_db(conn, notifier._notifications[-1])

    st.session_state.notifications_loaded = False
    st.success(t("notification.add_test_success", "Test notification added"))

def main():
    # Initialize i18n
    init_i18n()

    # Initialize stock collector for real-time market data
    stock_collector = StockCollector()

    st.title(t("app.title", "Stock Analysis Platform"))
    st.markdown("---")

    # Initialize database
    try:
        conn = init_db()
    except Exception as e:
        st.error(f"Database error: {e}")
        return

    # Initialize session state
    init_session_state()

    # Sidebar - Language selector first
    render_language_selector()

    # Sidebar - Navigation
    st.sidebar.title(t("app.sidebar.navigation", "Navigation"))
    nav_options = [
        t("nav.home", "Home"),
        t("nav.watchlist", "Watchlist"),
        t("nav.alert_config", "Alert Config"),
        t("nav.notifications", "Notifications"),
        t("nav.data", "Data"),
        t("nav.tech_analysis", "Technical Analysis"),
        t("nav.stock_detail", "Stock Detail")  # 新增
    ]
    page = st.sidebar.radio(
        "Select",
        nav_options,
        label_visibility="collapsed"
    )

    # Render notification center in sidebar
    render_notification_sidebar(conn)

    if page == nav_options[0]:  # Home
        st.header(t("home.title", "Home"))

        # 初始化缓存
        if 'market_data' not in st.session_state:
            st.session_state.market_data = None
        if 'market_data_error' not in st.session_state:
            st.session_state.market_data_error = None

        # 刷新按钮
        col_refresh, col_status = st.columns([1, 4])
        with col_refresh:
            if st.button("🔄 刷新数据", key="refresh_market"):
                st.session_state.market_data = None
                st.session_state.market_data_error = None
                st.rerun()

        # 尝试加载市场数据
        if st.session_state.market_data is None and st.session_state.market_data_error is None:
            try:
                with st.spinner("Loading market data..."):
                    market_data = stock_collector.get_market_overview()
                    st.session_state.market_data = market_data
            except Exception as e:
                st.session_state.market_data_error = str(e)

        # 显示数据或错误
        if st.session_state.market_data:
            market_data = st.session_state.market_data
            col1, col2, col3 = st.columns(3)
            with col1:
                sh_price = market_data['sh_index']['price']
                sh_change = market_data['sh_index']['change_percent']
                st.metric(
                    t("home.shanghai_index", "Shanghai Index"),
                    f"{sh_price:,.2f}",
                    delta=f"{sh_change:+.2f}%"
                )
            with col2:
                sz_price = market_data['sz_index']['price']
                sz_change = market_data['sz_index']['change_percent']
                st.metric(
                    t("home.shenzhen_index", "Shenzhen Index"),
                    f"{sz_price:,.2f}",
                    delta=f"{sz_change:+.2f}%"
                )
            with col3:
                up = market_data['up_count']
                down = market_data['down_count']
                st.metric(
                    t("home.statistics", "Market Statistics"),
                    f"Up: {up}",
                    delta=f"Down: {down}"
                )
            st.caption(f"Last updated: {market_data['timestamp']}")
        elif st.session_state.market_data_error:
            st.warning("⚠️ 无法获取实时市场数据")
            st.caption(f"原因: {st.session_state.market_data_error}")
            st.info("💡 提示: 请检查网络连接，或稍后点击\"刷新数据\"重试。您也可以先使用其他功能（如股票搜索、数据采集等）。")

        st.markdown("---")
        st.subheader(t("home.watchlist_preview", "Watchlist Preview"))

        cursor = conn.cursor()
        cursor.execute("SELECT symbol FROM watchlist")
        rows = cursor.fetchall()

        if rows:
            for row in rows:
                st.write(f"- {row['symbol']}")
        else:
            st.info(t("home.no_watchlist", "No watchlist yet. Please add in Watchlist page."))

    elif page == nav_options[1]:  # Watchlist
        st.header(t("watchlist.title", "Watchlist Management"))

        # ========== 新增：股票搜索功能 ==========
        st.subheader("🔍 " + t("watchlist.search", "Stock Search"))

        search_col1, search_col2 = st.columns([4, 1])
        with search_col1:
            search_keyword = st.text_input(
                t("watchlist.search_placeholder", "Enter stock code or name"),
                placeholder="e.g. 000001 or 平安",
                key="stock_search_input"
            )
        with search_col2:
            search_button = st.button(t("watchlist.search_btn", "Search"), type="primary")

        # 搜索结果展示
        if search_button and search_keyword:
            try:
                with st.spinner("Searching..."):
                    search_results = stock_collector.search_stock(search_keyword.strip())

                if not search_results.empty:
                    st.success(f"Found {len(search_results)} stocks")

                    # 展示搜索结果表格
                    for idx, row in search_results.head(20).iterrows():  # 限制显示20条
                        with st.container():
                            col1, col2, col3, col4, col5 = st.columns([1, 2, 1, 1, 1])

                            with col1:
                                st.markdown(f"**{row['code']}**")
                            with col2:
                                st.markdown(f"{row['name']}")
                            with col3:
                                price = row.get('price', 0)
                                st.markdown(f"¥{price:.2f}" if price else "N/A")
                            with col4:
                                change = row.get('change_percent', 0)
                                color = "red" if change > 0 else "green" if change < 0 else "gray"
                                st.markdown(f":{color}[{change:+.2f}%]")
                            with col5:
                                # 查看详情按钮 - 使用 session_state 存储选中的股票
                                if st.button("详情", key=f"detail_{row['code']}"):
                                    st.session_state.selected_stock = row['code']
                                    st.rerun()

                    st.markdown("---")
                else:
                    st.warning("No stocks found. Please try different keywords.")
            except Exception as e:
                st.error(f"Search failed: {str(e)}")

        st.markdown("---")

        # ========== 原有的添加自选股功能 ==========
        st.subheader(t("watchlist.add_stock", "Add Stock"))
        symbol = st.text_input(t("watchlist.enter_code", "Enter stock code"), placeholder=t("watchlist.code_placeholder", "e.g. 000001"))

        if st.button(t("watchlist.add", "Add")) and symbol:
            try:
                cursor = conn.cursor()
                cursor.execute("INSERT OR IGNORE INTO watchlist (symbol) VALUES (?)", (symbol.strip(),))
                conn.commit()
                st.success(t("watchlist.add_success", "Added {symbol}", symbol=symbol))
                st.rerun()
            except Exception as e:
                st.error(t("watchlist.add_fail", "Failed: {error}", error=str(e)))

        st.markdown("---")
        st.subheader(t("watchlist.my_watchlist", "My Watchlist"))

        cursor = conn.cursor()
        cursor.execute("SELECT symbol FROM watchlist")
        rows = cursor.fetchall()

        if rows:
            for row in rows:
                col1, col2 = st.columns([3, 1])
                with col1:
                    st.write(f"**{row['symbol']}**")
                with col2:
                    if st.button(t("watchlist.delete", "Delete"), key=f"del_{row['symbol']}"):
                        cursor = conn.cursor()
                        cursor.execute("DELETE FROM watchlist WHERE symbol = ?", (row['symbol'],))
                        conn.commit()
                        st.success(t("watchlist.delete_success", "Deleted {symbol}", symbol=row['symbol']))
                        st.rerun()
        else:
            st.info(t("watchlist.no_watchlist", "No watchlist yet"))

    elif page == nav_options[2]:  # Alert Config
        render_alert_config_page(conn)

    elif page == nav_options[3]:  # Notifications
        render_notifications_page(conn)

        # Demo button for testing
        st.markdown("---")
        st.subheader(t("notification.test_function", "Test Function"))
        if st.button(t("notification.add_test_notification", "Add Test Notification")):
            add_demo_notification(conn)
            st.rerun()

    elif page == nav_options[4]:  # Data
        st.header(t("data.title", "Data Management"))

        st.subheader("Database Statistics")

        cursor = conn.cursor()

        cursor.execute("SELECT COUNT(*) FROM stocks")
        stock_count = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM watchlist")
        watchlist_count = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM news")
        news_count = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM notifications")
        notification_count = cursor.fetchone()[0]

        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("Stocks", stock_count)
        with col2:
            st.metric("Watchlist", watchlist_count)
        with col3:
            st.metric("News", news_count)
        with col4:
            st.metric("Notifications", notification_count)

        st.markdown("---")

        # ========== 数据采集功能 ==========
        st.subheader("📥 " + t("data.collection", "Data Collection"))

        # 1. 采集股票列表
        col1, col2 = st.columns(2)
        with col1:
            if st.button("📊 " + t("data.collect_stock_list", "Collect Stock List"), type="primary", key="collect_stock_list"):
                try:
                    with st.spinner(t("data.collecting_stock_list", "Collecting stock list...")):
                        stock_list = stock_collector.get_stock_list()

                    # 存入数据库
                    cursor = conn.cursor()
                    inserted = 0
                    for _, row in stock_list.iterrows():
                        try:
                            cursor.execute('''
                                INSERT OR REPLACE INTO stocks (symbol, name, industry, market)
                                VALUES (?, ?, ?, ?)
                            ''', (row['code'], row['name'], row.get('industry', ''), row.get('market', '')))
                            inserted += 1
                        except:
                            pass

                    conn.commit()
                    st.success(t("data.stock_list_success", "Successfully collected {count} stocks, {inserted} inserted", count=len(stock_list), inserted=inserted))
                    st.rerun()
                except Exception as e:
                    st.error(t("data.collect_failed", "Collection failed: {error}", error=str(e)))
                    st.info(t("data.check_network", "Please check your network connection"))

        with col2:
            st.caption(t("data.stock_list_desc", "Get all A-share stock list, including code, name, industry, etc."))

        st.markdown("---")

        # 2. 采集单只股票K线
        st.subheader("📈 " + t("data.collect_kline", "Collect K-Line Data"))

        kline_col1, kline_col2, kline_col3 = st.columns([2, 2, 1])
        with kline_col1:
            kline_symbol = st.text_input(
                t("data.stock_code", "Stock Code"),
                placeholder=t("watchlist.code_placeholder", "e.g. 000001"),
                key="kline_symbol_input"
            )
        with kline_col2:
            kline_days = st.selectbox(
                t("data.collect_days", "Collection Days"),
                [30, 60, 90, 180, 365],
                index=2,
                key="kline_days_select"
            )
        with kline_col3:
            st.write("")  # 占位
            collect_kline_btn = st.button(t("data.collect_btn", "Collect"), type="primary", key="collect_kline_btn")

        if collect_kline_btn and kline_symbol:
            try:
                with st.spinner(t("data.collecting_kline", "Collecting K-line data for {symbol}...", symbol=kline_symbol)):
                    end_date = datetime.now().strftime('%Y%m%d')
                    start_date = (datetime.now() - timedelta(days=kline_days)).strftime('%Y%m%d')

                    kline_df = stock_collector.get_history_kline(
                        symbol=kline_symbol.strip(),
                        period='daily',
                        start_date=start_date,
                        end_date=end_date,
                        adjust='qfq'
                    )

                if not kline_df.empty:
                    # 存入数据库
                    cursor = conn.cursor()
                    inserted = 0
                    for _, row in kline_df.iterrows():
                        try:
                            cursor.execute('''
                                INSERT OR REPLACE INTO quotes
                                (symbol, trade_date, open, close, high, low, volume, amount)
                                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                            ''', (
                                kline_symbol.strip(),
                                row['date'].strftime('%Y-%m-%d') if hasattr(row['date'], 'strftime') else str(row['date'])[:10],
                                row.get('open', 0),
                                row.get('close', 0),
                                row.get('high', 0),
                                row.get('low', 0),
                                row.get('volume', 0),
                                row.get('amount', 0)
                            ))
                            inserted += 1
                        except Exception as e:
                            pass

                    conn.commit()
                    st.success(t("data.kline_success", "Successfully collected {count} K-line records, {inserted} inserted", count=len(kline_df), inserted=inserted))

                    # 显示采集的数据预览
                    with st.expander(t("data.preview_data", "Preview Collected Data")):
                        st.dataframe(kline_df.head(10))
                else:
                    st.warning(t("data.no_kline_data", "No K-line data found for {symbol}", symbol=kline_symbol))
            except Exception as e:
                st.error(t("data.collect_failed", "Collection failed: {error}", error=str(e)))
                st.info(t("data.check_code_retry", "Please check if the stock code is correct, or try again later"))

        # 3. 批量采集自选股K线
        st.markdown("---")
        st.subheader("📊 " + t("data.batch_collect", "Batch Collect Watchlist K-Line"))

        if st.button(t("data.batch_collect_btn", "Batch Collect Watchlist K-Line (90 days)"), key="batch_collect_btn"):
            cursor = conn.cursor()
            cursor.execute("SELECT symbol FROM watchlist")
            watchlist = cursor.fetchall()

            if watchlist:
                progress_bar = st.progress(0)
                status_text = st.empty()

                success_count = 0
                fail_count = 0

                for i, row in enumerate(watchlist):
                    symbol = row['symbol']
                    status_text.text(t("data.collecting_progress", "Collecting: {symbol} ({current}/{total})", symbol=symbol, current=i+1, total=len(watchlist)))

                    try:
                        end_date = datetime.now().strftime('%Y%m%d')
                        start_date = (datetime.now() - timedelta(days=90)).strftime('%Y%m%d')

                        kline_df = stock_collector.get_history_kline(
                            symbol=symbol,
                            period='daily',
                            start_date=start_date,
                            end_date=end_date,
                            adjust='qfq'
                        )

                        if not kline_df.empty:
                            for _, krow in kline_df.iterrows():
                                try:
                                    cursor.execute('''
                                        INSERT OR REPLACE INTO quotes
                                        (symbol, trade_date, open, close, high, low, volume, amount)
                                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                                    ''', (
                                        symbol,
                                        krow['date'].strftime('%Y-%m-%d') if hasattr(krow['date'], 'strftime') else str(krow['date'])[:10],
                                        krow.get('open', 0),
                                        krow.get('close', 0),
                                        krow.get('high', 0),
                                        krow.get('low', 0),
                                        krow.get('volume', 0),
                                        krow.get('amount', 0)
                                    ))
                                except:
                                    pass
                            success_count += 1
                    except:
                        fail_count += 1

                    progress_bar.progress((i + 1) / len(watchlist))

                conn.commit()
                status_text.empty()
                st.success(t("data.batch_collect_result", "Batch collection completed! Success: {success}, Failed: {fail}", success=success_count, fail=fail_count))
                st.rerun()
            else:
                st.info(t("data.empty_watchlist", "Watchlist is empty, please add stocks to watchlist first"))

    elif page == nav_options[5]:  # Technical Analysis
        st.header(t("tech_analysis.title", "Technical Analysis"))

        # Create tabs for different indicators
        tab1, tab2 = st.tabs(["Bollinger Bands", "KDJ Indicator"])

        # ========== Bollinger Bands Tab ==========
        with tab1:
            st.subheader("Bollinger Bands Analysis")

            # Bollinger Bands parameters
            st.sidebar.subheader(t("tech_analysis.bollinger.title", "Bollinger Bands Parameters"))
            n_period = st.sidebar.slider(t("tech_analysis.bollinger.ma_period", "MA Period (N)"), min_value=5, max_value=50, value=20, step=1, key="bb_n")
            p_std = st.sidebar.slider(t("tech_analysis.bollinger.std_multiplier", "Std Dev Multiplier (P)"), min_value=1.0, max_value=3.0, value=2.0, step=0.1, key="bb_p")

            # Stock selection
            col1, col2 = st.columns([2, 1])
            with col1:
                bb_symbol = st.text_input(t("alert.stock_code", "Stock Code"), placeholder=t("watchlist.code_placeholder", "e.g. 000001"), key="bb_symbol")
            with col2:
                bb_days = st.selectbox(t("tech_analysis.bollinger.time_range", "Time Range"), [30, 60, 90, 180, 365], index=2, key="bb_days")

            if bb_symbol:
                try:
                    # Query quotes data from database
                    end_date = datetime.now().strftime('%Y-%m-%d')
                    start_date = (datetime.now() - timedelta(days=bb_days)).strftime('%Y-%m-%d')

                    cursor = conn.cursor()
                    cursor.execute('''
                        SELECT trade_date, open, close, high, low, volume
                        FROM quotes
                        WHERE symbol = ? AND trade_date >= ? AND trade_date <= ?
                        ORDER BY trade_date
                    ''', (bb_symbol.strip(), start_date, end_date))

                    rows = cursor.fetchall()

                    if rows:
                        # Convert to DataFrame
                        df = pd.DataFrame(rows, columns=['trade_date', 'open', 'close', 'high', 'low', 'volume'])
                        df['trade_date'] = pd.to_datetime(df['trade_date'])
                        df = df.set_index('trade_date')

                        # Ensure numeric columns
                        for col in ['open', 'close', 'high', 'low', 'volume']:
                            df[col] = pd.to_numeric(df[col], errors='coerce')

                        # Calculate Bollinger Bands
                        bollinger_analyzer = BollingerBandsAnalyzer()
                        bollinger_result = bollinger_analyzer.calculate(df, n=n_period, p=p_std)

                        # Merge results
                        df = df.join(bollinger_result)

                        # Detect breakthrough signals
                        df['upper_breakthrough'] = df['close'] > df['upper_band']
                        df['lower_breakthrough'] = df['close'] < df['lower_band']

                        # Create the chart
                        fig = make_subplots(
                            rows=2, cols=1,
                            shared_xaxes=True,
                            vertical_spacing=0.03,
                            row_heights=[0.7, 0.3],
                            subplot_titles=('K-Line with Bollinger Bands', 'Volume')
                        )

                        # Add Candlestick chart
                        fig.add_trace(
                            go.Candlestick(
                                x=df.index,
                                open=df['open'],
                                high=df['high'],
                                low=df['low'],
                                close=df['close'],
                                name='K-Line',
                                increasing_line_color='red',
                                decreasing_line_color='green'
                            ),
                            row=1, col=1
                        )

                        # Add Upper Band
                        fig.add_trace(
                            go.Scatter(
                                x=df.index,
                                y=df['upper_band'],
                                name='Upper Band',
                                line=dict(color='rgba(200,50,50,0.8)', width=1.5),
                                showlegend=True
                            ),
                            row=1, col=1
                        )

                        # Add Middle Band (MA)
                        fig.add_trace(
                            go.Scatter(
                                x=df.index,
                                y=df['middle_band'],
                                name='Middle Band (MA)',
                                line=dict(color='rgba(100,100,100,0.8)', width=1.5, dash='dash'),
                                showlegend=True
                            ),
                            row=1, col=1
                        )

                        # Add Lower Band with fill to create the band area
                        fig.add_trace(
                            go.Scatter(
                                x=df.index,
                                y=df['lower_band'],
                                name='Lower Band',
                                line=dict(color='rgba(50,200,50,0.8)', width=1.5),
                                fill='tonexty',
                                fillcolor='rgba(100,200,100,0.15)',
                                showlegend=True
                            ),
                            row=1, col=1
                        )

                        # Add breakthrough signals - Upper breakthrough
                        upper_breaks = df[df['upper_breakthrough']]
                        if not upper_breaks.empty:
                            fig.add_trace(
                                go.Scatter(
                                    x=upper_breaks.index,
                                    y=upper_breaks['close'],
                                    mode='markers',
                                    marker=dict(
                                        symbol='triangle-up',
                                        size=12,
                                        color='red',
                                        line=dict(color='darkred', width=1)
                                    ),
                                    name='Upper Breakthrough',
                                    showlegend=True
                                ),
                                row=1, col=1
                            )

                        # Add breakthrough signals - Lower breakthrough
                        lower_breaks = df[df['lower_breakthrough']]
                        if not lower_breaks.empty:
                            fig.add_trace(
                                go.Scatter(
                                    x=lower_breaks.index,
                                    y=lower_breaks['close'],
                                    mode='markers',
                                    marker=dict(
                                        symbol='triangle-down',
                                        size=12,
                                        color='green',
                                        line=dict(color='darkgreen', width=1)
                                    ),
                                    name='Lower Breakthrough',
                                    showlegend=True
                                ),
                                row=1, col=1
                            )

                        # Add Volume bar chart
                        colors = ['red' if df['close'].iloc[i] >= df['open'].iloc[i] else 'green'
                                  for i in range(len(df))]
                        fig.add_trace(
                            go.Bar(
                                x=df.index,
                                y=df['volume'],
                                name='Volume',
                                marker_color=colors,
                                opacity=0.7
                            ),
                            row=2, col=1
                        )

                        # Update layout
                        fig.update_layout(
                            title=f'{bb_symbol} - Bollinger Bands Analysis',
                            xaxis_rangeslider_visible=False,
                            height=700,
                            legend=dict(
                                orientation="h",
                                yanchor="bottom",
                                y=1.02,
                                xanchor="right",
                                x=1
                            ),
                            hovermode='x unified'
                        )

                        # Update axes
                        fig.update_xaxes(title_text="Date", row=2, col=1)
                        fig.update_yaxes(title_text="Price", row=1, col=1)
                        fig.update_yaxes(title_text="Volume", row=2, col=1)

                        # Display the chart
                        st.plotly_chart(fig, use_container_width=True)

                        # Display statistics
                        st.markdown("---")
                        st.subheader("Bollinger Bands Statistics")

                        latest = df.iloc[-1]
                        col1, col2, col3, col4 = st.columns(4)

                        with col1:
                            st.metric("Upper Band", f"{latest['upper_band']:.2f}")
                        with col2:
                            st.metric("Middle Band (MA)", f"{latest['middle_band']:.2f}")
                        with col3:
                            st.metric("Lower Band", f"{latest['lower_band']:.2f}")
                        with col4:
                            st.metric("Bandwidth (%)", f"{latest['bandwidth']:.2f}" if pd.notna(latest['bandwidth']) else "N/A")

                        col5, col6, col7 = st.columns(3)
                        with col5:
                            st.metric("%B", f"{latest['percent_b']:.2f}" if pd.notna(latest['percent_b']) else "N/A")
                        with col6:
                            st.metric("Current Price", f"{latest['close']:.2f}")
                        with col7:
                            # Determine position relative to bands
                            if latest['close'] > latest['upper_band']:
                                position = "Above Upper Band"
                            elif latest['close'] < latest['lower_band']:
                                position = "Below Lower Band"
                            elif latest['close'] > latest['middle_band']:
                                position = "Above Middle Band"
                            else:
                                position = "Below Middle Band"
                            st.metric("Position", position)

                        # Signal interpretation
                        st.markdown("---")
                        st.subheader("Signal Interpretation")

                        signal_text = []
                        if latest['close'] > latest['upper_band']:
                            signal_text.append("**Upper Breakthrough**: Price has broken above the upper band, indicating potential overbought condition or strong upward momentum.")
                        elif latest['close'] < latest['lower_band']:
                            signal_text.append("**Lower Breakthrough**: Price has broken below the lower band, indicating potential oversold condition or strong downward momentum.")

                        # Check bandwidth for squeeze
                        if pd.notna(latest['bandwidth']):
                            avg_bandwidth = df['bandwidth'].dropna().mean()
                            if latest['bandwidth'] < avg_bandwidth * 0.5:
                                signal_text.append("**Band Squeeze**: Bandwidth is narrowing significantly, which may indicate an upcoming breakout.")
                            elif latest['bandwidth'] > avg_bandwidth * 1.5:
                                signal_text.append("**Band Expansion**: Bandwidth is widening significantly, indicating increased volatility.")

                        if signal_text:
                            for signal in signal_text:
                                st.info(signal)
                        else:
                            st.info("Price is within normal Bollinger Bands range. No significant signals detected.")

                        # Recent breakthroughs table
                        recent_breaks = df[(df['upper_breakthrough']) | (df['lower_breakthrough'])].tail(10)
                        if not recent_breaks.empty:
                            st.markdown("---")
                            st.subheader("Recent Breakthrough Signals")
                            break_df = recent_breaks[['close', 'upper_band', 'lower_band', 'upper_breakthrough', 'lower_breakthrough']].copy()
                            break_df = break_df.reset_index()
                            break_df['trade_date'] = break_df['trade_date'].dt.strftime('%Y-%m-%d')
                            break_df['Signal Type'] = break_df.apply(
                                lambda x: 'Upper Breakthrough' if x['upper_breakthrough'] else 'Lower Breakthrough', axis=1)
                            break_df = break_df[['trade_date', 'close', 'upper_band', 'lower_band', 'Signal Type']]
                            break_df.columns = ['Date', 'Close', 'Upper Band', 'Lower Band', 'Signal Type']
                            st.dataframe(break_df, use_container_width=True)

                    else:
                        st.warning(f"No data found for stock code: {bb_symbol}")
                        st.info("Please make sure the stock data has been collected. You can collect data using the data collection module.")

                except Exception as e:
                    st.error(f"Error analyzing stock: {e}")
                    st.exception(e)
            else:
                st.info("Please enter a stock code to view Bollinger Bands analysis.")

                # Display explanation
                st.markdown("---")
                st.subheader("About Bollinger Bands")
                st.markdown("""
                **Bollinger Bands** are a technical analysis tool defined by a set of trendlines plotted two standard deviations (positively and negatively) away from a simple moving average (SMA) of a security's price.

                **Components:**
                - **Middle Band**: N-period simple moving average (SMA)
                - **Upper Band**: Middle Band + P x Standard Deviation
                - **Lower Band**: Middle Band - P x Standard Deviation

                **Interpretation:**
                - When the price touches the **upper band**, it may indicate an **overbought** condition
                - When the price touches the **lower band**, it may indicate an **oversold** condition
                - **Band squeeze** (narrow bands) often precedes a significant price movement
                - **Band expansion** (wide bands) indicates increased volatility

                **Default Parameters:**
                - N (MA Period): 20
                - P (Standard Deviation): 2
                """)

        # ========== KDJ Tab ==========
        with tab2:
            st.subheader("KDJ Indicator Analysis")

            # KDJ parameters
            st.sidebar.subheader(t("tech_analysis.kdj.title", "KDJ Parameters"))
            n_param = st.sidebar.number_input(t("tech_analysis.kdj.n_rsv", "N (RSV Period)"), min_value=1, max_value=50, value=9, key="kdj_n")
            m1_param = st.sidebar.number_input(t("tech_analysis.kdj.m1_k", "M1 (K Smooth)"), min_value=1, max_value=20, value=3, key="kdj_m1")
            m2_param = st.sidebar.number_input(t("tech_analysis.kdj.m2_d", "M2 (D Smooth)"), min_value=1, max_value=20, value=3, key="kdj_m2")

            # Stock selection
            col1, col2 = st.columns([2, 1])
            with col1:
                kdj_symbol = st.text_input(t("alert.stock_code", "Stock Code"), placeholder=t("watchlist.code_placeholder", "e.g. 000001"), key="kdj_symbol")
            with col2:
                kdj_days = st.number_input("Days to Display", min_value=30, max_value=365, value=120, key="kdj_days")

            if st.button(t("tech_analysis.analyze", "Analyze") + " KDJ", key="kdj_analyze_btn") and kdj_symbol:
                symbol = kdj_symbol.strip()

                # Get quotes data from database
                try:
                    cursor = conn.cursor()
                    end_date = datetime.now().strftime('%Y-%m-%d')
                    start_date = (datetime.now() - timedelta(days=kdj_days)).strftime('%Y-%m-%d')

                    cursor.execute('''
                        SELECT trade_date, open, close, high, low, volume
                        FROM quotes
                        WHERE symbol = ? AND trade_date >= ? AND trade_date <= ?
                        ORDER BY trade_date
                    ''', (symbol, start_date, end_date))

                    rows = cursor.fetchall()

                    if not rows:
                        st.warning(f"No data found for {symbol}. Please collect data first.")
                    else:
                        # Build DataFrame
                        df = pd.DataFrame(rows, columns=['trade_date', 'open', 'close', 'high', 'low', 'volume'])
                        df['trade_date'] = pd.to_datetime(df['trade_date'])
                        df = df.set_index('trade_date')

                        # Calculate KDJ indicator
                        kdj_analyzer = KDJAnalyzer()
                        kdj_result = kdj_analyzer.calculate(df, n=n_param, m1=m1_param, m2=m2_param)

                        # Merge data
                        df_combined = df.join(kdj_result)

                        # Create subplots: K-Line on top, KDJ below
                        fig = make_subplots(
                            rows=2, cols=1,
                            row_heights=[0.7, 0.3],
                            shared_xaxes=True,
                            vertical_spacing=0.03,
                            subplot_titles=('K-Line Chart', 'KDJ Indicator')
                        )

                        # K-Line chart
                        fig.add_trace(
                            go.Candlestick(
                                x=df_combined.index,
                                open=df_combined['open'],
                                high=df_combined['high'],
                                low=df_combined['low'],
                                close=df_combined['close'],
                                name='K-Line',
                                increasing_line_color='red',
                                decreasing_line_color='green'
                            ),
                            row=1, col=1
                        )

                        # KDJ - K line (blue)
                        fig.add_trace(
                            go.Scatter(
                                x=df_combined.index,
                                y=df_combined['k'],
                                name='K',
                                line=dict(color='#1E90FF', width=1.5)
                            ),
                            row=2, col=1
                        )

                        # KDJ - D line (orange)
                        fig.add_trace(
                            go.Scatter(
                                x=df_combined.index,
                                y=df_combined['d'],
                                name='D',
                                line=dict(color='#FFA500', width=1.5)
                            ),
                            row=2, col=1
                        )

                        # KDJ - J line (purple)
                        fig.add_trace(
                            go.Scatter(
                                x=df_combined.index,
                                y=df_combined['j'],
                                name='J',
                                line=dict(color='#9932CC', width=1.5)
                            ),
                            row=2, col=1
                        )

                        # Overbought/oversold lines
                        fig.add_hline(
                            y=80, line_dash="dash", line_color="red",
                            annotation_text="Overbought (80)",
                            annotation_position="right",
                            row=2, col=1
                        )
                        fig.add_hline(
                            y=20, line_dash="dash", line_color="green",
                            annotation_text="Oversold (20)",
                            annotation_position="right",
                            row=2, col=1
                        )

                        # Middle line
                        fig.add_hline(
                            y=50, line_dash="dot", line_color="gray",
                            row=2, col=1
                        )

                        # Golden cross signals
                        golden_cross = df_combined[df_combined['signal'] == 1]
                        if not golden_cross.empty:
                            fig.add_trace(
                                go.Scatter(
                                    x=golden_cross.index,
                                    y=golden_cross['k'],
                                    mode='markers',
                                    marker=dict(
                                        symbol='triangle-up',
                                        size=12,
                                        color='gold',
                                        line=dict(width=1, color='black')
                                    ),
                                    name='Golden Cross',
                                    showlegend=True
                                ),
                                row=2, col=1
                            )

                        # Death cross signals
                        death_cross = df_combined[df_combined['signal'] == -1]
                        if not death_cross.empty:
                            fig.add_trace(
                                go.Scatter(
                                    x=death_cross.index,
                                    y=death_cross['k'],
                                    mode='markers',
                                    marker=dict(
                                        symbol='triangle-down',
                                        size=12,
                                        color='cyan',
                                        line=dict(width=1, color='black')
                                    ),
                                    name='Death Cross',
                                    showlegend=True
                                ),
                                row=2, col=1
                            )

                        # Update layout
                        fig.update_layout(
                            title=f'{symbol} - KDJ Technical Analysis',
                            xaxis_rangeslider_visible=False,
                            height=700,
                            legend=dict(
                                orientation="h",
                                yanchor="bottom",
                                y=1.02,
                                xanchor="right",
                                x=1
                            ),
                            hovermode='x unified'
                        )

                        # Update axis labels
                        fig.update_yaxes(title_text="Price", row=1, col=1)
                        fig.update_yaxes(title_text="KDJ Value", row=2, col=1)
                        fig.update_xaxes(title_text="Date", row=2, col=1)

                        # Display chart
                        st.plotly_chart(fig, use_container_width=True)

                        # Display latest KDJ values
                        st.subheader("Latest KDJ Values")
                        latest = df_combined.iloc[-1]

                        col1, col2, col3, col4 = st.columns(4)
                        with col1:
                            k_value = latest['k']
                            st.metric("K Value", f"{k_value:.2f}" if pd.notna(k_value) else "N/A")
                        with col2:
                            d_value = latest['d']
                            st.metric("D Value", f"{d_value:.2f}" if pd.notna(d_value) else "N/A")
                        with col3:
                            j_value = latest['j']
                            st.metric("J Value", f"{j_value:.2f}" if pd.notna(j_value) else "N/A")
                        with col4:
                            signal_val = int(latest['signal']) if pd.notna(latest['signal']) else 0
                            signal_text = "Golden Cross" if signal_val == 1 else ("Death Cross" if signal_val == -1 else "No Signal")
                            st.metric("Signal", signal_text)

                        # Signal statistics
                        st.subheader("Signal Statistics")
                        golden_count = len(golden_cross)
                        death_count = len(death_cross)

                        col1, col2 = st.columns(2)
                        with col1:
                            st.metric("Golden Cross Count", golden_count)
                        with col2:
                            st.metric("Death Cross Count", death_count)

                        # Market analysis
                        st.subheader("Market Analysis")
                        if k_value > 80 and d_value > 80:
                            st.warning("Current Status: OVERBOUGHT - Price may pull back")
                        elif k_value < 20 and d_value < 20:
                            st.success("Current Status: OVERSOLD - Price may rebound")
                        else:
                            st.info("Current Status: NEUTRAL - No extreme conditions")

                except Exception as e:
                    st.error(f"Analysis failed: {e}")

    elif page == nav_options[6]:  # Stock Detail
        st.header(t("stock_detail.title", "Stock Detail"))

        # 检查是否有选中的股票
        selected_stock = st.session_state.get('selected_stock', None)

        # 股票代码输入
        col1, col2 = st.columns([3, 1])
        with col1:
            detail_symbol = st.text_input(
                t("stock_detail.enter_code", "Enter stock code"),
                value=selected_stock if selected_stock else "",
                placeholder="e.g. 000001"
            )
        with col2:
            if st.button(t("stock_detail.clear", "Clear"), key="clear_detail"):
                st.session_state.selected_stock = None
                st.rerun()

        if detail_symbol:
            detail_symbol = detail_symbol.strip()

            try:
                # 获取股票信息
                with st.spinner("Loading stock data..."):
                    stock_info = stock_collector.get_stock_info(detail_symbol)
                    realtime_quote = stock_collector.get_realtime_quote(detail_symbol)

                if stock_info and stock_info.get('name'):
                    # ========== 基本信息卡片 ==========
                    st.subheader(f"📊 {stock_info['name']} ({detail_symbol})")

                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.markdown(f"**行业:** {stock_info.get('industry', 'N/A')}")
                        st.markdown(f"**上市日期:** {stock_info.get('list_date', 'N/A')}")
                    with col2:
                        market_cap = stock_info.get('total_market_value', 0)
                        st.markdown(f"**总市值:** {market_cap/1e8:.2f}亿" if market_cap else "**总市值:** N/A")
                        circ_cap = stock_info.get('circulating_market_value', 0)
                        st.markdown(f"**流通市值:** {circ_cap/1e8:.2f}亿" if circ_cap else "**流通市值:** N/A")
                    with col3:
                        st.markdown(f"**市盈率(PE):** {stock_info.get('pe_ratio', 0):.2f}")
                        st.markdown(f"**市净率(PB):** {stock_info.get('pb_ratio', 0):.2f}")

                    st.markdown("---")

                    # ========== 实时行情卡片 ==========
                    st.subheader("📈 " + t("stock_detail.realtime", "Real-time Quote"))

                    if realtime_quote:
                        price = realtime_quote.get('price', 0)
                        change_pct = realtime_quote.get('change_percent', 0)
                        change_amt = realtime_quote.get('change_amount', 0)

                        # 主要价格指标
                        metric_col1, metric_col2, metric_col3 = st.columns(3)
                        with metric_col1:
                            st.metric(
                                "最新价",
                                f"¥{price:.2f}",
                                delta=f"{change_pct:+.2f}% ({change_amt:+.2f})"
                            )
                        with metric_col2:
                            st.metric("今开", f"¥{realtime_quote.get('open', 0):.2f}")
                            st.metric("昨收", f"¥{realtime_quote.get('prev_close', 0):.2f}")
                        with metric_col3:
                            st.metric("最高", f"¥{realtime_quote.get('high', 0):.2f}")
                            st.metric("最低", f"¥{realtime_quote.get('low', 0):.2f}")

                        # 成交信息
                        vol_col1, vol_col2 = st.columns(2)
                        with vol_col1:
                            volume = realtime_quote.get('volume', 0)
                            st.markdown(f"**成交量:** {volume/1e4:.2f}万手")
                        with vol_col2:
                            amount = realtime_quote.get('amount', 0)
                            st.markdown(f"**成交额:** {amount/1e8:.2f}亿")

                        # 更新时间
                        st.caption(f"更新时间: {realtime_quote.get('timestamp', 'N/A')}")

                    st.markdown("---")

                    # ========== K线图表区域 ==========
                    st.subheader("📊 " + t("stock_detail.kline", "K-Line Chart"))

                    kline_period = st.select_slider(
                        "时间范围",
                        options=[30, 60, 90, 180, 365],
                        value=90,
                        key="detail_kline_days"
                    )

                    try:
                        with st.spinner("Loading K-line data..."):
                            kline_df = stock_collector.get_history_kline(
                                symbol=detail_symbol,
                                period='daily',
                                start_date=(datetime.now() - timedelta(days=kline_period)).strftime('%Y%m%d'),
                                end_date=datetime.now().strftime('%Y%m%d')
                            )

                        if not kline_df.empty:
                            # 创建K线图
                            fig = go.Figure(data=[
                                go.Candlestick(
                                    x=kline_df['date'],
                                    open=kline_df['open'],
                                    high=kline_df['high'],
                                    low=kline_df['low'],
                                    close=kline_df['close'],
                                    name='K-Line',
                                    increasing_line_color='red',
                                    decreasing_line_color='green'
                                )
                            ])

                            fig.update_layout(
                                title=f"{stock_info['name']} K-Line Chart",
                                xaxis_title="Date",
                                yaxis_title="Price",
                                height=500,
                                xaxis_rangeslider_visible=False
                            )

                            st.plotly_chart(fig, use_container_width=True)

                            # 成交量图表
                            fig_vol = go.Figure(data=[
                                go.Bar(
                                    x=kline_df['date'],
                                    y=kline_df['volume'],
                                    name='Volume',
                                    marker_color='lightblue'
                                )
                            ])
                            fig_vol.update_layout(
                                title="Volume",
                                xaxis_title="Date",
                                yaxis_title="Volume",
                                height=200
                            )
                            st.plotly_chart(fig_vol, use_container_width=True)
                        else:
                            st.info("No K-line data available")

                    except Exception as e:
                        st.warning(f"Failed to load K-line data: {str(e)}")

                    # ========== 添加到自选按钮 ==========
                    if st.button("➕ 添加到自选", key="add_to_watchlist_from_detail"):
                        try:
                            cursor = conn.cursor()
                            cursor.execute("INSERT OR IGNORE INTO watchlist (symbol) VALUES (?)", (detail_symbol,))
                            conn.commit()
                            st.success(f"已将 {detail_symbol} 添加到自选")
                        except Exception as e:
                            st.error(f"添加失败: {str(e)}")

                else:
                    st.warning(f"未找到股票 {detail_symbol} 的信息")

            except Exception as e:
                st.error(f"加载股票数据失败: {str(e)}")
                st.info("请检查股票代码是否正确，或稍后重试")
        else:
            st.info("请输入股票代码或在搜索结果中点击\"详情\"查看股票信息")

    st.sidebar.markdown("---")
    st.sidebar.caption(f"{t('common.version', 'Version')}: 1.0.0")
    st.sidebar.caption(f"{t('common.updated', 'Updated')}: {datetime.now().strftime('%Y-%m-%d')}")

if __name__ == "__main__":
    main()
