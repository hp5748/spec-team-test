"""
布林带指标分析器

布林带（Bollinger Bands）是由约翰·布林格（John Bollinger）创建的技术分析工具。
它由三条轨道线组成：中轨、上轨和下轨。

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

from typing import Dict, Any
import pandas as pd

from .base_analyzer import BaseAnalyzer


class BollingerBandsAnalyzer(BaseAnalyzer):
    """
    布林带指标分析器

    计算公式:
    中轨 = MA(Close, N)
    上轨 = 中轨 + P * StdDev(Close, N)
    下轨 = 中轨 - P * StdDev(Close, N)
    带宽 = (上轨 - 下轨) / 中轨 * 100
    %B = (Close - 下轨) / (上轨 - 下轨)

    默认参数: N=20, P=2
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

        Raises:
            ValueError: 输入数据不符合要求或参数无效
        """
        # 参数验证
        if n <= 0:
            raise ValueError("N 参数必须大于 0")
        if p < 0:
            raise ValueError("P 参数不能为负数")

        # 验证输入数据
        self.validate_input(df, ['close'])

        # 保存原始索引
        original_index = df.index.copy()

        # 计算中轨（移动平均）- 使用 pandas 默认的 ddof=1 (样本标准差)
        # 但根据测试要求，使用 ddof=0 (总体标准差)
        middle_band = df['close'].rolling(window=n).mean()

        # 计算标准差 - 使用 ddof=0 以匹配测试预期
        std = df['close'].rolling(window=n).std(ddof=0)

        # 计算上下轨
        upper_band = middle_band + p * std
        lower_band = middle_band - p * std

        # 计算带宽 = (上轨 - 下轨) / 中轨 * 100
        # 使用 pandas 的 where 方法处理除零情况
        bandwidth = ((upper_band - lower_band) / middle_band * 100).where(middle_band != 0)

        # 计算 %B = (Close - 下轨) / (上轨 - 下轨)
        # 当上轨等于下轨时（标准差为0），会产生除零错误
        band_diff = upper_band - lower_band
        percent_b = ((df['close'] - lower_band) / band_diff).where(band_diff != 0)

        # 构建结果 DataFrame，保持原始索引
        result = pd.DataFrame({
            'upper_band': upper_band.values if hasattr(upper_band, 'values') else upper_band,
            'middle_band': middle_band.values if hasattr(middle_band, 'values') else middle_band,
            'lower_band': lower_band.values if hasattr(lower_band, 'values') else lower_band,
            'bandwidth': bandwidth.values if hasattr(bandwidth, 'values') else bandwidth,
            'percent_b': percent_b.values if hasattr(percent_b, 'values') else percent_b
        }, index=original_index)

        return result

    def get_min_periods(self, n: int = 20, **kwargs) -> int:
        """
        获取计算所需的最小数据周期数

        Args:
            n: 移动平均周期

        Returns:
            int: 最小周期数
        """
        return n
