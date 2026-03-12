# 系统架构设计文档 v2.0

## 元信息
- **版本**: 2.0
- **创建时间**: 2026-03-04
- **创建者**: Architect Agent
- **状态**: 待评审

---

## 1. 概述

### 1.1 项目背景
股票分析系统是一个面向个人投资者的股票分析工具，基于 AkShare 免费数据源，提供实时行情查看、自选股管理、技术分析等功能。本次 v2.0 版本新增 KDJ 指标、布林带指标、预警系统和自动化交易接口预留。

### 1.2 设计目标
- 扩展技术分析能力（KDJ、布林带）
- 实现预警配置与触发机制
- 预留自动化交易扩展接口
- 保持系统模块化和可扩展性

### 1.3 设计原则
| 原则 | 说明 |
|------|------|
| 单一职责 | 每个模块只负责一个功能领域 |
| 开闭原则 | 对扩展开放，对修改关闭 |
| 依赖倒置 | 高层模块不依赖低层模块，都依赖抽象接口 |
| 接口隔离 | 使用专用接口，避免大而全的接口 |

---

## 2. 系统架构

### 2.1 整体架构图

```
┌─────────────────────────────────────────────────────────────────────────┐
│                           Presentation Layer                             │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │                    Streamlit Web App (app.py)                    │   │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐           │   │
│  │  │  首页    │ │ 自选股   │ │ 技术分析 │ │  预警    │           │   │
│  │  └──────────┘ └──────────┘ └──────────┘ └──────────┘           │   │
│  └─────────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                           Business Layer                                 │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │                      Analyzers Module                            │   │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐           │   │
│  │  │   MA     │ │  MACD    │ │   KDJ    │ │ Bollinger│           │   │
│  │  │ Analyzer │ │ Analyzer │ │ Analyzer │ │  Bands   │           │   │
│  │  └──────────┘ └──────────┘ └──────────┘ └──────────┘           │   │
│  │  ┌──────────┐ ┌──────────┐                                     │   │
│  │  │   RSI    │ │ Alert    │                                     │   │
│  │  │ Analyzer │ │ Manager  │                                     │   │
│  │  └──────────┘ └──────────┘                                     │   │
│  └─────────────────────────────────────────────────────────────────┘   │
│                                                                          │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │                    Trading Interface (预留)                      │   │
│  │  ┌──────────────┐ ┌──────────────┐ ┌──────────────┐            │   │
│  │  │ ITrading     │ │ ITrading     │ │ IPosition    │            │   │
│  │  │ Strategy     │ │ Broker       │ │ Manager      │            │   │
│  │  └──────────────┘ └──────────────┘ └──────────────┘            │   │
│  └─────────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                            Data Layer                                    │
│  ┌──────────────────────┐    ┌──────────────────────┐                  │
│  │   Collectors         │    │     Storage          │                  │
│  │  ┌────────────────┐  │    │  ┌────────────────┐  │                  │
│  │  │ StockCollector │  │    │  │   Database     │  │                  │
│  │  │ (AkShare)      │  │    │  │   (SQLite)     │  │                  │
│  │  └────────────────┘  │    │  └────────────────┘  │                  │
│  │  ┌────────────────┐  │    │  ┌────────────────┐  │                  │
│  │  │ NewsCollector  │  │    │  │ StockRepository│  │                  │
│  │  └────────────────┘  │    │  └────────────────┘  │                  │
│  │                      │    │  ┌────────────────┐  │                  │
│  │                      │    │  │ AlertRepository│  │                  │
│  │                      │    │  └────────────────┘  │                  │
│  └──────────────────────┘    └──────────────────────┘                  │
└─────────────────────────────────────────────────────────────────────────┘
```

### 2.2 模块划分

| 模块 | 职责 | 关键技术 | 文件路径 |
|------|------|----------|----------|
| **collectors** | 数据采集 | AkShare, pandas | src/collectors/ |
| **storage** | 数据持久化 | SQLite | src/storage/ |
| **analyzers** | 技术分析计算 | pandas, numpy | src/analyzers/ |
| **alerts** | 预警管理 | SQLite, Observer模式 | src/alerts/ |
| **trading** | 交易接口（预留） | 抽象接口 | src/trading/ |
| **web** | Web界面 | Streamlit, Plotly | src/web/ |

### 2.3 数据流图

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│   AkShare   │────▶│  Collector  │────▶│  Database   │
│   API       │     │             │     │  (SQLite)   │
└─────────────┘     └─────────────┘     └─────────────┘
                                               │
                                               ▼
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│   Web UI    │◀────│  Analyzer   │◀────│ Repository  │
│ (Streamlit) │     │  Module     │     │             │
└─────────────┘     └─────────────┘     └─────────────┘
       │
       │              ┌─────────────┐
       └─────────────▶│    Alert    │
                      │   Manager   │
                      └─────────────┘
```

---

## 3. 新增模块详细设计

### 3.1 KDJ 指标模块

#### 3.1.1 模块结构
```
src/analyzers/
├── __init__.py
├── base_analyzer.py      # 分析器基类
├── ma_analyzer.py        # MA 指标
├── macd_analyzer.py      # MACD 指标
├── rsi_analyzer.py       # RSI 指标
├── kdj_analyzer.py       # KDJ 指标 (新增)
└── bollinger_analyzer.py # 布林带指标 (新增)
```

#### 3.1.2 计算逻辑设计
```python
class KDJAnalyzer(BaseAnalyzer):
    """
    KDJ 指标计算器

    计算公式:
    RSV(N) = (Close - LowN) / (HighN - LowN) * 100
    K = SMA(RSV, M1)
    D = SMA(K, M2)
    J = 3 * K - 2 * D

    默认参数: N=9, M1=3, M2=3
    """

    def calculate(self, df: pd.DataFrame,
                  n: int = 9, m1: int = 3, m2: int = 3) -> pd.DataFrame:
        # 实现 KDJ 计算逻辑
        pass
```

#### 3.1.3 与现有模块集成
- 继承 `BaseAnalyzer` 基类
- 通过 `AnalyzerFactory` 统一创建
- 返回标准格式 DataFrame 便于可视化

### 3.2 布林带指标模块

#### 3.2.1 计算逻辑设计
```python
class BollingerBandsAnalyzer(BaseAnalyzer):
    """
    布林带指标计算器

    计算公式:
    中轨 = MA(Close, N)
    上轨 = 中轨 + P * StdDev(Close, N)
    下轨 = 中轨 - P * StdDev(Close, N)

    默认参数: N=20, P=2
    """

    def calculate(self, df: pd.DataFrame,
                  n: int = 20, p: int = 2) -> pd.DataFrame:
        # 实现布林带计算逻辑
        pass
```

#### 3.2.2 数据流设计
```
quotes DataFrame → BollingerBandsAnalyzer.calculate()
    → DataFrame[upper_band, middle_band, lower_band, bandwidth]
    → Plotly 可视化
```

### 3.3 预警系统

#### 3.3.1 系统架构
```
┌─────────────────────────────────────────────────────────┐
│                    Alert System                          │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐     │
│  │ AlertConfig │  │ AlertEngine │  │  Notifier   │     │
│  │   Manager   │──▶│  (Checker)  │──▶│  (Sender)   │     │
│  └─────────────┘  └─────────────┘  └─────────────┘     │
│         │                │                              │
│         ▼                ▼                              │
│  ┌─────────────┐  ┌─────────────┐                      │
│  │ AlertConfig │  │ AlertHistory│                      │
│  │  Repository │  │  Repository │                      │
│  └─────────────┘  └─────────────┘                      │
└─────────────────────────────────────────────────────────┘
```

#### 3.3.2 预警触发机制
```
┌──────────────┐    ┌──────────────┐    ┌──────────────┐
│  Quote Data  │───▶│ Alert Checker│───▶│  Condition   │
│   (实时)     │    │   (定时)     │    │  Evaluation  │
└──────────────┘    └──────────────┘    └──────────────┘
                                               │
                    ┌──────────────────────────┤
                    │                          │
                    ▼                          ▼
            ┌──────────────┐          ┌──────────────┐
            │   Triggered  │          │   Not        │
            │    Alert     │          │  Triggered   │
            └──────────────┘          └──────────────┘
                    │
                    ▼
            ┌──────────────┐
            │  Save to     │
            │  History     │
            └──────────────┘
```

#### 3.3.3 通知系统接口
```python
class INotifier(ABC):
    """通知发送接口"""

    @abstractmethod
    def send(self, alert: Alert) -> bool:
        """发送预警通知"""
        pass

class SystemNotifier(INotifier):
    """系统内弹窗通知"""

    def send(self, alert: Alert) -> bool:
        # 实现 Streamlit 弹窗通知
        pass
```

### 3.4 自动化交易接口

#### 3.4.1 接口层次结构
```
src/trading/
├── __init__.py
├── interfaces/
│   ├── __init__.py
│   ├── i_strategy.py       # ITradingStrategy
│   ├── i_broker.py         # ITradingBroker
│   └── i_position.py       # IPositionManager
├── models/
│   ├── __init__.py
│   ├── order.py            # Order, OrderType, OrderStatus
│   ├── position.py         # Position
│   └── signal.py           # TradingSignal
└── README.md               # 模块说明
```

#### 3.4.2 核心接口定义
详见 `interface_design.md` 文档。

---

## 4. 技术选型

| 层次 | 技术选择 | 版本 | 理由 |
|------|----------|------|------|
| **语言** | Python | 3.13+ | 生态丰富，适合数据分析 |
| **数据源** | AkShare | latest | 免费、稳定的财经数据 API |
| **数据库** | SQLite | 3.x | 轻量级、零配置、本地存储 |
| **Web框架** | Streamlit | latest | 快速构建数据应用 |
| **可视化** | Plotly | latest | 交互式图表 |
| **数据处理** | pandas | 2.x | 数据分析标准库 |
| **数值计算** | numpy | 2.x | 高性能数值计算 |

### 4.1 新增依赖
```
# requirements.txt 新增
numpy>=2.0.0        # 数值计算（可能已有）
pandas>=2.0.0       # 数据处理（可能已有）
```

---

## 5. 配置扩展

### 5.1 AnalyzerConfig 扩展
```python
@dataclass
class AnalyzerConfig:
    # 现有配置
    ma_periods: List[int] = field(default_factory=lambda: [5, 10, 20, 60, 120, 250])
    rsi_period: int = 14
    macd_fast: int = 12
    macd_slow: int = 26
    macd_signal: int = 9

    # 新增配置
    kdj_n: int = 9          # KDJ N 参数
    kdj_m1: int = 3         # KDJ M1 参数
    kdj_m2: int = 3         # KDJ M2 参数
    bollinger_n: int = 20   # 布林带 N 参数
    bollinger_p: int = 2    # 布林带 P 参数
```

### 5.2 新增 AlertConfig
```python
@dataclass
class AlertConfig:
    """预警配置"""
    check_interval: int = 60        # 检查间隔（秒）
    max_history_days: int = 30      # 历史保留天数
    default_rise_threshold: float = 5.0   # 默认涨幅阈值
    default_fall_threshold: float = -5.0  # 默认跌幅阈值
```

---

## 6. 非功能性设计

### 6.1 性能设计
| 指标 | 目标 | 策略 |
|------|------|------|
| 页面加载 | <= 3s | 数据缓存、懒加载 |
| 指标计算 | <= 500ms | pandas 向量化计算 |
| 预警检查 | <= 100ms | 批量查询、索引优化 |

### 6.2 可扩展性设计
- **分析器扩展**: 继承 BaseAnalyzer，注册到 AnalyzerFactory
- **通知渠道扩展**: 实现 INotifier 接口
- **交易策略扩展**: 实现 ITradingStrategy 接口
- **券商接入扩展**: 实现 ITradingBroker 接口

### 6.3 可维护性设计
- 模块化设计，职责单一
- 完整的单元测试覆盖
- 清晰的接口文档
- 遵循 PEP 8 代码规范

---

## 7. 部署架构

### 7.1 本地部署
```
┌─────────────────────────────────────┐
│          Local Machine              │
│  ┌───────────────────────────────┐  │
│  │     Python Environment        │  │
│  │  ┌─────────────────────────┐  │  │
│  │  │   Streamlit Server      │  │  │
│  │  │   (Port 8501)           │  │  │
│  │  └─────────────────────────┘  │  │
│  │  ┌─────────────────────────┐  │  │
│  │  │   SQLite Database       │  │  │
│  │  │   (data/*.db)           │  │  │
│  │  └─────────────────────────┘  │  │
│  └───────────────────────────────┘  │
└─────────────────────────────────────┘
```

### 7.2 目录结构（扩展后）
```
stock-analysis/
├── config/
│   ├── __init__.py
│   └── settings.py          # 配置（需扩展）
├── data/
│   └── stock_analysis.db    # SQLite 数据库
├── logs/
├── src/
│   ├── analyzers/           # 分析模块（需扩展）
│   │   ├── __init__.py
│   │   ├── base_analyzer.py
│   │   ├── ma_analyzer.py
│   │   ├── macd_analyzer.py
│   │   ├── rsi_analyzer.py
│   │   ├── kdj_analyzer.py      # 新增
│   │   └── bollinger_analyzer.py # 新增
│   ├── alerts/              # 预警模块（新增）
│   │   ├── __init__.py
│   │   ├── alert_manager.py
│   │   ├── alert_checker.py
│   │   ├── alert_config.py
│   │   └── notifiers/
│   │       ├── __init__.py
│   │       ├── base_notifier.py
│   │       └── system_notifier.py
│   ├── collectors/
│   │   ├── __init__.py
│   │   ├── stock_collector.py
│   │   └── news_collector.py
│   ├── storage/
│   │   ├── __init__.py
│   │   ├── database.py
│   │   ├── stock_repository.py
│   │   ├── news_repository.py
│   │   └── alert_repository.py  # 新增
│   ├── trading/             # 交易接口（新增）
│   │   ├── __init__.py
│   │   ├── interfaces/
│   │   │   ├── __init__.py
│   │   │   ├── i_strategy.py
│   │   │   ├── i_broker.py
│   │   │   └── i_position.py
│   │   └── models/
│   │       ├── __init__.py
│   │       ├── order.py
│   │       ├── position.py
│   │       └── signal.py
│   └── web/
│       ├── __init__.py
│       ├── app.py
│       ├── pages/           # 页面模块（需扩展）
│       │   ├── 1_watchlist.py
│       │   ├── 2_analysis.py    # 新增
│       │   └── 3_alerts.py      # 新增
│       └── components/      # 组件模块
│           ├── __init__.py
│           ├── charts.py
│           └── alerts.py
├── tests/                   # 测试目录
│   ├── test_analyzers/
│   ├── test_alerts/
│   └── test_trading/
├── main.py
├── run_server.py
├── requirements.txt
└── README.md
```

---

## 8. 风险与缓解措施

| 风险 | 等级 | 缓解措施 |
|------|------|----------|
| AkShare API 限流 | 中 | 请求频率控制、数据缓存 |
| SQLite 并发限制 | 低 | 单用户场景，风险可控 |
| 预警检查延迟 | 低 | 定时任务、合理间隔设置 |
| 交易接口误用 | 中 | 接口仅预留，不实现实际交易 |

---

## 9. 附录

### 9.1 参考资料
- AkShare 文档: https://akshare.akfamily.xyz/
- Streamlit 文档: https://docs.streamlit.io/
- KDJ 指标原理: https://www.investopedia.com/
- 布林带原理: https://www.investopedia.com/terms/b/bollingerbands.asp

### 9.2 变更历史
| 版本 | 日期 | 变更内容 | 作者 |
|------|------|----------|------|
| 2.0 | 2026-03-04 | 初始版本，包含 KDJ、布林带、预警、交易接口 | Architect Agent |
