# 任务卡

## 基本信息
- **任务ID**: T009
- **标题**: 预警配置数据模型设计
- **负责角色**: developer
- **优先级**: P1
- **状态**: pending
- **创建时间**: 2026-03-04T14:00:00
- **依赖**: T001

## 任务描述
设计预警配置的数据模型和数据库表结构。

数据模型要求：
1. AlertConfig 预警配置模型
   - id: 唯一标识
   - stock_code: 股票代码
   - stock_name: 股票名称
   - rise_threshold: 涨幅阈值（%）
   - fall_threshold: 跌幅阈值（%）
   - enabled: 启用状态
   - created_at: 创建时间
   - updated_at: 更新时间

2. AlertRecord 预警记录模型
   - id: 唯一标识
   - config_id: 关联配置 ID
   - trigger_time: 触发时间
   - trigger_type: 触发类型（涨幅/跌幅）
   - trigger_value: 触发时的涨跌幅
   - is_read: 是否已读

## 技术要求
- 使用 SQLite 存储
- 使用 SQLAlchemy ORM 或原生 SQL
- 遵循数据库设计规范

## 验收标准
- [ ] 数据模型定义完成
- [ ] 数据库表创建脚本完成
- [ ] 模型文档完整

## 输出产物
- [ ] 数据模型: src/models/alert.py
- [ ] 数据库迁移脚本: scripts/create_alert_tables.sql

## 预估工时
1.5 小时
