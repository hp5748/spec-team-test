"""
技术分析器基类

所有技术指标分析器都应继承此类并实现 calculate 方法。
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional
import pandas as pd


class InsufficientDataError(Exception):
    """数据不足异常"""

    def __init__(self, message: str = "数据量不足以计算"):
        self.message = message
        super().__init__(self.message)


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
        """
        pass

    def validate_input(self, df: pd.DataFrame,
                       required_columns: List[str] = None) -> bool:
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

        if df is None or df.empty:
            raise ValueError("输入数据为空")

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
