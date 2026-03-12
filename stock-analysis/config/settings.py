"""
股票分析平台配置文件
"""
import os
from pathlib import Path
from dataclasses import dataclass, field
from typing import List


@dataclass
class DatabaseConfig:
    """数据库配置"""
    path: str = ""
    url: str = ""


@dataclass
class CollectorConfig:
    """数据采集配置"""
    default_stocks: List[str] = field(default_factory=lambda: [
        "000001",  # 平安银行
        "000002",  # 万科A
        "600000",  # 浦发银行
        "600036",  # 招商银行
        "600519",  # 贵州茅台
    ])
    interval: int = 300
    max_retries: int = 3
    timeout: int = 30


@dataclass
class AnalyzerConfig:
    """分析配置"""
    ma_periods: List[int] = field(default_factory=lambda: [5, 10, 20, 60, 120, 250])
    rsi_period: int = 14
    macd_fast: int = 12
    macd_slow: int = 26
    macd_signal: int = 9


@dataclass
class WebConfig:
    """Web界面配置"""
    page_title: str = "股票分析平台"
    page_icon: str = "📈"
    initial_sidebar_state: str = "expanded"


@dataclass
class Settings:
    """全局配置"""
    base_dir: Path = field(default_factory=lambda: Path(__file__).resolve().parent.parent)
    data_dir: Path = None
    log_dir: Path = None
    log_level: str = "INFO"
    log_format: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    database: DatabaseConfig = field(default_factory=DatabaseConfig)
    collector: CollectorConfig = field(default_factory=CollectorConfig)
    analyzer: AnalyzerConfig = field(default_factory=AnalyzerConfig)
    web: WebConfig = field(default_factory=WebConfig)

    def __post_init__(self):
        """初始化后设置路径"""
        self.data_dir = self.base_dir / "data"
        self.log_dir = self.base_dir / "logs"
        self.database.path = str(self.data_dir / "stock_analysis.db")
        self.database.url = f"sqlite:///{self.database.path}"
        self._ensure_directories()

    def _ensure_directories(self):
        """确保必要的目录存在"""
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.log_dir.mkdir(parents=True, exist_ok=True)


# 全局配置实例
settings = Settings()

# 兼容旧代码的变量
BASE_DIR = settings.base_dir
DATA_DIR = settings.data_dir
DATABASE_PATH = settings.database.path
DATABASE_URL = settings.database.url
LOG_DIR = settings.log_dir
LOG_LEVEL = settings.log_level
LOG_FORMAT = settings.log_format
COLLECTOR_CONFIG = {
    "default_stocks": settings.collector.default_stocks,
    "interval": settings.collector.interval,
    "max_retries": settings.collector.max_retries,
    "timeout": settings.collector.timeout,
}
ANALYZER_CONFIG = {
    "ma_periods": settings.analyzer.ma_periods,
    "rsi_period": settings.analyzer.rsi_period,
    "macd_fast": settings.analyzer.macd_fast,
    "macd_slow": settings.analyzer.macd_slow,
    "macd_signal": settings.analyzer.macd_signal,
}
WEB_CONFIG = {
    "page_title": settings.web.page_title,
    "page_icon": settings.web.page_icon,
    "initial_sidebar_state": settings.web.initial_sidebar_state,
}
