#!/usr/bin/env python3
"""
股票分析平台入口文件
"""
import sys
from pathlib import Path

# 添加项目根目录到 Python 路径
PROJECT_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECT_ROOT))

from config.settings import settings, DATABASE_PATH, WEB_CONFIG
import argparse
import logging


def setup_logging():
    """配置日志"""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=[
            logging.StreamHandler(),
        ]
    )
    return logging.getLogger(__name__)


def init_database():
    """初始化数据库"""
    logger = logging.getLogger(__name__)
    logger.info(f"Initializing database: {DATABASE_PATH}")
    from src.storage import Database
    db = Database(str(DATABASE_PATH))
    db.init_tables()
    logger.info("Database initialized successfully")


def start_collector():
    """启动数据采集服务"""
    logger = logging.getLogger(__name__)
    logger.info("启动数据采集服务...")
    # TODO: 实现数据采集启动逻辑
    pass


def start_web():
    """启动 Web 界面"""
    logger = logging.getLogger(__name__)
    logger.info("启动 Web 界面...")
    import subprocess
    web_path = PROJECT_ROOT / "src" / "web" / "app.py"
    subprocess.run([
        sys.executable, "-m", "streamlit", "run",
        str(web_path),
        "--server.port", "8501",
        "--browser.gatherUsageStats", "false"
    ])


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="股票分析平台")
    parser.add_argument(
        "command",
        choices=["init", "collect", "web", "all"],
        help="执行命令: init(初始化), collect(采集数据), web(启动Web界面), all(全部)"
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        help="启用调试模式"
    )

    args = parser.parse_args()

    # 目录已在settings初始化时自动创建

    # 配置日志
    logger = setup_logging()
    if args.debug:
        logging.getLogger().setLevel(logging.DEBUG)

    logger.info("=" * 50)
    logger.info("股票分析平台启动")
    logger.info("=" * 50)

    try:
        if args.command == "init":
            init_database()
        elif args.command == "collect":
            start_collector()
        elif args.command == "web":
            start_web()
        elif args.command == "all":
            init_database()
            start_collector()
            start_web()
    except KeyboardInterrupt:
        logger.info("用户中断，程序退出")
    except Exception as e:
        logger.error(f"程序异常: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
