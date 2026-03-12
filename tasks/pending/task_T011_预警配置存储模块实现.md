# 任务卡

## 基本信息
- **任务ID**: T011
- **标题**: 预警配置存储模块实现
- **负责角色**: developer
- **优先级**: P1
- **状态**: pending
- **创建时间**: 2026-03-04T14:00:00
- **依赖**: T010

## 任务描述
实现预警配置的存储模块，确保通过所有测试用例。

功能要求：
1. AlertConfigRepository 类
   - save(): 保存配置
   - find_by_id(): 按 ID 查询
   - find_by_stock_code(): 按股票代码查询
   - find_all(): 查询所有
   - find_enabled(): 查询启用的配置
   - update(): 更新配置
   - delete(): 删除配置

2. AlertRecordRepository 类
   - save(): 保存预警记录
   - find_unread(): 查询未读记录
   - mark_as_read(): 标记已读

## 技术要求
- 遵循 PEP 8 编码规范
- 使用 SQLite + SQLAlchemy
- 实现事务支持

## 验收标准
- [ ] 所有测试用例通过
- [ ] 代码符合 PEP 8 规范
- [ ] 函数文档注释完整
- [ ] 错误处理完善

## 输出产物
- [ ] 实现文件: src/storage/alert_repository.py
- [ ] 单元测试通过报告

## 预估工时
2.5 小时
