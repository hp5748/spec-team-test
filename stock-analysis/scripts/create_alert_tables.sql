-- ============================================
-- 股票分析系统 v2.0 预警表创建脚本
-- 创建时间: 2026-03-04
-- 说明: 创建预警配置表和预警历史表
-- ============================================

-- ============================================
-- 1. 预警配置表 (alert_configs)
-- ============================================
-- 存储用户的预警配置信息
-- 支持涨幅、跌幅、价格突破/跌破、成交量异常等预警类型

CREATE TABLE IF NOT EXISTS alert_configs (
    -- 主键
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    -- 基本配置
    symbol TEXT NOT NULL,                    -- 股票代码，如 '000001'、'600519'
    alert_type TEXT NOT NULL,                -- 预警类型: rise/fall/above/below/volume/custom
    threshold REAL NOT NULL,                 -- 触发阈值
    status TEXT NOT NULL DEFAULT 'active',   -- 状态: active/paused/triggered/expired

    -- 高级配置
    check_frequency INTEGER DEFAULT 60,      -- 检查频率（秒），默认每分钟检查一次
    cooldown_period INTEGER DEFAULT 3600,    -- 冷却期（秒），防止重复触发，默认1小时
    expire_at TIMESTAMP,                     -- 过期时间，超过此时间后预警自动失效

    -- 元数据
    note TEXT,                               -- 用户备注
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    -- 约束条件
    CONSTRAINT valid_alert_type CHECK (
        alert_type IN ('rise', 'fall', 'above', 'below', 'volume', 'custom')
    ),
    CONSTRAINT valid_status CHECK (
        status IN ('active', 'paused', 'triggered', 'expired')
    )
);

-- 预警配置表索引
CREATE INDEX IF NOT EXISTS idx_alert_configs_symbol ON alert_configs(symbol);
CREATE INDEX IF NOT EXISTS idx_alert_configs_status ON alert_configs(status);
CREATE INDEX IF NOT EXISTS idx_alert_configs_type ON alert_configs(alert_type);
CREATE INDEX IF NOT EXISTS idx_alert_configs_expire ON alert_configs(expire_at);

-- ============================================
-- 2. 预警历史表 (alert_history)
-- ============================================
-- 记录每次预警触发的详细信息

CREATE TABLE IF NOT EXISTS alert_history (
    -- 主键
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    -- 关联配置
    config_id INTEGER NOT NULL,              -- 关联的配置 ID

    -- 触发信息
    symbol TEXT NOT NULL,                    -- 股票代码
    alert_type TEXT NOT NULL,                -- 预警类型
    threshold REAL NOT NULL,                 -- 配置的阈值
    actual_value REAL NOT NULL,              -- 实际触发值（涨跌幅或价格等）
    price_at_trigger REAL,                   -- 触发时的股票价格

    -- 状态信息
    triggered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,  -- 触发时间
    notified INTEGER DEFAULT 0,              -- 是否已通知: 0-未通知, 1-已通知
    acknowledged INTEGER DEFAULT 0,          -- 是否已确认: 0-未确认, 1-已确认
    acknowledged_at TIMESTAMP,               -- 用户确认时间

    -- 外键约束
    FOREIGN KEY (config_id) REFERENCES alert_configs(id)
        ON DELETE CASCADE
);

-- 预警历史表索引
CREATE INDEX IF NOT EXISTS idx_alert_history_config ON alert_history(config_id);
CREATE INDEX IF NOT EXISTS idx_alert_history_symbol ON alert_history(symbol);
CREATE INDEX IF NOT EXISTS idx_alert_history_triggered ON alert_history(triggered_at);
CREATE INDEX IF NOT EXISTS idx_alert_history_ack ON alert_history(acknowledged);
CREATE INDEX IF NOT EXISTS idx_alert_history_notified ON alert_history(notified);

-- ============================================
-- 3. 视图定义（可选）
-- ============================================

-- 预警配置详情视图（关联股票名称）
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

-- 预警历史详情视图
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

-- ============================================
-- 4. 示例数据（可选，用于测试）
-- ============================================

-- 取消注释以下语句可插入测试数据

-- 涨幅预警：贵州茅台涨幅超过 5%
-- INSERT INTO alert_configs (symbol, alert_type, threshold, status, note)
-- VALUES ('600519', 'rise', 5.0, 'active', '茅台涨幅超5%提醒');

-- 跌幅预警：平安银行跌幅超过 -3%
-- INSERT INTO alert_configs (symbol, alert_type, threshold, status, note)
-- VALUES ('000001', 'fall', -3.0, 'active', '平安银行跌幅超3%提醒');

-- 价格突破：招商银行突破 35 元
-- INSERT INTO alert_configs (symbol, alert_type, threshold, status, note)
-- VALUES ('600036', 'above', 35.0, 'active', '招行突破35元');

-- 价格跌破：万科A跌破 10 元
-- INSERT INTO alert_configs (symbol, alert_type, threshold, status, note)
-- VALUES ('000002', 'below', 10.0, 'active', '万科跌破10元');

-- ============================================
-- 完成提示
-- ============================================
-- 执行完成后，可使用以下命令验证表是否创建成功:
-- SELECT name FROM sqlite_master WHERE type='table' AND name LIKE 'alert%';
