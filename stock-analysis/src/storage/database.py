"""
数据库管理模块
使用 SQLite 实现数据库的连接和基础操作
"""
import sqlite3
import logging
from pathlib import Path
from typing import Optional, List, Any
from contextlib import contextmanager

logger = logging.getLogger(__name__)


class Database:
    """SQLite 数据库管理类"""

    def __init__(self, db_path: str):
        """
        初始化数据库连接

        Args:
            db_path: 数据库文件路径
        """
        self.db_path = db_path
        self._connection: Optional[sqlite3.Connection] = None

        # 确保数据库目录存在
        db_dir = Path(db_path).parent
        db_dir.mkdir(parents=True, exist_ok=True)

        # 初始化连接
        self._get_connection()
        logger.info(f"数据库初始化完成: {db_path}")

    def _get_connection(self) -> sqlite3.Connection:
        """
        获取数据库连接

        Returns:
            sqlite3.Connection: 数据库连接对象
        """
        if self._connection is None:
            self._connection = sqlite3.connect(
                self.db_path,
                check_same_thread=False
            )
            self._connection.row_factory = sqlite3.Row
        return self._connection

    @contextmanager
    def transaction(self):
        """
        事务上下文管理器

        Usage:
            with db.transaction():
                db.execute(...)
                db.execute(...)
        """
        conn = self._get_connection()
        try:
            yield conn
            conn.commit()
        except Exception as e:
            conn.rollback()
            logger.error(f"事务执行失败，已回滚: {e}")
            raise

    def init_tables(self):
        """
        创建数据表
        包括：stocks（股票基本信息）、quotes（行情数据）、news（新闻数据）、watchlist（自选股）
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        try:
            # 创建股票基本信息表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS stocks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    symbol TEXT UNIQUE NOT NULL,
                    name TEXT NOT NULL,
                    industry TEXT,
                    sector TEXT,
                    list_date TEXT,
                    market TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')

            # 创建行情数据表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS quotes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    symbol TEXT NOT NULL,
                    trade_date TEXT NOT NULL,
                    open REAL,
                    close REAL,
                    high REAL,
                    low REAL,
                    volume REAL,
                    amount REAL,
                    turnover_rate REAL,
                    pe_ratio REAL,
                    pb_ratio REAL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(symbol, trade_date)
                )
            ''')

            # 创建新闻数据表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS news (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    content TEXT,
                    source TEXT,
                    publish_time TEXT,
                    url TEXT,
                    related_symbols TEXT,
                    sentiment TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')

            # 创建自选股表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS watchlist (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    symbol TEXT UNIQUE NOT NULL,
                    added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')

            # 创建索引以提高查询性能
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_quotes_symbol
                ON quotes(symbol)
            ''')
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_quotes_date
                ON quotes(trade_date)
            ''')
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_quotes_symbol_date
                ON quotes(symbol, trade_date)
            ''')
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_news_publish_time
                ON news(publish_time)
            ''')

            conn.commit()
            logger.info("数据表创建/检查完成")

        except sqlite3.Error as e:
            conn.rollback()
            logger.error(f"创建数据表失败: {e}")
            raise

    def execute(self, sql: str, params: tuple = None) -> int:
        """
        执行SQL语句（INSERT, UPDATE, DELETE）

        Args:
            sql: SQL语句
            params: 参数元组

        Returns:
            int: 影响的行数
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        try:
            if params:
                cursor.execute(sql, params)
            else:
                cursor.execute(sql)
            conn.commit()
            return cursor.rowcount
        except sqlite3.Error as e:
            conn.rollback()
            logger.error(f"SQL执行失败: {sql}, 错误: {e}")
            raise

    def execute_many(self, sql: str, params_list: List[tuple]) -> int:
        """
        批量执行SQL语句

        Args:
            sql: SQL语句
            params_list: 参数列表

        Returns:
            int: 影响的行数
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        try:
            cursor.executemany(sql, params_list)
            conn.commit()
            return cursor.rowcount
        except sqlite3.Error as e:
            conn.rollback()
            logger.error(f"批量SQL执行失败: {sql}, 错误: {e}")
            raise

    def query(self, sql: str, params: tuple = None) -> List[dict]:
        """
        查询数据

        Args:
            sql: SQL查询语句
            params: 参数元组

        Returns:
            List[dict]: 查询结果列表，每行数据为字典格式
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        try:
            if params:
                cursor.execute(sql, params)
            else:
                cursor.execute(sql)

            rows = cursor.fetchall()
            # 将 Row 对象转换为字典
            return [dict(row) for row in rows]
        except sqlite3.Error as e:
            logger.error(f"查询失败: {sql}, 错误: {e}")
            raise

    def query_one(self, sql: str, params: tuple = None) -> Optional[dict]:
        """
        查询单条数据

        Args:
            sql: SQL查询语句
            params: 参数元组

        Returns:
            Optional[dict]: 查询结果，无数据时返回 None
        """
        results = self.query(sql, params)
        return results[0] if results else None

    def close(self):
        """关闭数据库连接"""
        if self._connection:
            self._connection.close()
            self._connection = None
            logger.info("数据库连接已关闭")

    def __del__(self):
        """析构函数，确保连接关闭"""
        self.close()
