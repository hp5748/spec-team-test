# 接口设计文档

## 元信息
- **版本**: 2.0
- **创建时间**: 2026-03-04
- **创建者**: Architect Agent
- **状态**: 待评审

---

## 1. 概述

本文档定义了股票分析系统 v2.0 版本新增模块的接口规范，包括：
- 预警系统接口
- 自动化交易接口（预留）
- 模块间通信接口

---

## 2. 分析器接口

### 2.1 BaseAnalyzer 基类

```python
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
import pandas as pd


class BaseAnalyzer(ABC):
    """
    技术分析器基类

    所有技术指标分析器都应继承此类并实现 calculate 方法。
    """

    @property
    @abstractmethod
    def name(self) -> str:
        """分析器名称"""
        pass

    @property
    def description(self) -> str:
        """分析器描述"""
        return ""

    @property
    def default_params(self) -> Dict[str, Any]:
        """默认参数"""
        return {}

    @abstractmethod
    def calculate(self, df: pd.DataFrame, **kwargs) -> pd.DataFrame:
        """
        计算技术指标

        Args:
            df: 输入数据，必须包含以下列：
                - date/open/high/low/close/volume
            **kwargs: 指标参数

        Returns:
            pd.DataFrame: 包含计算结果的 DataFrame

        Raises:
            ValueError: 输入数据不符合要求
            InsufficientDataError: 数据量不足以计算
        """
        pass

    def validate_input(self, df: pd.DataFrame,
                       required_columns: list = None) -> bool:
        """
        验证输入数据

        Args:
            df: 输入数据
            required_columns: 必需的列名列表

        Returns:
            bool: 验证是否通过

        Raises:
            ValueError: 缺少必需列
        """
        if required_columns is None:
            required_columns = ['close']

        missing = [col for col in required_columns if col not in df.columns]
        if missing:
            raise ValueError(f"缺少必需列: {missing}")
        return True

    def get_min_periods(self, **kwargs) -> int:
        """
        获取计算所需的最小数据周期数

        Returns:
            int: 最小周期数
        """
        return 1
```

### 2.2 KDJ 分析器接口

```python
from dataclasses import dataclass
from typing import Tuple
import pandas as pd
import numpy as np


@dataclass
class KDJResult:
    """KDJ 计算结果"""
    k: pd.Series      # K 值
    d: pd.Series      # D 值
    j: pd.Series      # J 值
    signal: pd.Series # 信号 (1=金叉, -1=死叉, 0=无信号)


class KDJAnalyzer(BaseAnalyzer):
    """
    KDJ 指标分析器

    计算公式:
    RSV(N) = (Close - LowN) / (HighN - LowN) * 100
    K = SMA(RSV, M1)
    D = SMA(K, M2)
    J = 3 * K - 2 * D

    使用场景:
    - K > 80, D > 80: 超买区域
    - K < 20, D < 20: 超卖区域
    - K 上穿 D: 金叉买入信号
    - K 下穿 D: 死叉卖出信号
    """

    @property
    def name(self) -> str:
        return "KDJ"

    @property
    def description(self) -> str:
        return "随机指标，用于判断超买超卖"

    @property
    def default_params(self) -> Dict[str, Any]:
        return {
            'n': 9,    # RSV 周期
            'm1': 3,   # K 平滑周期
            'm2': 3    # D 平滑周期
        }

    def calculate(self, df: pd.DataFrame,
                  n: int = 9, m1: int = 3, m2: int = 3) -> pd.DataFrame:
        """
        计算 KDJ 指标

        Args:
            df: K线数据，需包含 high, low, close 列
            n: RSV 计算周期，默认 9
            m1: K 值平滑周期，默认 3
            m2: D 值平滑周期，默认 3

        Returns:
            pd.DataFrame: 包含 k, d, j, signal 列
        """
        self.validate_input(df, ['high', 'low', 'close'])

        # 计算 RSV
        low_n = df['low'].rolling(window=n).min()
        high_n = df['high'].rolling(window=n).max()
        rsv = (df['close'] - low_n) / (high_n - low_n) * 100

        # 计算 K, D, J
        k = rsv.ewm(alpha=1/m1, adjust=False).mean()
        d = k.ewm(alpha=1/m2, adjust=False).mean()
        j = 3 * k - 2 * d

        # 计算信号
        signal = self._calculate_signal(k, d)

        result = pd.DataFrame({
            'k': k,
            'd': d,
            'j': j,
            'signal': signal
        }, index=df.index)

        return result

    def _calculate_signal(self, k: pd.Series, d: pd.Series) -> pd.Series:
        """计算金叉死叉信号"""
        signal = pd.Series(0, index=k.index)

        # 金叉: K 上穿 D
        golden_cross = (k.shift(1) <= d.shift(1)) & (k > d)
        signal[golden_cross] = 1

        # 死叉: K 下穿 D
        death_cross = (k.shift(1) >= d.shift(1)) & (k < d)
        signal[death_cross] = -1

        return signal

    def get_min_periods(self, n: int = 9, **kwargs) -> int:
        return n
```

### 2.3 布林带分析器接口

```python
@dataclass
class BollingerBandsResult:
    """布林带计算结果"""
    upper_band: pd.Series    # 上轨
    middle_band: pd.Series   # 中轨
    lower_band: pd.Series    # 下轨
    bandwidth: pd.Series     # 带宽
    percent_b: pd.Series     # %B 指标


class BollingerBandsAnalyzer(BaseAnalyzer):
    """
    布林带指标分析器

    计算公式:
    中轨 = MA(Close, N)
    上轨 = 中轨 + P * StdDev(Close, N)
    下轨 = 中轨 - P * StdDev(Close, N)
    带宽 = (上轨 - 下轨) / 中轨 * 100
    %B = (Close - 下轨) / (上轨 - 下轨)

    使用场景:
    - 价格触及上轨: 可能超买
    - 价格触及下轨: 可能超卖
    - 带宽收窄: 可能即将突破
    - 带宽扩张: 趋势加强
    """

    @property
    def name(self) -> str:
        return "BollingerBands"

    @property
    def description(self) -> str:
        return "布林带指标，用于判断价格波动区间"

    @property
    def default_params(self) -> Dict[str, Any]:
        return {
            'n': 20,   # 移动平均周期
            'p': 2     # 标准差倍数
        }

    def calculate(self, df: pd.DataFrame,
                  n: int = 20, p: int = 2) -> pd.DataFrame:
        """
        计算布林带指标

        Args:
            df: K线数据，需包含 close 列
            n: 移动平均周期，默认 20
            p: 标准差倍数，默认 2

        Returns:
            pd.DataFrame: 包含 upper_band, middle_band, lower_band,
                         bandwidth, percent_b 列
        """
        self.validate_input(df, ['close'])

        # 计算中轨（移动平均）
        middle_band = df['close'].rolling(window=n).mean()

        # 计算标准差
        std = df['close'].rolling(window=n).std()

        # 计算上下轨
        upper_band = middle_band + p * std
        lower_band = middle_band - p * std

        # 计算带宽
        bandwidth = (upper_band - lower_band) / middle_band * 100

        # 计算 %B
        percent_b = (df['close'] - lower_band) / (upper_band - lower_band)

        result = pd.DataFrame({
            'upper_band': upper_band,
            'middle_band': middle_band,
            'lower_band': lower_band,
            'bandwidth': bandwidth,
            'percent_b': percent_b
        }, index=df.index)

        return result

    def get_min_periods(self, n: int = 20, **kwargs) -> int:
        return n
```

### 2.4 分析器工厂

```python
from typing import Type, Dict


class AnalyzerFactory:
    """
    分析器工厂

    用于创建和管理分析器实例。
    """

    _analyzers: Dict[str, Type[BaseAnalyzer]] = {}

    @classmethod
    def register(cls, analyzer_class: Type[BaseAnalyzer]):
        """注册分析器"""
        instance = analyzer_class()
        cls._analyzers[instance.name] = analyzer_class

    @classmethod
    def create(cls, name: str, **kwargs) -> BaseAnalyzer:
        """
        创建分析器实例

        Args:
            name: 分析器名称
            **kwargs: 初始化参数

        Returns:
            BaseAnalyzer: 分析器实例

        Raises:
            KeyError: 未注册的分析器
        """
        if name not in cls._analyzers:
            raise KeyError(f"未注册的分析器: {name}")
        return cls._analyzers[name](**kwargs)

    @classmethod
    def list_analyzers(cls) -> list:
        """获取所有已注册的分析器列表"""
        return list(cls._analyzers.keys())


# 注册分析器
AnalyzerFactory.register(MAAnalyzer)
AnalyzerFactory.register(MACDAnalyzer)
AnalyzerFactory.register(RSIAnalyzer)
AnalyzerFactory.register(KDJAnalyzer)
AnalyzerFactory.register(BollingerBandsAnalyzer)
```

---

## 3. 预警系统接口

### 3.1 预警配置接口

```python
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, List
from enum import Enum


class AlertType(Enum):
    """预警类型"""
    RISE = "rise"          # 涨幅预警
    FALL = "fall"          # 跌幅预警
    PRICE_ABOVE = "above"  # 价格突破
    PRICE_BELOW = "below"  # 价格跌破
    VOLUME = "volume"      # 成交量异常
    CUSTOM = "custom"      # 自定义


class AlertStatus(Enum):
    """预警状态"""
    ACTIVE = "active"      # 激活
    PAUSED = "paused"      # 暂停
    TRIGGERED = "triggered"  # 已触发
    EXPIRED = "expired"    # 已过期


@dataclass
class AlertConfig:
    """
    预警配置

    存储在 alert_configs 表中。
    """
    id: Optional[int] = None
    symbol: str = ""                    # 股票代码
    alert_type: AlertType = AlertType.RISE
    threshold: float = 0.0              # 阈值
    status: AlertStatus = AlertStatus.ACTIVE

    # 高级配置
    check_frequency: int = 60           # 检查频率（秒）
    cooldown_period: int = 3600         # 冷却期（秒）
    expire_at: Optional[datetime] = None  # 过期时间

    # 元数据
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    note: str = ""                      # 备注

    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            'id': self.id,
            'symbol': self.symbol,
            'alert_type': self.alert_type.value,
            'threshold': self.threshold,
            'status': self.status.value,
            'check_frequency': self.check_frequency,
            'cooldown_period': self.cooldown_period,
            'expire_at': self.expire_at.isoformat() if self.expire_at else None,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat(),
            'note': self.note
        }

    @classmethod
    def from_dict(cls, data: dict) -> 'AlertConfig':
        """从字典创建"""
        return cls(
            id=data.get('id'),
            symbol=data.get('symbol', ''),
            alert_type=AlertType(data.get('alert_type', 'rise')),
            threshold=data.get('threshold', 0.0),
            status=AlertStatus(data.get('status', 'active')),
            check_frequency=data.get('check_frequency', 60),
            cooldown_period=data.get('cooldown_period', 3600),
            expire_at=datetime.fromisoformat(data['expire_at']) if data.get('expire_at') else None,
            created_at=datetime.fromisoformat(data['created_at']) if data.get('created_at') else datetime.now(),
            updated_at=datetime.fromisoformat(data['updated_at']) if data.get('updated_at') else datetime.now(),
            note=data.get('note', '')
        )
```

### 3.2 预警历史接口

```python
@dataclass
class AlertHistory:
    """
    预警历史记录

    存储在 alert_history 表中。
    """
    id: Optional[int] = None
    config_id: int                       # 关联的配置 ID
    symbol: str = ""                     # 股票代码
    alert_type: AlertType = AlertType.RISE
    threshold: float = 0.0               # 触发时的阈值
    actual_value: float = 0.0            # 实际触发值
    price_at_trigger: float = 0.0        # 触发时的价格
    triggered_at: datetime = field(default_factory=datetime.now)
    notified: bool = False               # 是否已通知
    acknowledged: bool = False           # 是否已确认
    acknowledged_at: Optional[datetime] = None

    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            'id': self.id,
            'config_id': self.config_id,
            'symbol': self.symbol,
            'alert_type': self.alert_type.value,
            'threshold': self.threshold,
            'actual_value': self.actual_value,
            'price_at_trigger': self.price_at_trigger,
            'triggered_at': self.triggered_at.isoformat(),
            'notified': self.notified,
            'acknowledged': self.acknowledged,
            'acknowledged_at': self.acknowledged_at.isoformat() if self.acknowledged_at else None
        }
```

### 3.3 预警管理器接口

```python
from abc import ABC, abstractmethod
from typing import List, Optional


class IAlertManager(ABC):
    """
    预警管理器接口

    负责预警配置的 CRUD 操作。
    """

    @abstractmethod
    def create_alert(self, config: AlertConfig) -> AlertConfig:
        """
        创建预警配置

        Args:
            config: 预警配置

        Returns:
            AlertConfig: 创建后的配置（包含 ID）
        """
        pass

    @abstractmethod
    def update_alert(self, config: AlertConfig) -> AlertConfig:
        """
        更新预警配置

        Args:
            config: 预警配置

        Returns:
            AlertConfig: 更新后的配置
        """
        pass

    @abstractmethod
    def delete_alert(self, alert_id: int) -> bool:
        """
        删除预警配置

        Args:
            alert_id: 预警 ID

        Returns:
            bool: 是否删除成功
        """
        pass

    @abstractmethod
    def get_alert(self, alert_id: int) -> Optional[AlertConfig]:
        """
        获取单个预警配置

        Args:
            alert_id: 预警 ID

        Returns:
            Optional[AlertConfig]: 预警配置，不存在时返回 None
        """
        pass

    @abstractmethod
    def get_alerts_by_symbol(self, symbol: str) -> List[AlertConfig]:
        """
        获取指定股票的预警配置列表

        Args:
            symbol: 股票代码

        Returns:
            List[AlertConfig]: 预警配置列表
        """
        pass

    @abstractmethod
    def get_active_alerts(self) -> List[AlertConfig]:
        """
        获取所有激活状态的预警配置

        Returns:
            List[AlertConfig]: 激活状态的预警配置列表
        """
        pass

    @abstractmethod
    def pause_alert(self, alert_id: int) -> bool:
        """暂停预警"""
        pass

    @abstractmethod
    def resume_alert(self, alert_id: int) -> bool:
        """恢复预警"""
        pass
```

### 3.4 预警检查器接口

```python
class IAlertChecker(ABC):
    """
    预警检查器接口

    负责检查预警条件是否触发。
    """

    @abstractmethod
    def check_alert(self, config: AlertConfig,
                    current_data: dict) -> Optional[AlertHistory]:
        """
        检查单个预警是否触发

        Args:
            config: 预警配置
            current_data: 当前行情数据

        Returns:
            Optional[AlertHistory]: 触发时返回历史记录，否则返回 None
        """
        pass

    @abstractmethod
    def check_all_alerts(self) -> List[AlertHistory]:
        """
        检查所有激活状态的预警

        Returns:
            List[AlertHistory]: 触发的预警历史记录列表
        """
        pass
```

### 3.5 通知器接口

```python
class INotifier(ABC):
    """
    通知器接口

    负责发送预警通知。
    """

    @property
    @abstractmethod
    def name(self) -> str:
        """通知器名称"""
        pass

    @abstractmethod
    def send(self, alert: AlertHistory) -> bool:
        """
        发送通知

        Args:
            alert: 预警历史记录

        Returns:
            bool: 是否发送成功
        """
        pass

    @abstractmethod
    def is_available(self) -> bool:
        """
        检查通知器是否可用

        Returns:
            bool: 是否可用
        """
        pass


class SystemNotifier(INotifier):
    """
    系统内通知器

    通过 Streamlit session state 实现弹窗通知。
    """

    @property
    def name(self) -> str:
        return "system"

    def send(self, alert: AlertHistory) -> bool:
        """发送系统内通知"""
        # 实现逻辑在 Web 层
        pass

    def is_available(self) -> bool:
        return True


class NotifierFactory:
    """通知器工厂"""

    _notifiers: Dict[str, INotifier] = {}

    @classmethod
    def register(cls, notifier: INotifier):
        """注册通知器"""
        cls._notifiers[notifier.name] = notifier

    @classmethod
    def get(cls, name: str) -> Optional[INotifier]:
        """获取通知器"""
        return cls._notifiers.get(name)

    @classmethod
    def get_all_available(cls) -> List[INotifier]:
        """获取所有可用的通知器"""
        return [n for n in cls._notifiers.values() if n.is_available()]
```

---

## 4. 自动化交易接口（预留）

### 4.1 交易策略接口

```python
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from typing import Optional, List
from enum import Enum


class SignalType(Enum):
    """交易信号类型"""
    BUY = "buy"
    SELL = "sell"
    HOLD = "hold"


class OrderType(Enum):
    """订单类型"""
    MARKET = "market"       # 市价单
    LIMIT = "limit"         # 限价单
    STOP = "stop"           # 止损单
    STOP_LIMIT = "stop_limit"  # 止损限价单


class OrderStatus(Enum):
    """订单状态"""
    PENDING = "pending"
    SUBMITTED = "submitted"
    FILLED = "filled"
    PARTIALLY_FILLED = "partially_filled"
    CANCELLED = "cancelled"
    REJECTED = "rejected"


@dataclass
class TradingSignal:
    """交易信号"""
    symbol: str
    signal_type: SignalType
    price: Optional[float] = None
    quantity: Optional[int] = None
    confidence: float = 0.0          # 信号置信度 0-1
    reason: str = ""                 # 信号原因
    timestamp: datetime = None
    strategy_name: str = ""          # 产生信号的策略名称

    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now()


@dataclass
class Order:
    """订单"""
    id: Optional[str] = None
    symbol: str = ""
    order_type: OrderType = OrderType.MARKET
    side: str = "buy"                # buy/sell
    quantity: int = 0
    price: Optional[float] = None    # 限价单价格
    stop_price: Optional[float] = None  # 止损价格
    status: OrderStatus = OrderStatus.PENDING
    filled_quantity: int = 0
    filled_price: float = 0.0
    created_at: datetime = None
    updated_at: datetime = None
    message: str = ""                # 拒绝/取消原因

    def __post_init__(self):
        if self.created_at is None:
            self.created_at = datetime.now()
        if self.updated_at is None:
            self.updated_at = datetime.now()


class ITradingStrategy(ABC):
    """
    交易策略接口

    定义交易策略的标准接口，用于生成交易信号。
    """

    @property
    @abstractmethod
    def name(self) -> str:
        """策略名称"""
        pass

    @property
    @abstractmethod
    def description(self) -> str:
        """策略描述"""
        pass

    @abstractmethod
    def generate_signal(self, symbol: str,
                        market_data: pd.DataFrame,
                        position: Optional['Position'] = None) -> TradingSignal:
        """
        生成交易信号

        Args:
            symbol: 股票代码
            market_data: 市场数据 DataFrame
            position: 当前持仓信息

        Returns:
            TradingSignal: 交易信号
        """
        pass

    @abstractmethod
    def get_required_indicators(self) -> List[str]:
        """
        获取策略所需的技术指标列表

        Returns:
            List[str]: 指标名称列表
        """
        pass

    @abstractmethod
    def get_params(self) -> dict:
        """获取策略参数"""
        pass

    @abstractmethod
    def set_params(self, params: dict):
        """设置策略参数"""
        pass
```

### 4.2 交易执行接口

```python
@dataclass
class Position:
    """持仓信息"""
    symbol: str = ""
    quantity: int = 0
    available_quantity: int = 0      # 可用数量
    cost_price: float = 0.0          # 成本价
    current_price: float = 0.0       # 当前价
    market_value: float = 0.0        # 市值
    profit_loss: float = 0.0         # 盈亏
    profit_loss_percent: float = 0.0  # 盈亏百分比
    updated_at: datetime = None

    def __post_init__(self):
        if self.updated_at is None:
            self.updated_at = datetime.now()


@dataclass
class AccountInfo:
    """账户信息"""
    total_asset: float = 0.0         # 总资产
    cash: float = 0.0                # 可用现金
    market_value: float = 0.0        # 持仓市值
    profit_loss_today: float = 0.0   # 当日盈亏
    profit_loss_total: float = 0.0   # 总盈亏


class ITradingBroker(ABC):
    """
    交易执行接口

    定义与券商系统交互的标准接口。
    注意：此接口仅预留，暂不实现具体券商对接。
    """

    @property
    @abstractmethod
    def name(self) -> str:
        """券商名称"""
        pass

    @abstractmethod
    def connect(self, credentials: dict) -> bool:
        """
        连接券商系统

        Args:
            credentials: 认证信息（账户、密码等）

        Returns:
            bool: 是否连接成功
        """
        pass

    @abstractmethod
    def disconnect(self) -> bool:
        """断开连接"""
        pass

    @abstractmethod
    def is_connected(self) -> bool:
        """检查连接状态"""
        pass

    @abstractmethod
    def submit_order(self, order: Order) -> Order:
        """
        提交订单

        Args:
            order: 订单信息

        Returns:
            Order: 提交后的订单（包含 ID 和状态）
        """
        pass

    @abstractmethod
    def cancel_order(self, order_id: str) -> bool:
        """
        取消订单

        Args:
            order_id: 订单 ID

        Returns:
            bool: 是否取消成功
        """
        pass

    @abstractmethod
    def get_order(self, order_id: str) -> Optional[Order]:
        """
        查询订单

        Args:
            order_id: 订单 ID

        Returns:
            Optional[Order]: 订单信息
        """
        pass

    @abstractmethod
    def get_orders(self, symbol: str = None,
                   status: OrderStatus = None) -> List[Order]:
        """
        查询订单列表

        Args:
            symbol: 股票代码（可选）
            status: 订单状态（可选）

        Returns:
            List[Order]: 订单列表
        """
        pass

    @abstractmethod
    def get_account_info(self) -> AccountInfo:
        """
        获取账户信息

        Returns:
            AccountInfo: 账户信息
        """
        pass
```

### 4.3 仓位管理接口

```python
class IPositionManager(ABC):
    """
    仓位管理接口

    负责持仓管理和风险控制。
    """

    @abstractmethod
    def get_position(self, symbol: str) -> Optional[Position]:
        """
        获取指定股票的持仓

        Args:
            symbol: 股票代码

        Returns:
            Optional[Position]: 持仓信息
        """
        pass

    @abstractmethod
    def get_all_positions(self) -> List[Position]:
        """
        获取所有持仓

        Returns:
            List[Position]: 持仓列表
        """
        pass

    @abstractmethod
    def calculate_position_size(self, symbol: str,
                                signal: TradingSignal,
                                account_info: AccountInfo) -> int:
        """
        计算建议仓位大小

        Args:
            symbol: 股票代码
            signal: 交易信号
            account_info: 账户信息

        Returns:
            int: 建议买入/卖出数量
        """
        pass

    @abstractmethod
    def check_risk_limit(self, symbol: str,
                         quantity: int,
                         account_info: AccountInfo) -> bool:
        """
        检查是否超出风险限制

        Args:
            symbol: 股票代码
            quantity: 交易数量
            account_info: 账户信息

        Returns:
            bool: 是否在风险限制内
        """
        pass

    @abstractmethod
    def get_max_position_size(self, symbol: str,
                               account_info: AccountInfo) -> int:
        """
        获取最大允许持仓数量

        Args:
            symbol: 股票代码
            account_info: 账户信息

        Returns:
            int: 最大持仓数量
        """
        pass
```

### 4.4 交易引擎接口（高层整合）

```python
class ITradingEngine(ABC):
    """
    交易引擎接口

    整合策略、执行和仓位管理的高层接口。
    """

    @abstractmethod
    def register_strategy(self, strategy: ITradingStrategy):
        """注册交易策略"""
        pass

    @abstractmethod
    def unregister_strategy(self, strategy_name: str):
        """注销交易策略"""
        pass

    @abstractmethod
    def set_broker(self, broker: ITradingBroker):
        """设置交易执行器"""
        pass

    @abstractmethod
    def run_once(self, symbol: str) -> Optional[Order]:
        """
        执行一次交易检查

        Args:
            symbol: 股票代码

        Returns:
            Optional[Order]: 生成的订单（如果有）
        """
        pass

    @abstractmethod
    def start(self, symbols: List[str]):
        """启动自动交易（持续运行）"""
        pass

    @abstractmethod
    def stop(self):
        """停止自动交易"""
        pass

    @abstractmethod
    def get_status(self) -> dict:
        """获取引擎状态"""
        pass
```

---

## 5. 模块间通信接口

### 5.1 数据仓库接口扩展

```python
class IAlertRepository(ABC):
    """预警数据仓库接口"""

    @abstractmethod
    def save_config(self, config: AlertConfig) -> AlertConfig:
        """保存预警配置"""
        pass

    @abstractmethod
    def get_config(self, config_id: int) -> Optional[AlertConfig]:
        """获取预警配置"""
        pass

    @abstractmethod
    def get_configs_by_symbol(self, symbol: str) -> List[AlertConfig]:
        """获取指定股票的预警配置"""
        pass

    @abstractmethod
    def get_active_configs(self) -> List[AlertConfig]:
        """获取所有激活的预警配置"""
        pass

    @abstractmethod
    def delete_config(self, config_id: int) -> bool:
        """删除预警配置"""
        pass

    @abstractmethod
    def save_history(self, history: AlertHistory) -> AlertHistory:
        """保存预警历史"""
        pass

    @abstractmethod
    def get_histories(self, symbol: str = None,
                      limit: int = 100) -> List[AlertHistory]:
        """获取预警历史"""
        pass

    @abstractmethod
    def acknowledge_history(self, history_id: int) -> bool:
        """确认预警历史"""
        pass

    @abstractmethod
    def cleanup_old_histories(self, days: int = 30) -> int:
        """清理旧历史记录"""
        pass
```

### 5.2 事件总线接口（可选）

```python
from typing import Callable, Any


class IEventBus(ABC):
    """
    事件总线接口

    用于模块间的松耦合通信。
    """

    @abstractmethod
    def subscribe(self, event_type: str,
                  handler: Callable[[Any], None]):
        """
        订阅事件

        Args:
            event_type: 事件类型
            handler: 事件处理函数
        """
        pass

    @abstractmethod
    def unsubscribe(self, event_type: str,
                    handler: Callable[[Any], None]):
        """取消订阅"""
        pass

    @abstractmethod
    def publish(self, event_type: str, data: Any):
        """
        发布事件

        Args:
            event_type: 事件类型
            data: 事件数据
        """
        pass


# 预定义事件类型
class EventType:
    """事件类型常量"""
    ALERT_TRIGGERED = "alert.triggered"
    ALERT_ACKNOWLEDGED = "alert.acknowledged"
    PRICE_UPDATED = "price.updated"
    SIGNAL_GENERATED = "signal.generated"
    ORDER_FILLED = "order.filled"
```

---

## 6. 错误处理

### 6.1 自定义异常

```python
class StockAnalysisError(Exception):
    """股票分析系统基础异常"""
    pass


class InsufficientDataError(StockAnalysisError):
    """数据不足异常"""
    pass


class AlertConfigError(StockAnalysisError):
    """预警配置错误"""
    pass


class AlertTriggerError(StockAnalysisError):
    """预警触发错误"""
    pass


class TradingError(StockAnalysisError):
    """交易错误"""
    pass


class BrokerConnectionError(TradingError):
    """券商连接错误"""
    pass


class OrderError(TradingError):
    """订单错误"""
    pass


class RiskLimitError(TradingError):
    """风险限制错误"""
    pass
```

---

## 7. 接口依赖关系图

```
┌───────────────────────────────────────────────────────────────┐
│                      Trading Engine                            │
│  ┌─────────────────────────────────────────────────────────┐  │
│  │                   ITradingEngine                        │  │
│  └─────────────────────────────────────────────────────────┘  │
│           │                    │                    │          │
│           ▼                    ▼                    ▼          │
│  ┌─────────────┐      ┌─────────────┐      ┌─────────────┐   │
│  │ ITrading    │      │ ITrading    │      │ IPosition   │   │
│  │ Strategy    │      │ Broker      │      │ Manager     │   │
│  └─────────────┘      └─────────────┘      └─────────────┘   │
└───────────────────────────────────────────────────────────────┘

┌───────────────────────────────────────────────────────────────┐
│                       Alert System                             │
│  ┌─────────────────────────────────────────────────────────┐  │
│  │                   IAlertManager                         │  │
│  └─────────────────────────────────────────────────────────┘  │
│           │                    │                               │
│           ▼                    ▼                               │
│  ┌─────────────┐      ┌─────────────┐                        │
│  │ IAlert      │      │ INotifier   │                        │
│  │ Checker     │      │             │                        │
│  └─────────────┘      └─────────────┘                        │
│           │                                                   │
│           ▼                                                   │
│  ┌─────────────┐                                             │
│  │ IAlert      │                                             │
│  │ Repository  │                                             │
│  └─────────────┘                                             │
└───────────────────────────────────────────────────────────────┘

┌───────────────────────────────────────────────────────────────┐
│                      Analyzer Module                           │
│  ┌─────────────────────────────────────────────────────────┐  │
│  │                   BaseAnalyzer                          │  │
│  └─────────────────────────────────────────────────────────┘  │
│           │                                                    │
│     ┌─────┴─────┬─────────────┬─────────────┐                │
│     ▼           ▼             ▼             ▼                │
│  ┌───────┐  ┌───────┐   ┌───────┐   ┌───────────┐           │
│  │  MA   │  │ MACD  │   │  RSI  │   │ KDJ/Boll  │           │
│  └───────┘  └───────┘   └───────┘   └───────────┘           │
│                                                                │
│  ┌─────────────────────────────────────────────────────────┐  │
│  │                 AnalyzerFactory                         │  │
│  └─────────────────────────────────────────────────────────┘  │
└───────────────────────────────────────────────────────────────┘
```

---

## 8. 变更历史

| 版本 | 日期 | 变更内容 | 作者 |
|------|------|----------|------|
| 2.0 | 2026-03-04 | 初始版本，包含预警系统接口和交易接口定义 | Architect Agent |
