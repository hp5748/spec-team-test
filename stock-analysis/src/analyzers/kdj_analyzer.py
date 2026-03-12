"""
KDJ 指标分析器

KDJ 随机指标（Stochastic Oscillator）是一种动量指标，
用于判断股票的超买超卖状态和价格趋势反转信号。

计算公式:
    RSV(N) = (Close - LowN) / (HighN - LowN) * 100
    K = SMA(RSV, M1)
    D = SMA(K, M2)
    J = 3 * K - 2 * D

使用场景:
    - K > 80, D > 80: 超买区域，可能回调
    - K < 20, D < 20: 超卖区域，可能反弹
    - K 上穿 D: 金叉买入信号
    - K 下穿 D: 死叉卖出信号

默认参数: N=9, M1=3, M2=3
"""

from typing import Dict, Any, Optional
import pandas as pd
import numpy as np

from .base_analyzer import BaseAnalyzer, InsufficientDataError


class KDJAnalyzer(BaseAnalyzer):
    """
    KDJ 随机指标分析器

    参数:
        N: RSV 计算周期，默认 9
        M1: K 值平滑周期，默认 3
        M2: D 值平滑周期，默认 3
    """

    @property
    def name(self) -> str:
        """分析器名称"""
        return "KDJ"

    @property
    def description(self) -> str:
        """分析器描述"""
        return "KDJ 随机指标，用于判断超买超卖"

    @property
    def default_params(self) -> Dict[str, Any]:
        """默认参数"""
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

        Raises:
            ValueError: 输入数据不符合要求（缺少必要列或参数无效）
            InsufficientDataError: 数据量不足以计算
        """
        # 验证参数
        if n <= 0 or m1 <= 0 or m2 <= 0:
            raise ValueError("参数 n, m1, m2 必须为正整数")

        # 验证输入数据
        self.validate_input(df, ['high', 'low', 'close'])

        # 检查数据量是否足够
        if len(df) < n:
            raise InsufficientDataError(
                f"数据量不足: 需要 {n} 条数据，实际 {len(df)} 条"
            )

        # 计算 RSV (Raw Stochastic Value)
        # RSV = (Close - LowN) / (HighN - LowN) * 100
        low_n = df['low'].rolling(window=n, min_periods=n).min()
        high_n = df['high'].rolling(window=n, min_periods=n).max()

        # 避免除零错误：当 high_n == low_n 时，RSV 设为 50
        price_range = high_n - low_n
        rsv = np.where(
            price_range != 0,
            (df['close'] - low_n) / price_range * 100,
            50.0  # 当价格区间为 0 时，RSV 设为中间值
        )
        rsv = pd.Series(rsv, index=df.index)

        # 计算 K 值（RSV 的 M1 周期指数移动平均）
        # 使用 EWM (Exponential Weighted Functions) 实现 SMA
        # alpha = 1/m1 相当于平滑因子
        k = rsv.ewm(alpha=1/m1, adjust=False).mean()

        # 计算 D 值（K 的 M2 周期指数移动平均）
        d = k.ewm(alpha=1/m2, adjust=False).mean()

        # 计算 J 值 = 3K - 2D
        j = 3 * k - 2 * d

        # 计算交易信号
        signal = self._calculate_signal(k, d)

        # 构建结果 DataFrame
        result = pd.DataFrame({
            'k': k,
            'd': d,
            'j': j,
            'signal': signal
        }, index=df.index)

        return result

    def _calculate_signal(self, k: pd.Series, d: pd.Series) -> pd.Series:
        """
        计算金叉死叉信号

        Args:
            k: K 值序列
            d: D 值序列

        Returns:
            pd.Series: 信号序列
                - 1: 金叉（K 上穿 D）
                - -1: 死叉（K 下穿 D）
                - 0: 无信号
        """
        signal = pd.Series(0, index=k.index, dtype=int)

        # 获取前一天的 K 和 D 值
        k_prev = k.shift(1)
        d_prev = d.shift(1)

        # 金叉条件：前一天 K <= D，当天 K > D
        # 使用 NaN 安全比较
        golden_cross = (k_prev <= d_prev) | k_prev.isna() | d_prev.isna()
        golden_cross = golden_cross & (k > d) & k.notna() & d.notna()
        golden_cross = golden_cross & k_prev.notna() & d_prev.notna()
        # 精确条件：前一天 K <= D 且当天 K > D
        golden_cross_exact = (k_prev <= d_prev) & (k > d)
        signal[golden_cross_exact] = 1

        # 死叉条件：前一天 K >= D，当天 K < D
        death_cross_exact = (k_prev >= d_prev) & (k < d)
        signal[death_cross_exact] = -1

        return signal

    def get_min_periods(self, n: int = 9, **kwargs) -> int:
        """
        获取计算所需的最小数据周期数

        Args:
            n: RSV 计算周期

        Returns:
            int: 最小周期数
        """
        return n

    def analyze(self, data: pd.DataFrame,
                n: int = 9, m1: int = 3, m2: int = 3) -> Dict[str, Any]:
        """
        分析数据，计算 KDJ 指标

        Args:
            data: 包含 high, low, close 列的 DataFrame
            n: RSV 计算周期，默认 9
            m1: K 值平滑周期，默认 3
            m2: D 值平滑周期，默认 3

        Returns:
            包含 K, D, J 值的字典
        """
        result = self.calculate(data, n=n, m1=m1, m2=m2)

        # 获取最新的 KDJ 值
        latest = result.iloc[-1]

        return {
            'k': latest['k'] if pd.notna(latest['k']) else None,
            'd': latest['d'] if pd.notna(latest['d']) else None,
            'j': latest['j'] if pd.notna(latest['j']) else None,
            'signal': int(latest['signal']) if pd.notna(latest['signal']) else 0
        }

    def get_signals(self, data: pd.DataFrame,
                    n: int = 9, m1: int = 3, m2: int = 3) -> Dict[str, Any]:
        """
        检测交易信号

        Args:
            data: 包含 high, low, close 列的 DataFrame
            n: RSV 计算周期，默认 9
            m1: K 值平滑周期，默认 3
            m2: D 值平滑周期，默认 3

        Returns:
            包含金叉/死叉信号的字典
        """
        result = self.calculate(data, n=n, m1=m1, m2=m2)

        # 获取最近的信号
        signals = result[result['signal'] != 0]

        if len(signals) == 0:
            return {
                'latest_signal': None,
                'golden_crosses': [],
                'death_crosses': []
            }

        # 获取金叉和死叉
        golden_crosses = result[result['signal'] == 1]
        death_crosses = result[result['signal'] == -1]

        latest_signal_row = signals.iloc[-1]

        return {
            'latest_signal': {
                'type': 'golden_cross' if latest_signal_row['signal'] == 1 else 'death_cross',
                'k': latest_signal_row['k'],
                'd': latest_signal_row['d'],
                'j': latest_signal_row['j']
            },
            'golden_crosses': golden_crosses[['k', 'd', 'j']].to_dict('records'),
            'death_crosses': death_crosses[['k', 'd', 'j']].to_dict('records')
        }
