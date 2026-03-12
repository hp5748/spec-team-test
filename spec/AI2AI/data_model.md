# 数据模型文档

## 元信息
- **版本**: 2.0
- **创建时间**: 2026-03-04
- **创建者**: Architect Agent
- **状态**: 待评审

---

## 1. 概述

本文档定义了股票分析系统 v2.0 版本的数据模型，包括：
- 预警配置表结构
- 预警历史表结构
- 实体关系说明

---

## 2. 现有数据模型

### 2.1 现有表结构

| 表名 | 说明 | 状态 |
|------|------|------|
| stocks | 股票基本信息 | 已存在 |
| quotes | 行情数据 | 已存在 |
| news | 新闻数据 | 已存在 |
| watchlist | 自选股 | 已存在 |

---

## 3. 新增数据模型

### 3.1 预警配置表 (alert_configs)

```sql
CREATE TABLE IF NOT EXISTS alert_configs (
    -- 主键
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    -- 基本配置
    symbol TEXT NOT NULL,                    -- 股票代码
    alert_type TEXT NOT NULL,                -- 预警类型: rise/fall/above/below/volume/custom
    threshold REAL NOT NULL,                 -- 阈值
    status TEXT NOT NULL DEFAULT 'active',   -- 状态: active/paused/triggered/expired

    -- 高级配置
    check_frequency INTEGER DEFAULT 60,      -- 检查频率（秒）
    cooldown_period INTEGER DEFAULT 3600,    -- 冷却期（秒），防止重复触发
    expire_at TIMESTAMP,                     -- 过期时间

    -- 元数据
    note TEXT,                               -- 备注
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    -- 约束
    CONSTRAINT valid_alert_type CHECK (
        alert_type IN ('rise', 'fall', 'above', 'below', 'volume', 'custom')
    ),
    CONSTRAINT valid_status CHECK (
        status IN ('active', 'paused', 'triggered', 'expired')
    )
);

-- 索引
CREATE INDEX IF NOT EXISTS idx_alert_configs_symbol ON alert_configs(symbol);
CREATE INDEX IF NOT EXISTS idx_alert_configs_status ON alert_configs(status);
CREATE INDEX IF NOT EXISTS idx_alert_configs_type ON alert_configs(alert_type);
```

#### 字段说明

| 字段 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| id | INTEGER | 是 | AUTO | 主键 |
| symbol | TEXT | 是 | - | 股票代码，如 '000001' |
| alert_type | TEXT | 是 | - | 预警类型 |
| threshold | REAL | 是 | - | 触发阈值 |
| status | TEXT | 是 | 'active' | 预警状态 |
| check_frequency | INTEGER | 否 | 60 | 检查频率（秒） |
| cooldown_period | INTEGER | 否 | 3600 | 冷却期（秒） |
| expire_at | TIMESTAMP | 否 | NULL | 过期时间 |
| note | TEXT | 否 | NULL | 用户备注 |
| created_at | TIMESTAMP | 是 | CURRENT | 创建时间 |
| updated_at | TIMESTAMP | 是 | CURRENT | 更新时间 |

#### 预警类型说明

| 类型 | 值 | 阈值含义 | 触发条件 |
|------|------|----------|----------|
| 涨幅预警 | rise | 涨幅百分比 | 涨幅 >= 阈值 |
| 跌幅预警 | fall | 跌幅百分比 | 跌幅 <= 阈值（负数） |
| 价格突破 | above | 目标价格 | 当前价 >= 阈值 |
| 价格跌破 | below | 目标价格 | 当前价 <= 阈值 |
| 成交量异常 | volume | 成交量倍数 | 成交量 >= 均量 * 阈值 |
| 自定义 | custom | - | 预留扩展 |

---

### 3.2 预警历史表 (alert_history)

```sql
CREATE TABLE IF NOT EXISTS alert_history (
    -- 主键
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    -- 关联配置
    config_id INTEGER NOT NULL,              -- 关联的配置 ID

    -- 触发信息
    symbol TEXT NOT NULL,                    -- 股票代码
    alert_type TEXT NOT NULL,                -- 预警类型
    threshold REAL NOT NULL,                 -- 配置的阈值
    actual_value REAL NOT NULL,              -- 实际触发值
    price_at_trigger REAL,                   -- 触发时的价格

    -- 状态
    triggered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    notified INTEGER DEFAULT 0,              -- 是否已通知: 0/1
    acknowledged INTEGER DEFAULT 0,          -- 是否已确认: 0/1
    acknowledged_at TIMESTAMP,               -- 确认时间

    -- 外键
    FOREIGN KEY (config_id) REFERENCES alert_configs(id)
        ON DELETE CASCADE
);

-- 索引
CREATE INDEX IF NOT EXISTS idx_alert_history_config ON alert_history(config_id);
CREATE INDEX IF NOT EXISTS idx_alert_history_symbol ON alert_history(symbol);
CREATE INDEX IF NOT EXISTS idx_alert_history_triggered ON alert_history(triggered_at);
CREATE INDEX IF NOT EXISTS idx_alert_history_ack ON alert_history(acknowledged);
```

#### 字段说明

| 字段 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| id | INTEGER | 是 | AUTO | 主键 |
| config_id | INTEGER | 是 | - | 关联的配置 ID |
| symbol | TEXT | 是 | - | 股票代码 |
| alert_type | TEXT | 是 | - | 预警类型 |
| threshold | REAL | 是 | - | 配置的阈值 |
| actual_value | REAL | 是 | - | 实际触发值 |
| price_at_trigger | REAL | 否 | NULL | 触发时的价格 |
| triggered_at | TIMESTAMP | 是 | CURRENT | 触发时间 |
| notified | INTEGER | 是 | 0 | 是否已通知 |
| acknowledged | INTEGER | 是 | 0 | 是否已确认 |
| acknowledged_at | TIMESTAMP | 否 | NULL | 确认时间 |

---

## 4. 实体关系图 (ER Diagram)

```
┌─────────────────────┐         ┌─────────────────────┐
│       stocks        │         │      watchlist      │
├─────────────────────┤         ├─────────────────────┤
│ PK  id              │         │ PK  id              │
│     symbol    ◄─────┼─────────┼────► symbol         │
│     name            │         │     added_at        │
│     industry        │         └─────────────────────┘
│     sector          │
│     list_date       │
│     market          │
│     created_at      │
│     updated_at      │
└─────────────────────┘
         │
         │ 1:N
         ▼
┌─────────────────────┐
│       quotes        │
├─────────────────────┤
│ PK  id              │
│ FK  symbol          │
│     trade_date      │
│     open            │
│     close           │
│     high            │
│     low             │
│     volume          │
│     amount          │
│     turnover_rate   │
│     pe_ratio        │
│     pb_ratio        │
│     created_at      │
└─────────────────────┘

┌─────────────────────┐         ┌─────────────────────┐
│   alert_configs     │         │   alert_history     │
├─────────────────────┤         ├─────────────────────┤
│ PK  id         ◄────┼─────────┼────► config_id  FK  │
│     symbol          │         │ PK  id              │
│     alert_type      │         │     symbol          │
│     threshold       │         │     alert_type      │
│     status          │         │     threshold       │
│     check_frequency │         │     actual_value    │
│     cooldown_period │         │     price_at_trigger│
│     expire_at       │         │     triggered_at    │
│     note            │         │     notified        │
│     created_at      │         │     acknowledged    │
│     updated_at      │         │     acknowledged_at │
└─────────────────────┘         └─────────────────────┘
         │
         │ 可选关联
         ▼
┌─────────────────────┐
│       stocks        │
│    (symbol)         │
└─────────────────────┘
```

---

## 5. 数据关系说明

### 5.1 核心关系

| 关系 | 类型 | 说明 |
|------|------|------|
| stocks → quotes | 1:N | 一只股票对应多条行情记录 |
| stocks → watchlist | 1:0..1 | 一只股票可能在自选股中 |
| alert_configs → alert_history | 1:N | 一个配置对应多条触发历史 |

### 5.2 数据流向

```
┌───────────────┐
│  AkShare API  │
└───────┬───────┘
        │
        ▼
┌───────────────┐     ┌───────────────┐
│    stocks     │────▶│   watchlist   │
└───────┬───────┘     └───────────────┘
        │
        ▼
┌───────────────┐     ┌───────────────┐
│    quotes     │────▶│ alert_configs │
└───────────────┘     └───────┬───────┘
        │                     │
        │                     ▼
        │             ┌───────────────┐
        └────────────▶│ alert_history │
                      └───────────────┘
```

---

## 6. 数据库初始化脚本

### 6.1 完整建表脚本

```sql
-- ============================================
-- 股票分析系统 v2.0 数据库初始化脚本
-- ============================================

-- 股票基本信息表
CREATE TABLE IF NOT EXISTS stocks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    symbol TEXT UNIQUE NOT NULL,
    name TEXT NOT NULL,
    industry TEXT,
    sector TEXT,
    list_date TEXT,
    market TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 行情数据表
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
);

-- 新闻数据表
CREATE TABLE IF NOT EXISTS news (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    content TEXT,
    source TEXT,
    publish_time TEXT,
    url TEXT,
    related_symbols TEXT,
    sentiment TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 自选股表
CREATE TABLE IF NOT EXISTS watchlist (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    symbol TEXT UNIQUE NOT NULL,
    added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 预警配置表 (v2.0 新增)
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
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT valid_alert_type CHECK (
        alert_type IN ('rise', 'fall', 'above', 'below', 'volume', 'custom')
    ),
    CONSTRAINT valid_status CHECK (
        status IN ('active', 'paused', 'triggered', 'expired')
    )
);

-- 预警历史表 (v2.0 新增)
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
        ON DELETE CASCADE
);

-- ============================================
-- 索引创建
-- ============================================

-- 行情表索引
CREATE INDEX IF NOT EXISTS idx_quotes_symbol ON quotes(symbol);
CREATE INDEX IF NOT EXISTS idx_quotes_date ON quotes(trade_date);
CREATE INDEX IF NOT EXISTS idx_quotes_symbol_date ON quotes(symbol, trade_date);

-- 新闻表索引
CREATE INDEX IF NOT EXISTS idx_news_publish_time ON news(publish_time);

-- 预警配置表索引
CREATE INDEX IF NOT EXISTS idx_alert_configs_symbol ON alert_configs(symbol);
CREATE INDEX IF NOT EXISTS idx_alert_configs_status ON alert_configs(status);
CREATE INDEX IF NOT EXISTS idx_alert_configs_type ON alert_configs(alert_type);

-- 预警历史表索引
CREATE INDEX IF NOT EXISTS idx_alert_history_config ON alert_history(config_id);
CREATE INDEX IF NOT EXISTS idx_alert_history_symbol ON alert_history(symbol);
CREATE INDEX IF NOT EXISTS idx_alert_history_triggered ON alert_history(triggered_at);
CREATE INDEX IF NOT EXISTS idx_alert_history_ack ON alert_history(acknowledged);
```

### 6.2 Python 初始化方法

```python
# src/storage/database.py 扩展

def init_tables(self):
    """创建数据表（扩展版）"""
    conn = self._get_connection()
    cursor = conn.cursor()

    try:
        # ... 现有表的创建代码 ...

        # 新增：预警配置表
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
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                CONSTRAINT valid_alert_type CHECK (
                    alert_type IN ('rise', 'fall', 'above', 'below', 'volume', 'custom')
                ),
                CONSTRAINT valid_status CHECK (
                    status IN ('active', 'paused', 'triggered', 'expired')
                )
            )
        ''')

        # 新增：预警历史表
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
                    ON DELETE CASCADE
            )
        ''')

        # 新增索引
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_alert_configs_symbol
            ON alert_configs(symbol)
        ''')
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_alert_configs_status
            ON alert_configs(status)
        ''')
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_alert_history_triggered
            ON alert_history(triggered_at)
        ''')

        conn.commit()
        logger.info("数据表创建/检查完成（包含 v2.0 新增表）")

    except sqlite3.Error as e:
        conn.rollback()
        logger.error(f"创建数据表失败: {e}")
        raise
```

---

## 7. 数据迁移说明

### 7.1 从 v1.0 迁移到 v2.0

v2.0 版本新增了两个表，迁移步骤：

1. **备份数据库**
   ```bash
   cp data/stock_analysis.db data/stock_analysis.db.bak
   ```

2. **运行初始化脚本**
   ```bash
   python main.py init
   ```
   或在 Python 中：
   ```python
   from src.storage import Database
   db = Database('data/stock_analysis.db')
   db.init_tables()  # 会自动创建新表
   ```

3. **验证迁移**
   ```sql
   -- 检查新表是否存在
   SELECT name FROM sqlite_master WHERE type='table'
   AND name IN ('alert_configs', 'alert_history');
   ```

### 7.2 数据兼容性

| 版本 | 兼容性 | 说明 |
|------|--------|------|
| v1.0 → v2.0 | 向后兼容 | 现有数据无需迁移，新增表不影响现有功能 |

---

## 8. 示例数据

### 8.1 预警配置示例

```sql
-- 涨幅预警：贵州茅台涨幅超过 5%
INSERT INTO alert_configs (symbol, alert_type, threshold, status, note)
VALUES ('600519', 'rise', 5.0, 'active', '茅台涨幅超5%提醒');

-- 跌幅预警：平安银行跌幅超过 -3%
INSERT INTO alert_configs (symbol, alert_type, threshold, status, note)
VALUES ('000001', 'fall', -3.0, 'active', '平安银行跌幅超3%提醒');

-- 价格突破：招商银行突破 35 元
INSERT INTO alert_configs (symbol, alert_type, threshold, status, note)
VALUES ('600036', 'above', 35.0, 'active', '招行突破35元');

-- 价格跌破：万科 A 跌破 10 元
INSERT INTO alert_configs (symbol, alert_type, threshold, status, note)
VALUES ('000002', 'below', 10.0, 'active', '万科跌破10元');
```

### 8.2 预警历史示例

```sql
-- 触发记录示例
INSERT INTO alert_history
(config_id, symbol, alert_type, threshold, actual_value, price_at_trigger, notified)
VALUES
(1, '600519', 'rise', 5.0, 5.23, 1850.50, 1);

INSERT INTO alert_history
(config_id, symbol, alert_type, threshold, actual_value, price_at_trigger, notified)
VALUES
(2, '000001', 'fall', -3.0, -3.15, 10.85, 1);
```

---

## 9. 查询视图（可选）

### 9.1 预警配置详情视图

```sql
CREATE VIEW IF NOT EXISTS v_alert_config_detail AS
SELECT
    ac.id,
    ac.symbol,
    s.name AS stock_name,
    ac.alert_type,
    ac.threshold,
    ac.status,
    ac.check_frequency,
    ac.cooldown_period,
    ac.expire_at,
    ac.note,
    ac.created_at,
    ac.updated_at,
    -- 最近触发时间
    (SELECT MAX(triggered_at)
     FROM alert_history ah
     WHERE ah.config_id = ac.id) AS last_triggered_at,
    -- 今日触发次数
    (SELECT COUNT(*)
     FROM alert_history ah
     WHERE ah.config_id = ac.id
     AND date(ah.triggered_at) = date('now')) AS today_trigger_count
FROM alert_configs ac
LEFT JOIN stocks s ON ac.symbol = s.symbol;
```

### 9.2 预警历史详情视图

```sql
CREATE VIEW IF NOT EXISTS v_alert_history_detail AS
SELECT
    ah.id,
    ah.config_id,
    ah.symbol,
    s.name AS stock_name,
    ah.alert_type,
    ah.threshold,
    ah.actual_value,
    ah.price_at_trigger,
    ah.triggered_at,
    ah.notified,
    ah.acknowledged,
    ah.acknowledged_at,
    -- 计算超出的幅度
    CASE
        WHEN ah.alert_type IN ('rise', 'fall') THEN ah.actual_value - ah.threshold
        WHEN ah.alert_type = 'above' THEN ah.price_at_trigger - ah.threshold
        WHEN ah.alert_type = 'below' THEN ah.threshold - ah.price_at_trigger
        ELSE NULL
    END AS exceed_amount
FROM alert_history ah
LEFT JOIN stocks s ON ah.symbol = s.symbol
ORDER BY ah.triggered_at DESC;
```

---

## 10. 变更历史

| 版本 | 日期 | 变更内容 | 作者 |
|------|------|----------|------|
| 2.0 | 2026-03-04 | 初始版本，包含预警配置表和预警历史表 | Architect Agent |
