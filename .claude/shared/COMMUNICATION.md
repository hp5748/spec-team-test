# Claude Team 通信协议

## 概述
本协议定义了多窗口 Claude 实例之间的协作通信机制。

## 通信方式
所有窗口通过**共享文件系统**进行通信：
- `inbox/` - 接收来自其他角色的消息
- `outbox/` - 发送给其他角色的消息

## 消息格式

### 消息文件命名
```
{from_role}_to_{to_role}_{timestamp}.md
```
例如：`pm_to_project_manager_20260302_143000.md`

### 消息内容模板
```markdown
# 消息标题

## 元信息
- **发送者**: [角色]
- **接收者**: [角色]
- **时间**: [时间戳]
- **类型**: [request/response/notification/task]
- **优先级**: [high/medium/low]

## 内容
[消息正文]

## 附件
- [相关文件路径]

## 期望响应
- [ ] 需要确认
- [ ] 需要执行任务
- [ ] 仅通知
```

## 角色通信矩阵

| 发送者 → 接收者 | 产品经理 | 项目经理 | 架构师 | 开发者 | 测试 | 审查者 |
|----------------|---------|---------|--------|--------|------|--------|
| **用户**       | ✅ 头脑风暴 | ❌ | ❌ | ❌ | ❌ | ❌ |
| **产品经理**   | ❌ | ✅ PRD | ❌ | ❌ | ❌ | ❌ |
| **项目经理**   | ❌ | ❌ | ✅ 任务 | ✅ 任务 | ✅ 任务 | ✅ 任务 |
| **架构师**     | ❌ | ✅ 设计 | ❌ | ✅ 指导 | ❌ | ❌ |
| **开发者**     | ❌ | ✅ 进度 | ❌ | ❌ | ✅ 提测 | ✅ 代码 |
| **测试**       | ❌ | ✅ 报告 | ❌ | ✅ Bug | ❌ | ❌ |
| **审查者**     | ❌ | ✅ 结果 | ❌ | ✅ 反馈 | ❌ | ❌ |

## 工作流程

### 1. 发送消息
```bash
# 在发送者的 outbox 创建消息
echo "消息内容" > .claude/shared/outbox/pm_to_project_manager_xxx.md
```

### 2. 传递消息（由项目经理窗口执行）
```bash
# 将消息从发送者的 outbox 移动到接收者的 inbox
mv .claude/shared/outbox/pm_to_project_manager_xxx.md .claude/shared/inbox/project_manager/
```

### 3. 接收消息
```bash
# 接收者检查 inbox
ls .claude/shared/inbox/project_manager/
```

## 目录结构
```
.claude/shared/
├── inbox/
│   ├── pm/              # 产品经理收件箱
│   ├── project_manager/ # 项目经理收件箱
│   ├── architect/       # 架构师收件箱
│   ├── developer/       # 开发者收件箱
│   ├── tester/          # 测试收件箱
│   └── reviewer/        # 审查者收件箱
├── outbox/
│   ├── pm/
│   ├── project_manager/
│   ├── architect/
│   ├── developer/
│   ├── tester/
│   └── reviewer/
└── knowledge/           # 共享知识库
    ├── decisions/       # 决策记录
    ├── lessons/         # 经验教训
    └── templates/       # 模板
```
