"""
预警配置存储模块测试用例

测试 AlertRepository 和 AlertHistoryRepository 的 CRUD 操作
使用内存数据库进行测试隔离
"""

import pytest
import sqlite3
from datetime import datetime, timedelta
from typing import Generator

import sys
import os

# 添加项目根目录到路径
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, project_root)

from src.models.alert_config import AlertConfig, AlertType, AlertStatus  # noqa: E402
from src.models.alert_history import AlertHistory  # noqa: E402
from src.storage.database import Database  # noqa: E402
from src.storage.alert_repository import AlertRepository, AlertHistoryRepository  # noqa: E402


# ============== 数据库 Fixtures ==============

@pytest.fixture
def memory_db() -> Generator[Database, None, None]:
    """
    创建内存数据库 fixture

    使用 SQLite 内存数据库进行测试，每次测试后自动清理

    Yields:
        Database: 数据库实例
    """
    # 创建内存数据库连接
    db = Database(':memory:')
    _init_alert_tables(db)
    yield db
    db.close()


@pytest.fixture
def alert_repo(memory_db: Database) -> AlertRepository:
    """
    创建预警配置仓库 fixture

    Args:
        memory_db: 内存数据库实例

    Returns:
        AlertRepository: 预警配置仓库实例
    """
    return AlertRepository(memory_db)


@pytest.fixture
def history_repo(memory_db: Database) -> AlertHistoryRepository:
    """
    创建预警历史仓库 fixture

    Args:
        memory_db: 内存数据库实例

    Returns:
        AlertHistoryRepository: 预警历史仓库实例
    """
    return AlertHistoryRepository(memory_db)


def _init_alert_tables(db: Database) -> None:
    """
    初始化预警相关的数据表

    Args:
        db: 数据库实例
    """
    conn = sqlite3.connect(':memory:') if db.db_path == ':memory:' else None

    # 使用原始连接创建表（因为内存数据库需要同一连接）
    db._connection.row_factory = sqlite3.Row
    cursor = db._connection.cursor()

    # 创建预警配置表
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

    # 创建预警历史表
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

    # 创建索引
    cursor.execute('''
        CREATE INDEX IF NOT EXISTS idx_alert_configs_symbol
        ON alert_configs(symbol)
    ''')
    cursor.execute('''
        CREATE INDEX IF NOT EXISTS idx_alert_configs_status
        ON alert_configs(status)
    ''')
    cursor.execute('''
        CREATE INDEX IF NOT EXISTS idx_alert_history_config_id
        ON alert_history(config_id)
    ''')
    cursor.execute('''
        CREATE INDEX IF NOT EXISTS idx_alert_history_symbol
        ON alert_history(symbol)
    ''')
    cursor.execute('''
        CREATE INDEX IF NOT EXISTS idx_alert_history_triggered_at
        ON alert_history(triggered_at)
    ''')

    db._connection.commit()


# ============== 测试数据 Fixtures ==============

@pytest.fixture
def sample_alert_config() -> AlertConfig:
    """
    创建示例预警配置

    Returns:
        AlertConfig: 涨幅预警配置
    """
    return AlertConfig(
        symbol="600519",
        alert_type=AlertType.RISE,
        threshold=5.0,
        status=AlertStatus.ACTIVE,
        check_frequency=60,
        cooldown_period=3600,
        note="涨幅超过5%预警"
    )


@pytest.fixture
def sample_alert_history() -> AlertHistory:
    """
    创建示例预警历史记录

    Returns:
        AlertHistory: 预警历史记录
    """
    return AlertHistory(
        config_id=1,
        symbol="600519",
        alert_type=AlertType.RISE,
        threshold=5.0,
        actual_value=5.5,
        price_at_trigger=1850.50,
        triggered_at=datetime.now(),
        notified=0,
        acknowledged=0
    )


# ============== AlertRepository 测试 ==============

class TestAlertRepositoryCreate:
    """AlertRepository 创建操作测试"""

    def test_create_alert_config_success(
        self,
        alert_repo: AlertRepository,
        sample_alert_config: AlertConfig
    ):
        """测试成功创建预警配置"""
        # 执行创建
        alert_id = alert_repo.create(sample_alert_config)

        # 验证返回的 ID
        assert alert_id > 0
        assert sample_alert_config.id == alert_id

        # 验证时间戳已设置
        assert sample_alert_config.created_at is not None
        assert sample_alert_config.updated_at is not None

    def test_create_alert_config_with_expire(
        self,
        alert_repo: AlertRepository
    ):
        """测试创建带过期时间的预警配置"""
        expire_time = datetime.now() + timedelta(days=7)
        config = AlertConfig(
            symbol="000001",
            alert_type=AlertType.ABOVE,
            threshold=100.0,
            expire_at=expire_time
        )

        alert_id = alert_repo.create(config)

        # 验证创建成功
        assert alert_id > 0

        # 验证过期时间正确存储
        saved_config = alert_repo.get_by_id(alert_id)
        assert saved_config is not None
        assert saved_config.expire_at is not None

    def test_create_multiple_alert_configs(
        self,
        alert_repo: AlertRepository
    ):
        """测试创建多个预警配置"""
        configs = [
            AlertConfig(symbol="600519", alert_type=AlertType.RISE, threshold=5.0),
            AlertConfig(symbol="600519", alert_type=AlertType.FALL, threshold=-5.0),
            AlertConfig(symbol="000001", alert_type=AlertType.ABOVE, threshold=15.0),
        ]

        ids = [alert_repo.create(config) for config in configs]

        # 验证每个配置都有唯一 ID
        assert len(ids) == 3
        assert len(set(ids)) == 3  # 所有 ID 都不同

    def test_create_all_alert_types(
        self,
        alert_repo: AlertRepository
    ):
        """测试创建所有类型的预警配置"""
        alert_types = [
            AlertType.RISE,
            AlertType.FALL,
            AlertType.ABOVE,
            AlertType.BELOW,
            AlertType.VOLUME,
            AlertType.CUSTOM
        ]

        for alert_type in alert_types:
            config = AlertConfig(
                symbol="600519",
                alert_type=alert_type,
                threshold=10.0 if alert_type != AlertType.FALL else -10.0
            )
            alert_id = alert_repo.create(config)
            assert alert_id > 0


class TestAlertRepositoryQuery:
    """AlertRepository 查询操作测试"""

    def test_get_by_id_exists(
        self,
        alert_repo: AlertRepository,
        sample_alert_config: AlertConfig
    ):
        """测试根据 ID 查询存在的配置"""
        alert_id = alert_repo.create(sample_alert_config)

        result = alert_repo.get_by_id(alert_id)

        assert result is not None
        assert result.id == alert_id
        assert result.symbol == sample_alert_config.symbol
        assert result.alert_type == sample_alert_config.alert_type
        assert result.threshold == sample_alert_config.threshold

    def test_get_by_id_not_exists(self, alert_repo: AlertRepository):
        """测试根据 ID 查询不存在的配置"""
        result = alert_repo.get_by_id(99999)

        assert result is None

    def test_get_enabled_alerts(
        self,
        alert_repo: AlertRepository
    ):
        """测试获取所有启用的预警配置"""
        # 创建启用和暂停的配置
        active_config = AlertConfig(
            symbol="600519",
            alert_type=AlertType.RISE,
            threshold=5.0,
            status=AlertStatus.ACTIVE
        )
        paused_config = AlertConfig(
            symbol="000001",
            alert_type=AlertType.FALL,
            threshold=-5.0,
            status=AlertStatus.PAUSED
        )

        alert_repo.create(active_config)
        alert_repo.create(paused_config)

        # 查询启用的配置
        enabled = alert_repo.get_enabled()

        assert len(enabled) == 1
        assert enabled[0].status == AlertStatus.ACTIVE

    def test_get_all_alerts(
        self,
        alert_repo: AlertRepository
    ):
        """测试获取所有预警配置"""
        # 创建多个配置
        for i in range(3):
            config = AlertConfig(
                symbol=f"60051{i}",
                alert_type=AlertType.RISE,
                threshold=5.0
            )
            alert_repo.create(config)

        all_configs = alert_repo.get_all()

        assert len(all_configs) == 3

    def test_get_by_symbol(
        self,
        alert_repo: AlertRepository
    ):
        """测试根据股票代码查询配置"""
        # 创建不同股票的配置
        config1 = AlertConfig(symbol="600519", alert_type=AlertType.RISE, threshold=5.0)
        config2 = AlertConfig(symbol="600519", alert_type=AlertType.FALL, threshold=-5.0)
        config3 = AlertConfig(symbol="000001", alert_type=AlertType.ABOVE, threshold=15.0)

        alert_repo.create(config1)
        alert_repo.create(config2)
        alert_repo.create(config3)

        # 查询 600519 的配置
        result = alert_repo.get_by_symbol("600519")

        assert len(result) == 2
        assert all(c.symbol == "600519" for c in result)

    def test_get_by_symbol_no_matches(
        self,
        alert_repo: AlertRepository
    ):
        """测试查询不存在的股票代码"""
        result = alert_repo.get_by_symbol("999999")

        assert result == []


class TestAlertRepositoryUpdate:
    """AlertRepository 更新操作测试"""

    def test_update_alert_config_success(
        self,
        alert_repo: AlertRepository,
        sample_alert_config: AlertConfig
    ):
        """测试成功更新预警配置"""
        alert_id = alert_repo.create(sample_alert_config)

        # 修改配置
        sample_alert_config.threshold = 8.0
        sample_alert_config.note = "更新后的备注"

        result = alert_repo.update(sample_alert_config)

        assert result is True

        # 验证更新后的数据
        updated = alert_repo.get_by_id(alert_id)
        assert updated is not None
        assert updated.threshold == 8.0
        assert updated.note == "更新后的备注"

    def test_update_alert_config_without_id(
        self,
        alert_repo: AlertRepository
    ):
        """测试更新没有 ID 的配置（应失败）"""
        config = AlertConfig(
            symbol="600519",
            alert_type=AlertType.RISE,
            threshold=5.0
        )
        config.id = None  # 明确设置为 None

        result = alert_repo.update(config)

        assert result is False

    def test_update_nonexistent_config(
        self,
        alert_repo: AlertRepository
    ):
        """测试更新不存在的配置"""
        config = AlertConfig(
            id=99999,
            symbol="600519",
            alert_type=AlertType.RISE,
            threshold=5.0
        )

        result = alert_repo.update(config)

        assert result is False

    def test_update_status_to_paused(
        self,
        alert_repo: AlertRepository,
        sample_alert_config: AlertConfig
    ):
        """测试更新状态为暂停"""
        alert_id = alert_repo.create(sample_alert_config)

        result = alert_repo.update_status(alert_id, AlertStatus.PAUSED)

        assert result is True

        updated = alert_repo.get_by_id(alert_id)
        assert updated is not None
        assert updated.status == AlertStatus.PAUSED

    def test_update_status_to_triggered(
        self,
        alert_repo: AlertRepository,
        sample_alert_config: AlertConfig
    ):
        """测试更新状态为已触发"""
        alert_id = alert_repo.create(sample_alert_config)

        result = alert_repo.update_status(alert_id, AlertStatus.TRIGGERED)

        assert result is True

        updated = alert_repo.get_by_id(alert_id)
        assert updated is not None
        assert updated.status == AlertStatus.TRIGGERED

    def test_update_status_nonexistent(self, alert_repo: AlertRepository):
        """测试更新不存在配置的状态"""
        result = alert_repo.update_status(99999, AlertStatus.PAUSED)

        assert result is False


class TestAlertRepositoryDelete:
    """AlertRepository 删除操作测试"""

    def test_delete_alert_config_success(
        self,
        alert_repo: AlertRepository,
        sample_alert_config: AlertConfig
    ):
        """测试成功删除预警配置"""
        alert_id = alert_repo.create(sample_alert_config)

        result = alert_repo.delete(alert_id)

        assert result is True

        # 验证已删除
        deleted = alert_repo.get_by_id(alert_id)
        assert deleted is None

    def test_delete_nonexistent_config(self, alert_repo: AlertRepository):
        """测试删除不存在的配置"""
        result = alert_repo.delete(99999)

        assert result is False

    def test_delete_and_recreate(
        self,
        alert_repo: AlertRepository,
        sample_alert_config: AlertConfig
    ):
        """测试删除后重新创建"""
        # 创建并删除
        alert_id = alert_repo.create(sample_alert_config)
        alert_repo.delete(alert_id)

        # 重新创建
        new_config = AlertConfig(
            symbol="600519",
            alert_type=AlertType.RISE,
            threshold=5.0
        )
        new_id = alert_repo.create(new_config)

        assert new_id > 0
        assert new_id != alert_id  # ID 应该不同


# ============== AlertHistoryRepository 测试 ==============

class TestAlertHistoryRepositoryCreate:
    """AlertHistoryRepository 创建操作测试"""

    def test_record_alert_history_success(
        self,
        history_repo: AlertHistoryRepository,
        sample_alert_history: AlertHistory
    ):
        """测试成功记录预警历史"""
        history_id = history_repo.record(sample_alert_history)

        assert history_id > 0
        assert sample_alert_history.id == history_id

    def test_record_alert_history_with_all_fields(
        self,
        history_repo: AlertHistoryRepository
    ):
        """测试记录包含所有字段的预警历史"""
        history = AlertHistory(
            config_id=1,
            symbol="600519",
            alert_type=AlertType.RISE,
            threshold=5.0,
            actual_value=6.5,
            price_at_trigger=1860.00,
            triggered_at=datetime.now(),
            notified=0,
            acknowledged=0
        )

        history_id = history_repo.record(history)

        assert history_id > 0

        # 验证数据完整性
        saved = history_repo.get_by_id(history_id)
        assert saved is not None
        assert saved.config_id == 1
        assert saved.symbol == "600519"
        assert saved.alert_type == AlertType.RISE
        assert saved.threshold == 5.0
        assert saved.actual_value == 6.5
        assert saved.price_at_trigger == 1860.00

    def test_record_multiple_histories(
        self,
        history_repo: AlertHistoryRepository
    ):
        """测试记录多条预警历史"""
        for i in range(5):
            history = AlertHistory(
                config_id=1,
                symbol="600519",
                alert_type=AlertType.RISE,
                threshold=5.0,
                actual_value=5.0 + i * 0.5
            )
            history_id = history_repo.record(history)
            assert history_id > 0

        # 验证记录数量
        recent = history_repo.get_recent(10)
        assert len(recent) == 5


class TestAlertHistoryRepositoryQuery:
    """AlertHistoryRepository 查询操作测试"""

    def test_get_recent_histories(
        self,
        history_repo: AlertHistoryRepository
    ):
        """测试获取最近的预警历史"""
        # 创建多条历史记录
        for i in range(10):
            history = AlertHistory(
                config_id=1,
                symbol="600519",
                alert_type=AlertType.RISE,
                threshold=5.0,
                actual_value=5.0 + i
            )
            history_repo.record(history)

        # 获取最近 5 条
        recent = history_repo.get_recent(limit=5)

        assert len(recent) == 5

    def test_get_by_config_id(
        self,
        history_repo: AlertHistoryRepository
    ):
        """测试根据配置 ID 查询历史"""
        # 为不同配置创建历史
        for config_id in [1, 2]:
            for i in range(3):
                history = AlertHistory(
                    config_id=config_id,
                    symbol="600519",
                    alert_type=AlertType.RISE,
                    threshold=5.0,
                    actual_value=5.0 + i
                )
                history_repo.record(history)

        # 查询配置 1 的历史
        result = history_repo.get_by_config_id(1)

        assert len(result) == 3
        assert all(h.config_id == 1 for h in result)

    def test_get_by_symbol(
        self,
        history_repo: AlertHistoryRepository
    ):
        """测试根据股票代码查询历史"""
        # 为不同股票创建历史
        for symbol in ["600519", "000001"]:
            history = AlertHistory(
                config_id=1,
                symbol=symbol,
                alert_type=AlertType.RISE,
                threshold=5.0,
                actual_value=5.5
            )
            history_repo.record(history)

        result = history_repo.get_by_symbol("600519")

        assert len(result) == 1
        assert result[0].symbol == "600519"

    def test_get_unnotified(
        self,
        history_repo: AlertHistoryRepository
    ):
        """测试获取未通知的预警历史"""
        # 创建已通知和未通知的记录
        history1 = AlertHistory(
            config_id=1, symbol="600519", alert_type=AlertType.RISE,
            threshold=5.0, actual_value=5.5, notified=0
        )
        history2 = AlertHistory(
            config_id=2, symbol="000001", alert_type=AlertType.FALL,
            threshold=-5.0, actual_value=-5.5, notified=1
        )

        history_repo.record(history1)
        history_repo.record(history2)

        unnotified = history_repo.get_unnotified()

        assert len(unnotified) == 1
        assert unnotified[0].notified == 0

    def test_get_unacknowledged(
        self,
        history_repo: AlertHistoryRepository
    ):
        """测试获取未确认的预警历史"""
        # 创建已确认和未确认的记录
        history1 = AlertHistory(
            config_id=1, symbol="600519", alert_type=AlertType.RISE,
            threshold=5.0, actual_value=5.5, acknowledged=0
        )
        history2 = AlertHistory(
            config_id=2, symbol="000001", alert_type=AlertType.FALL,
            threshold=-5.0, actual_value=-5.5, acknowledged=1
        )

        history_repo.record(history1)
        history_repo.record(history2)

        unacknowledged = history_repo.get_unacknowledged()

        assert len(unacknowledged) == 1
        assert unacknowledged[0].acknowledged == 0

    def test_get_by_id_exists(
        self,
        history_repo: AlertHistoryRepository,
        sample_alert_history: AlertHistory
    ):
        """测试根据 ID 查询存在的历史记录"""
        history_id = history_repo.record(sample_alert_history)

        result = history_repo.get_by_id(history_id)

        assert result is not None
        assert result.id == history_id

    def test_get_by_id_not_exists(self, history_repo: AlertHistoryRepository):
        """测试根据 ID 查询不存在的历史记录"""
        result = history_repo.get_by_id(99999)

        assert result is None


class TestAlertHistoryRepositoryUpdate:
    """AlertHistoryRepository 更新操作测试"""

    def test_mark_notified_success(
        self,
        history_repo: AlertHistoryRepository,
        sample_alert_history: AlertHistory
    ):
        """测试成功标记为已通知"""
        history_id = history_repo.record(sample_alert_history)

        result = history_repo.mark_notified(history_id)

        assert result is True

        # 验证已更新
        updated = history_repo.get_by_id(history_id)
        assert updated is not None
        assert updated.notified == 1

    def test_mark_notified_nonexistent(self, history_repo: AlertHistoryRepository):
        """测试标记不存在记录为已通知"""
        result = history_repo.mark_notified(99999)

        assert result is False

    def test_mark_acknowledged_success(
        self,
        history_repo: AlertHistoryRepository,
        sample_alert_history: AlertHistory
    ):
        """测试成功标记为已确认"""
        history_id = history_repo.record(sample_alert_history)

        result = history_repo.mark_acknowledged(history_id)

        assert result is True

        # 验证已更新
        updated = history_repo.get_by_id(history_id)
        assert updated is not None
        assert updated.acknowledged == 1
        assert updated.acknowledged_at is not None

    def test_mark_acknowledged_nonexistent(
        self,
        history_repo: AlertHistoryRepository
    ):
        """测试标记不存在记录为已确认"""
        result = history_repo.mark_acknowledged(99999)

        assert result is False


class TestAlertHistoryRepositoryDelete:
    """AlertHistoryRepository 删除操作测试"""

    def test_delete_old_records(
        self,
        history_repo: AlertHistoryRepository
    ):
        """测试删除旧的预警历史记录"""
        # 注意：这个测试依赖于数据库的 datetime 函数
        # 创建一条新记录
        history = AlertHistory(
            config_id=1,
            symbol="600519",
            alert_type=AlertType.RISE,
            threshold=5.0,
            actual_value=5.5
        )
        history_repo.record(history)

        # 删除 30 天前的记录（应该不会删除刚创建的）
        deleted_count = history_repo.delete_old_records(days=30)

        # 新记录应该还在
        recent = history_repo.get_recent(10)
        assert len(recent) >= 1


# ============== 集成测试 ==============

class TestAlertRepositoryIntegration:
    """AlertRepository 集成测试"""

    def test_full_lifecycle(
        self,
        alert_repo: AlertRepository,
        history_repo: AlertHistoryRepository
    ):
        """测试预警配置的完整生命周期"""
        # 1. 创建配置
        config = AlertConfig(
            symbol="600519",
            alert_type=AlertType.RISE,
            threshold=5.0,
            status=AlertStatus.ACTIVE
        )
        config_id = alert_repo.create(config)
        assert config_id > 0

        # 2. 查询配置
        saved_config = alert_repo.get_by_id(config_id)
        assert saved_config is not None
        assert saved_config.symbol == "600519"

        # 3. 触发预警，记录历史
        history = AlertHistory(
            config_id=config_id,
            symbol="600519",
            alert_type=AlertType.RISE,
            threshold=5.0,
            actual_value=5.5,
            price_at_trigger=1850.00
        )
        history_id = history_repo.record(history)
        assert history_id > 0

        # 4. 更新配置状态
        alert_repo.update_status(config_id, AlertStatus.TRIGGERED)
        updated_config = alert_repo.get_by_id(config_id)
        assert updated_config.status == AlertStatus.TRIGGERED

        # 5. 标记历史已通知
        history_repo.mark_notified(history_id)
        updated_history = history_repo.get_by_id(history_id)
        assert updated_history.notified == 1

        # 6. 标记历史已确认
        history_repo.mark_acknowledged(history_id)
        updated_history = history_repo.get_by_id(history_id)
        assert updated_history.acknowledged == 1

        # 7. 重新激活配置
        alert_repo.update_status(config_id, AlertStatus.ACTIVE)
        updated_config = alert_repo.get_by_id(config_id)
        assert updated_config.status == AlertStatus.ACTIVE

    def test_multiple_configs_same_symbol(
        self,
        alert_repo: AlertRepository,
        history_repo: AlertHistoryRepository
    ):
        """测试同一股票的多个预警配置"""
        symbol = "600519"

        # 创建多个配置
        configs = [
            AlertConfig(symbol=symbol, alert_type=AlertType.RISE, threshold=5.0),
            AlertConfig(symbol=symbol, alert_type=AlertType.FALL, threshold=-5.0),
            AlertConfig(symbol=symbol, alert_type=AlertType.ABOVE, threshold=2000.0),
        ]

        config_ids = [alert_repo.create(c) for c in configs]

        # 查询该股票的所有配置
        symbol_configs = alert_repo.get_by_symbol(symbol)
        assert len(symbol_configs) == 3

        # 为每个配置创建历史记录
        for i, config_id in enumerate(config_ids):
            history = AlertHistory(
                config_id=config_id,
                symbol=symbol,
                alert_type=configs[i].alert_type,
                threshold=configs[i].threshold,
                actual_value=configs[i].threshold + 1.0
            )
            history_repo.record(history)

        # 查询该股票的所有历史
        symbol_history = history_repo.get_by_symbol(symbol)
        assert len(symbol_history) == 3

    def test_status_transitions(
        self,
        alert_repo: AlertRepository
    ):
        """测试配置状态转换"""
        config = AlertConfig(
            symbol="600519",
            alert_type=AlertType.RISE,
            threshold=5.0,
            status=AlertStatus.ACTIVE
        )
        config_id = alert_repo.create(config)

        # 测试所有状态转换
        status_sequence = [
            AlertStatus.ACTIVE,
            AlertStatus.PAUSED,
            AlertStatus.ACTIVE,
            AlertStatus.TRIGGERED,
            AlertStatus.EXPIRED
        ]

        for status in status_sequence:
            result = alert_repo.update_status(config_id, status)
            assert result is True

            updated = alert_repo.get_by_id(config_id)
            assert updated.status == status


# ============== 边界条件测试 ==============

class TestAlertRepositoryEdgeCases:
    """AlertRepository 边界条件测试"""

    def test_create_config_with_empty_symbol(
        self,
        alert_repo: AlertRepository
    ):
        """测试创建空股票代码的配置"""
        config = AlertConfig(
            symbol="",
            alert_type=AlertType.RISE,
            threshold=5.0
        )

        # 应该能创建（数据库约束允许空字符串）
        alert_id = alert_repo.create(config)
        assert alert_id > 0

    def test_create_config_with_zero_threshold(
        self,
        alert_repo: AlertRepository
    ):
        """测试创建零阈值的配置"""
        config = AlertConfig(
            symbol="600519",
            alert_type=AlertType.RISE,
            threshold=0.0
        )

        alert_id = alert_repo.create(config)
        assert alert_id > 0

        saved = alert_repo.get_by_id(alert_id)
        assert saved.threshold == 0.0

    def test_create_config_with_negative_threshold(
        self,
        alert_repo: AlertRepository
    ):
        """测试创建负阈值的配置"""
        config = AlertConfig(
            symbol="600519",
            alert_type=AlertType.FALL,
            threshold=-10.0
        )

        alert_id = alert_repo.create(config)
        assert alert_id > 0

        saved = alert_repo.get_by_id(alert_id)
        assert saved.threshold == -10.0

    def test_create_config_with_very_long_note(
        self,
        alert_repo: AlertRepository
    ):
        """测试创建超长备注的配置"""
        long_note = "A" * 1000  # 1000 字符的备注
        config = AlertConfig(
            symbol="600519",
            alert_type=AlertType.RISE,
            threshold=5.0,
            note=long_note
        )

        alert_id = alert_repo.create(config)
        assert alert_id > 0

        saved = alert_repo.get_by_id(alert_id)
        assert saved.note == long_note


class TestAlertHistoryRepositoryEdgeCases:
    """AlertHistoryRepository 边界条件测试"""

    def test_record_history_with_zero_values(
        self,
        history_repo: AlertHistoryRepository
    ):
        """测试记录零值的预警历史"""
        history = AlertHistory(
            config_id=1,
            symbol="600519",
            alert_type=AlertType.RISE,
            threshold=0.0,
            actual_value=0.0,
            price_at_trigger=0.0
        )

        history_id = history_repo.record(history)
        assert history_id > 0

    def test_record_history_with_negative_actual_value(
        self,
        history_repo: AlertHistoryRepository
    ):
        """测试记录负实际值的预警历史"""
        history = AlertHistory(
            config_id=1,
            symbol="600519",
            alert_type=AlertType.FALL,
            threshold=-5.0,
            actual_value=-8.5
        )

        history_id = history_repo.record(history)
        assert history_id > 0

        saved = history_repo.get_by_id(history_id)
        assert saved.actual_value == -8.5

    def test_record_history_without_price(
        self,
        history_repo: AlertHistoryRepository
    ):
        """测试记录无价格的预警历史"""
        history = AlertHistory(
            config_id=1,
            symbol="600519",
            alert_type=AlertType.VOLUME,
            threshold=2.0,
            actual_value=3.5,
            price_at_trigger=None
        )

        history_id = history_repo.record(history)
        assert history_id > 0

        saved = history_repo.get_by_id(history_id)
        assert saved.price_at_trigger is None

    def test_get_recent_with_empty_db(
        self,
        history_repo: AlertHistoryRepository
    ):
        """测试在空数据库中获取最近记录"""
        result = history_repo.get_recent(10)

        assert result == []

    def test_get_unnotified_with_all_notified(
        self,
        history_repo: AlertHistoryRepository
    ):
        """测试所有记录都已通知时获取未通知记录"""
        # 创建已通知的记录
        history = AlertHistory(
            config_id=1,
            symbol="600519",
            alert_type=AlertType.RISE,
            threshold=5.0,
            actual_value=5.5,
            notified=1
        )
        history_repo.record(history)

        unnotified = history_repo.get_unnotified()

        assert unnotified == []


# ============== 运行测试 ==============

if __name__ == "__main__":
    pytest.main([__file__, "-v"])
