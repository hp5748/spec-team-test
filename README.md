# Claude Team 协作指南

## 🚀 快速开始

### 一键启动

```cmd
双击 start_team.bat
```

只需 **1 个窗口**，Claude 会自动通过 Agent 工具分发任务给团队成员。

---

## 🎯 Team 模式说明

```
┌─────────────────────────────────────────────────────┐
│              你的主窗口 (产品经理)                   │
│                                                     │
│   用户 ──对话──> PM ──Agent工具──> 自动分发任务     │
└─────────────────────────────────────────────────────┘
                          │
          ┌───────────────┼───────────────┐
          ↓               ↓               ↓
     [Agent:          [Agent:         [Agent:
      项目经理]         架构师]         开发者] ...
```

### 核心机制

| 工具 | 作用 |
|------|------|
| **Agent** | 启动子代理处理专门任务 |
| **Task** | 创建和跟踪任务进度 |
| **Memory** | 跨会话保持团队知识 |

---

## 👥 团队角色

| 角色 | 文件 | 职责 |
|------|------|------|
| 🟣 产品经理 | `.claude/agents/pm.md` | 与用户对话，整理需求 |
| 🔵 项目经理 | `.claude/agents/project_manager.md` | 任务分解与分配 |
| 🟢 架构师 | `.claude/agents/architect.md` | 系统架构设计 |
| 🔴 开发者 | `.claude/agents/developer.md` | 编写代码 |
| 🟡 测试 | `.claude/agents/tester.md` | 测试与Bug报告 |
| 🔵 审查者 | `.claude/agents/reviewer.md` | 代码审查 |

---

## 🔄 协作流程

### 在主窗口中输入：

```
你是产品经理。请阅读 .claude/agents/pm.md 了解角色。

当我描述需求后，使用 Agent 工具启动项目经理代理来处理任务。
```

### 流程示例

```
1. 用户: "我想做一个待办事项应用"
      ↓
2. PM: 与用户头脑风暴，整理需求
      ↓
3. PM: 使用 Agent 工具启动项目经理
      ↓
4. 项目经理: 分解任务，再启动其他代理
      ↓
5. 各代理完成后返回结果
      ↓
6. PM: 汇总结果，向用户汇报
```

---

## 📁 目录结构

```
spec-team-test/
├── .claude/
│   ├── agents/              # 角色定义（Agent启动时读取）
│   │   ├── pm.md
│   │   ├── project_manager.md
│   │   ├── architect.md
│   │   ├── developer.md
│   │   ├── tester.md
│   │   └── reviewer.md
│   ├── shared/              # 共享通信区（跨Agent通信）
│   └── memory/              # 持久化记忆
├── specs/                   # 文档目录
├── tasks/                   # 任务管理
└── src/                     # 源代码
```

---

## 💡 使用 Agent 工具示例

当 PM 需要启动项目经理时：

```
使用 Agent 工具，subagent_type="general-purpose"，让项目经理代理：
1. 阅读 .claude/agents/project_manager.md
2. 根据PRD分解任务
3. 返回任务列表
```

---

## 🎬 开始

1. **双击 `start_team.bat`** 启动主窗口
2. **告诉 PM 你的需求**
3. **PM 自动分发任务给团队**

开始你的团队协作！🚀
