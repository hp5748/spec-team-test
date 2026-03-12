"""
预警配置存储模块
负责预警配置和预警历史的存储与查询
"""
import logging
from datetime import datetime
from typing import List, Optional

from .database import Database
from ..models.alert_config import AlertConfig, AlertType, AlertStatus
from ..models.alert_history import AlertHistory

logger = logging.getLogger(__name__)


class AlertRepository:
    """预警配置数据仓库类"""

    def __init__(self, db: Database):
        """
        初始化预警配置数据仓库

        Args:
            db: 数据库实例
        """
        self.db = db

    def create(self, alert: AlertConfig) -> int:
        """
        创建预警配置

        Args:
            alert: 预警配置对象

        Returns:
            int: 新创建的记录 ID
        """
        sql = '''
            INSERT INTO alert_configs
            (symbol, alert_type, threshold, status, check_frequency,
             cooldown_period, expire_at, note, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        '''
        now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        expire_at_str = None
        if alert.expire_at:
            expire_at_str = alert.expire_at.strftime('%Y-%m-%d %H:%M:%S')

        params = (
            alert.symbol,
            alert.alert_type.value,
            alert.threshold,
            alert.status.value,
            alert.check_frequency,
            alert.cooldown_period,
            expire_at_str,
            alert.note,
            now,
            now
        )

        try:
            self.db.execute(sql, params)
            # 获取最后插入的 ID
            result = self.db.query_one('SELECT last_insert_rowid() as id')
            alert_id = result['id'] if result else 0
            alert.id = alert_id
            alert.created_at = datetime.now()
            alert.updated_at = datetime.now()
            logger.info(f"创建预警配置: ID={alert_id}, 股票={alert.symbol}, "
                        f"类型={alert.alert_type.value}")
            return alert_id
        except Exception as e:
            logger.error(f"创建预警配置失败: {e}")
            raise

    def get_by_id(self, alert_id: int) -> Optional[AlertConfig]:
        """
        根据 ID 获取预警配置

        Args:
            alert_id: 预警配置 ID

        Returns:
            Optional[AlertConfig]: 预警配置对象，不存在时返回 None
        """
        sql = '''
            SELECT id, symbol, alert_type, threshold, status,
                   check_frequency, cooldown_period, expire_at, note,
                   created_at, updated_at
            FROM alert_configs
            WHERE id = ?
        '''

        try:
            result = self.db.query_one(sql, (alert_id,))
            if result is None:
                return None
            return self._row_to_alert_config(result)
        except Exception as e:
            logger.error(f"获取预警配置失败: ID={alert_id}, 错误: {e}")
            return None

    def get_enabled(self) -> List[AlertConfig]:
        """
        获取所有启用的预警配置

        Returns:
            List[AlertConfig]: 启用的预警配置列表
        """
        sql = '''
            SELECT id, symbol, alert_type, threshold, status,
                   check_frequency, cooldown_period, expire_at, note,
                   created_at, updated_at
            FROM alert_configs
            WHERE status = ?
            ORDER BY created_at DESC
        '''

        try:
            results = self.db.query(sql, (AlertStatus.ACTIVE.value,))
            return [self._row_to_alert_config(row) for row in results]
        except Exception as e:
            logger.error(f"获取启用预警配置失败: {e}")
            return []

    def get_all(self) -> List[AlertConfig]:
        """
        获取所有预警配置

        Returns:
            List[AlertConfig]: 所有预警配置列表
        """
        sql = '''
            SELECT id, symbol, alert_type, threshold, status,
                   check_frequency, cooldown_period, expire_at, note,
                   created_at, updated_at
            FROM alert_configs
            ORDER BY created_at DESC
        '''

        try:
            results = self.db.query(sql)
            return [self._row_to_alert_config(row) for row in results]
        except Exception as e:
            logger.error(f"获取所有预警配置失败: {e}")
            return []

    def get_by_symbol(self, symbol: str) -> List[AlertConfig]:
        """
        根据股票代码获取预警配置

        Args:
            symbol: 股票代码

        Returns:
            List[AlertConfig]: 该股票的预警配置列表
        """
        sql = '''
            SELECT id, symbol, alert_type, threshold, status,
                   check_frequency, cooldown_period, expire_at, note,
                   created_at, updated_at
            FROM alert_configs
            WHERE symbol = ?
            ORDER BY created_at DESC
        '''

        try:
            results = self.db.query(sql, (symbol,))
            return [self._row_to_alert_config(row) for row in results]
        except Exception as e:
            logger.error(f"获取股票预警配置失败: symbol={symbol}, 错误: {e}")
            return []

    def update(self, alert: AlertConfig) -> bool:
        """
        更新预警配置

        Args:
            alert: 预警配置对象（必须包含 id）

        Returns:
            bool: 更新成功返回 True，否则返回 False
        """
        if alert.id is None:
            logger.error("更新预警配置失败: 缺少 ID")
            return False

        sql = '''
            UPDATE alert_configs
            SET symbol = ?, alert_type = ?, threshold = ?, status = ?,
                check_frequency = ?, cooldown_period = ?, expire_at = ?,
                note = ?, updated_at = ?
            WHERE id = ?
        '''
        now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        expire_at_str = None
        if alert.expire_at:
            expire_at_str = alert.expire_at.strftime('%Y-%m-%d %H:%M:%S')

        params = (
            alert.symbol,
            alert.alert_type.value,
            alert.threshold,
            alert.status.value,
            alert.check_frequency,
            alert.cooldown_period,
            expire_at_str,
            alert.note,
            now,
            alert.id
        )

        try:
            rowcount = self.db.execute(sql, params)
            if rowcount > 0:
                alert.updated_at = datetime.now()
                logger.info(f"更新预警配置: ID={alert.id}")
                return True
            else:
                logger.warning(f"更新预警配置失败: ID={alert.id} 不存在")
                return False
        except Exception as e:
            logger.error(f"更新预警配置失败: {e}")
            raise

    def delete(self, alert_id: int) -> bool:
        """
        删除预警配置

        Args:
            alert_id: 预警配置 ID

        Returns:
            bool: 删除成功返回 True，否则返回 False
        """
        sql = 'DELETE FROM alert_configs WHERE id = ?'

        try:
            rowcount = self.db.execute(sql, (alert_id,))
            if rowcount > 0:
                logger.info(f"删除预警配置: ID={alert_id}")
                return True
            else:
                logger.warning(f"删除预警配置失败: ID={alert_id} 不存在")
                return False
        except Exception as e:
            logger.error(f"删除预警配置失败: {e}")
            raise

    def update_status(self, alert_id: int, status: AlertStatus) -> bool:
        """
        更新预警配置状态

        Args:
            alert_id: 预警配置 ID
            status: 新的状态

        Returns:
            bool: 更新成功返回 True，否则返回 False
        """
        sql = '''
            UPDATE alert_configs
            SET status = ?, updated_at = ?
            WHERE id = ?
        '''
        now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        try:
            rowcount = self.db.execute(sql, (status.value, now, alert_id))
            if rowcount > 0:
                logger.info(f"更新预警配置状态: ID={alert_id}, 状态={status.value}")
                return True
            else:
                logger.warning(f"更新预警配置状态失败: ID={alert_id} 不存在")
                return False
        except Exception as e:
            logger.error(f"更新预警配置状态失败: {e}")
            raise

    def _row_to_alert_config(self, row: dict) -> AlertConfig:
        """
        将数据库行转换为 AlertConfig 对象

        Args:
            row: 数据库行数据

        Returns:
            AlertConfig: 预警配置对象
        """
        expire_at = None
        if row.get('expire_at'):
            expire_at = datetime.strptime(row['expire_at'], '%Y-%m-%d %H:%M:%S')

        created_at = None
        if row.get('created_at'):
            created_at = datetime.strptime(row['created_at'], '%Y-%m-%d %H:%M:%S')

        updated_at = None
        if row.get('updated_at'):
            updated_at = datetime.strptime(row['updated_at'], '%Y-%m-%d %H:%M:%S')

        return AlertConfig(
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


class AlertHistoryRepository:
    """预警历史数据仓库类"""

    def __init__(self, db: Database):
        """
        初始化预警历史数据仓库

        Args:
            db: 数据库实例
        """
        self.db = db

    def record(self, history: AlertHistory) -> int:
        """
        记录预警触发历史

        Args:
            history: 预警历史对象

        Returns:
            int: 新创建的记录 ID
        """
        sql = '''
            INSERT INTO alert_history
            (config_id, symbol, alert_type, threshold, actual_value,
             price_at_trigger, triggered_at, notified, acknowledged,
             acknowledged_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        '''
        triggered_at_str = None
        if history.triggered_at:
            triggered_at_str = history.triggered_at.strftime(
                '%Y-%m-%d %H:%M:%S'
            )

        acknowledged_at_str = None
        if history.acknowledged_at:
            acknowledged_at_str = history.acknowledged_at.strftime(
                '%Y-%m-%d %H:%M:%S'
            )

        params = (
            history.config_id,
            history.symbol,
            history.alert_type.value,
            history.threshold,
            history.actual_value,
            history.price_at_trigger,
            triggered_at_str,
            history.notified,
            history.acknowledged,
            acknowledged_at_str
        )

        try:
            self.db.execute(sql, params)
            # 获取最后插入的 ID
            result = self.db.query_one('SELECT last_insert_rowid() as id')
            history_id = result['id'] if result else 0
            history.id = history_id
            logger.info(f"记录预警历史: ID={history_id}, 配置ID={history.config_id}, "
                        f"股票={history.symbol}")
            return history_id
        except Exception as e:
            logger.error(f"记录预警历史失败: {e}")
            raise

    def get_recent(self, limit: int = 100) -> List[AlertHistory]:
        """
        获取最近的预警历史记录

        Args:
            limit: 返回记录数量限制，默认 100 条

        Returns:
            List[AlertHistory]: 预警历史记录列表
        """
        sql = '''
            SELECT id, config_id, symbol, alert_type, threshold,
                   actual_value, price_at_trigger, triggered_at,
                   notified, acknowledged, acknowledged_at
            FROM alert_history
            ORDER BY triggered_at DESC
            LIMIT ?
        '''

        try:
            results = self.db.query(sql, (limit,))
            return [self._row_to_alert_history(row) for row in results]
        except Exception as e:
            logger.error(f"获取最近预警历史失败: {e}")
            return []

    def get_by_config_id(self, config_id: int, limit: int = 50) -> List[AlertHistory]:
        """
        根据配置 ID 获取预警历史

        Args:
            config_id: 预警配置 ID
            limit: 返回记录数量限制，默认 50 条

        Returns:
            List[AlertHistory]: 预警历史记录列表
        """
        sql = '''
            SELECT id, config_id, symbol, alert_type, threshold,
                   actual_value, price_at_trigger, triggered_at,
                   notified, acknowledged, acknowledged_at
            FROM alert_history
            WHERE config_id = ?
            ORDER BY triggered_at DESC
            LIMIT ?
        '''

        try:
            results = self.db.query(sql, (config_id, limit))
            return [self._row_to_alert_history(row) for row in results]
        except Exception as e:
            logger.error(f"获取配置预警历史失败: config_id={config_id}, 错误: {e}")
            return []

    def get_by_symbol(self, symbol: str, limit: int = 50) -> List[AlertHistory]:
        """
        根据股票代码获取预警历史

        Args:
            symbol: 股票代码
            limit: 返回记录数量限制，默认 50 条

        Returns:
            List[AlertHistory]: 预警历史记录列表
        """
        sql = '''
            SELECT id, config_id, symbol, alert_type, threshold,
                   actual_value, price_at_trigger, triggered_at,
                   notified, acknowledged, acknowledged_at
            FROM alert_history
            WHERE symbol = ?
            ORDER BY triggered_at DESC
            LIMIT ?
        '''

        try:
            results = self.db.query(sql, (symbol, limit))
            return [self._row_to_alert_history(row) for row in results]
        except Exception as e:
            logger.error(f"获取股票预警历史失败: symbol={symbol}, 错误: {e}")
            return []

    def get_unnotified(self) -> List[AlertHistory]:
        """
        获取未通知的预警历史

        Returns:
            List[AlertHistory]: 未通知的预警历史列表
        """
        sql = '''
            SELECT id, config_id, symbol, alert_type, threshold,
                   actual_value, price_at_trigger, triggered_at,
                   notified, acknowledged, acknowledged_at
            FROM alert_history
            WHERE notified = 0
            ORDER BY triggered_at DESC
        '''

        try:
            results = self.db.query(sql)
            return [self._row_to_alert_history(row) for row in results]
        except Exception as e:
            logger.error(f"获取未通知预警历史失败: {e}")
            return []

    def get_unacknowledged(self) -> List[AlertHistory]:
        """
        获取未确认的预警历史

        Returns:
            List[AlertHistory]: 未确认的预警历史列表
        """
        sql = '''
            SELECT id, config_id, symbol, alert_type, threshold,
                   actual_value, price_at_trigger, triggered_at,
                   notified, acknowledged, acknowledged_at
            FROM alert_history
            WHERE acknowledged = 0
            ORDER BY triggered_at DESC
        '''

        try:
            results = self.db.query(sql)
            return [self._row_to_alert_history(row) for row in results]
        except Exception as e:
            logger.error(f"获取未确认预警历史失败: {e}")
            return []

    def mark_notified(self, history_id: int) -> bool:
        """
        标记预警历史为已通知

        Args:
            history_id: 预警历史 ID

        Returns:
            bool: 更新成功返回 True，否则返回 False
        """
        sql = 'UPDATE alert_history SET notified = 1 WHERE id = ?'

        try:
            rowcount = self.db.execute(sql, (history_id,))
            if rowcount > 0:
                logger.info(f"标记预警历史已通知: ID={history_id}")
                return True
            else:
                logger.warning(f"标记预警历史已通知失败: ID={history_id} 不存在")
                return False
        except Exception as e:
            logger.error(f"标记预警历史已通知失败: {e}")
            raise

    def mark_acknowledged(self, history_id: int) -> bool:
        """
        标记预警历史为已确认

        Args:
            history_id: 预警历史 ID

        Returns:
            bool: 更新成功返回 True，否则返回 False
        """
        sql = '''
            UPDATE alert_history
            SET acknowledged = 1, acknowledged_at = ?
            WHERE id = ?
        '''
        now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        try:
            rowcount = self.db.execute(sql, (now, history_id))
            if rowcount > 0:
                logger.info(f"标记预警历史已确认: ID={history_id}")
                return True
            else:
                logger.warning(f"标记预警历史已确认失败: ID={history_id} 不存在")
                return False
        except Exception as e:
            logger.error(f"标记预警历史已确认失败: {e}")
            raise

    def get_by_id(self, history_id: int) -> Optional[AlertHistory]:
        """
        根据 ID 获取预警历史

        Args:
            history_id: 预警历史 ID

        Returns:
            Optional[AlertHistory]: 预警历史对象，不存在时返回 None
        """
        sql = '''
            SELECT id, config_id, symbol, alert_type, threshold,
                   actual_value, price_at_trigger, triggered_at,
                   notified, acknowledged, acknowledged_at
            FROM alert_history
            WHERE id = ?
        '''

        try:
            result = self.db.query_one(sql, (history_id,))
            if result is None:
                return None
            return self._row_to_alert_history(result)
        except Exception as e:
            logger.error(f"获取预警历史失败: ID={history_id}, 错误: {e}")
            return None

    def delete_old_records(self, days: int = 30) -> int:
        """
        删除旧的预警历史记录

        Args:
            days: 保留最近多少天的记录，默认 30 天

        Returns:
            int: 删除的记录数
        """
        sql = '''
            DELETE FROM alert_history
            WHERE triggered_at < datetime('now', ?)
        '''

        try:
            rowcount = self.db.execute(sql, (f'-{days} days',))
            logger.info(f"删除旧预警历史记录: {rowcount} 条")
            return rowcount
        except Exception as e:
            logger.error(f"删除旧预警历史记录失败: {e}")
            raise

    def _row_to_alert_history(self, row: dict) -> AlertHistory:
        """
        将数据库行转换为 AlertHistory 对象

        Args:
            row: 数据库行数据

        Returns:
            AlertHistory: 预警历史对象
        """
        triggered_at = None
        if row.get('triggered_at'):
            triggered_at = datetime.strptime(
                row['triggered_at'], '%Y-%m-%d %H:%M:%S'
            )

        acknowledged_at = None
        if row.get('acknowledged_at'):
            acknowledged_at = datetime.strptime(
                row['acknowledged_at'], '%Y-%m-%d %H:%M:%S'
            )

        return AlertHistory(
            id=row['id'],
            config_id=row['config_id'],
            symbol=row['symbol'],
            alert_type=AlertType(row['alert_type']),
            threshold=row['threshold'],
            actual_value=row['actual_value'],
            price_at_trigger=row['price_at_trigger'],
            triggered_at=triggered_at,
            notified=row['notified'],
            acknowledged=row['acknowledged'],
            acknowledged_at=acknowledged_at
        )
