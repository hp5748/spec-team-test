"""
数据采集模块
负责从各种数据源采集股票数据

模块包含：
- StockCollector: 股票数据采集器
- NewsCollector: 财经新闻采集器
"""

from .stock_collector import StockCollector
from .news_collector import NewsCollector

__all__ = [
    'StockCollector',
    'NewsCollector',
]

__version__ = '1.0.0'
