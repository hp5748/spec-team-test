"""
股票数据仓库模块
负责股票基本信息和行情数据的存储与查询
"""
import pandas as pd
import logging
from typing import Optional, List
from datetime import datetime

from .database import Database

logger = logging.getLogger(__name__)


class StockRepository:
    """股票数据仓库类"""

    def __init__(self, db: Database):
        """
        初始化股票数据仓库

        Args:
            db: 数据库实例
        """
        self.db = db

    def save_stock(self, stock_data: dict) -> int:
        """
        保存股票基本信息

        Args:
            stock_data: 股票数据字典，包含 symbol, name, industry 等字段

        Returns:
            int: 影响的行数
        """
        sql = '''
            INSERT OR REPLACE INTO stocks
            (symbol, name, industry, sector, list_date, market, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        '''
        params = (
            stock_data.get('symbol'),
            stock_data.get('name'),
            stock_data.get('industry'),
            stock_data.get('sector'),
            stock_data.get('list_date'),
            stock_data.get('market'),
            datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        )

        try:
            rowcount = self.db.execute(sql, params)
            logger.debug(f"保存股票信息: {stock_data.get('symbol')}")
            return rowcount
        except Exception as e:
            logger.error(f"保存股票信息失败: {e}")
            raise

    def save_stocks_batch(self, stocks_data: List[dict]) -> int:
        """
        批量保存股票基本信息

        Args:
            stocks_data: 股票数据列表

        Returns:
            int: 影响的行数
        """
        sql = '''
            INSERT OR REPLACE INTO stocks
            (symbol, name, industry, sector, list_date, market, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        '''
        now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        params_list = [
            (
                stock.get('symbol'),
                stock.get('name'),
                stock.get('industry'),
                stock.get('sector'),
                stock.get('list_date'),
                stock.get('market'),
                now
            )
            for stock in stocks_data
        ]

        try:
            rowcount = self.db.execute_many(sql, params_list)
            logger.info(f"批量保存股票信息: {len(stocks_data)} 条")
            return rowcount
        except Exception as e:
            logger.error(f"批量保存股票信息失败: {e}")
            raise

    def save_quotes(self, quotes_data: pd.DataFrame) -> int:
        """
        批量保存行情数据

        Args:
            quotes_data: 行情数据 DataFrame，需包含以下列：
                - symbol: 股票代码
                - trade_date: 交易日期
                - open: 开盘价
                - close: 收盘价
                - high: 最高价
                - low: 最低价
                - volume: 成交量
                - amount: 成交额（可选）
                - turnover_rate: 换手率（可选）
                - pe_ratio: 市盈率（可选）
                - pb_ratio: 市净率（可选）

        Returns:
            int: 影响的行数
        """
        if quotes_data.empty:
            logger.warning("行情数据为空，跳过保存")
            return 0

        # 确保必要的列存在
        required_cols = ['symbol', 'trade_date']
        for col in required_cols:
            if col not in quotes_data.columns:
                raise ValueError(f"缺少必要列: {col}")

        sql = '''
            INSERT OR REPLACE INTO quotes
            (symbol, trade_date, open, close, high, low, volume,
             amount, turnover_rate, pe_ratio, pb_ratio)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        '''

        # 准备参数列表
        params_list = []
        for _, row in quotes_data.iterrows():
            params = (
                str(row.get('symbol', '')),
                str(row.get('trade_date', '')),
                row.get('open'),
                row.get('close'),
                row.get('high'),
                row.get('low'),
                row.get('volume'),
                row.get('amount'),
                row.get('turnover_rate'),
                row.get('pe_ratio'),
                row.get('pb_ratio')
            )
            params_list.append(params)

        try:
            rowcount = self.db.execute_many(sql, params_list)
            logger.info(f"批量保存行情数据: {len(params_list)} 条")
            return rowcount
        except Exception as e:
            logger.error(f"批量保存行情数据失败: {e}")
            raise

    def get_stock_list(self) -> pd.DataFrame:
        """
        获取所有股票列表

        Returns:
            pd.DataFrame: 股票列表
        """
        sql = '''
            SELECT symbol, name, industry, sector, list_date, market
            FROM stocks
            ORDER BY symbol
        '''

        try:
            results = self.db.query(sql)
            df = pd.DataFrame(results)
            logger.debug(f"获取股票列表: {len(df)} 条")
            return df
        except Exception as e:
            logger.error(f"获取股票列表失败: {e}")
            return pd.DataFrame()

    def get_stock_info(self, symbol: str) -> Optional[dict]:
        """
        获取单个股票的基本信息

        Args:
            symbol: 股票代码

        Returns:
            Optional[dict]: 股票信息，不存在时返回 None
        """
        sql = '''
            SELECT symbol, name, industry, sector, list_date, market
            FROM stocks
            WHERE symbol = ?
        '''

        try:
            result = self.db.query_one(sql, (symbol,))
            return result
        except Exception as e:
            logger.error(f"获取股票信息失败: {symbol}, 错误: {e}")
            return None

    def get_quotes(
        self,
        symbol: str,
        start_date: str = None,
        end_date: str = None
    ) -> pd.DataFrame:
        """
        查询行情数据

        Args:
            symbol: 股票代码
            start_date: 开始日期 (格式: YYYY-MM-DD)
            end_date: 结束日期 (格式: YYYY-MM-DD)

        Returns:
            pd.DataFrame: 行情数据
        """
        sql = '''
            SELECT symbol, trade_date, open, close, high, low,
                   volume, amount, turnover_rate, pe_ratio, pb_ratio
            FROM quotes
            WHERE symbol = ?
        '''
        params = [symbol]

        if start_date:
            sql += ' AND trade_date >= ?'
            params.append(start_date)

        if end_date:
            sql += ' AND trade_date <= ?'
            params.append(end_date)

        sql += ' ORDER BY trade_date'

        try:
            results = self.db.query(sql, tuple(params))
            df = pd.DataFrame(results)
            logger.debug(f"查询行情数据: {symbol}, {len(df)} 条")
            return df
        except Exception as e:
            logger.error(f"查询行情数据失败: {symbol}, 错误: {e}")
            return pd.DataFrame()

    def get_latest_quotes(self, symbols: List[str] = None) -> pd.DataFrame:
        """
        获取最新行情数据

        Args:
            symbols: 股票代码列表，为 None 时获取所有股票

        Returns:
            pd.DataFrame: 最新行情数据
        """
        if symbols:
            placeholders = ','.join(['?' for _ in symbols])
            sql = f'''
                SELECT q.*
                FROM quotes q
                INNER JOIN (
                    SELECT symbol, MAX(trade_date) as max_date
                    FROM quotes
                    WHERE symbol IN ({placeholders})
                    GROUP BY symbol
                ) latest ON q.symbol = latest.symbol
                         AND q.trade_date = latest.max_date
            '''
            params = tuple(symbols)
        else:
            sql = '''
                SELECT q.*
                FROM quotes q
                INNER JOIN (
                    SELECT symbol, MAX(trade_date) as max_date
                    FROM quotes
                    GROUP BY symbol
                ) latest ON q.symbol = latest.symbol
                         AND q.trade_date = latest.max_date
            '''
            params = None

        try:
            results = self.db.query(sql, params)
            df = pd.DataFrame(results)
            logger.debug(f"获取最新行情数据: {len(df)} 条")
            return df
        except Exception as e:
            logger.error(f"获取最新行情数据失败: {e}")
            return pd.DataFrame()

    def save_watchlist(self, symbols: List[str]) -> int:
        """
        保存自选股列表

        Args:
            symbols: 股票代码列表

        Returns:
            int: 影响的行数
        """
        sql = '''
            INSERT OR REPLACE INTO watchlist (symbol, added_at)
            VALUES (?, ?)
        '''
        now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        params_list = [(symbol, now) for symbol in symbols]

        try:
            rowcount = self.db.execute_many(sql, params_list)
            logger.info(f"保存自选股列表: {len(symbols)} 条")
            return rowcount
        except Exception as e:
            logger.error(f"保存自选股列表失败: {e}")
            raise

    def add_to_watchlist(self, symbol: str) -> int:
        """
        添加单只股票到自选股

        Args:
            symbol: 股票代码

        Returns:
            int: 影响的行数
        """
        sql = '''
            INSERT OR IGNORE INTO watchlist (symbol, added_at)
            VALUES (?, ?)
        '''
        now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        try:
            rowcount = self.db.execute(sql, (symbol, now))
            logger.info(f"添加自选股: {symbol}")
            return rowcount
        except Exception as e:
            logger.error(f"添加自选股失败: {symbol}, 错误: {e}")
            raise

    def remove_from_watchlist(self, symbol: str) -> int:
        """
        从自选股中移除股票

        Args:
            symbol: 股票代码

        Returns:
            int: 影响的行数
        """
        sql = 'DELETE FROM watchlist WHERE symbol = ?'

        try:
            rowcount = self.db.execute(sql, (symbol,))
            logger.info(f"移除自选股: {symbol}")
            return rowcount
        except Exception as e:
            logger.error(f"移除自选股失败: {symbol}, 错误: {e}")
            raise

    def get_watchlist(self) -> List[str]:
        """
        获取自选股列表

        Returns:
            List[str]: 股票代码列表
        """
        sql = 'SELECT symbol FROM watchlist ORDER BY added_at'

        try:
            results = self.db.query(sql)
            symbols = [row['symbol'] for row in results]
            logger.debug(f"获取自选股列表: {len(symbols)} 条")
            return symbols
        except Exception as e:
            logger.error(f"获取自选股列表失败: {e}")
            return []

    def get_watchlist_with_info(self) -> pd.DataFrame:
        """
        获取自选股列表（包含股票基本信息）

        Returns:
            pd.DataFrame: 自选股信息
        """
        sql = '''
            SELECT s.symbol, s.name, s.industry, s.sector, w.added_at
            FROM watchlist w
            LEFT JOIN stocks s ON w.symbol = s.symbol
            ORDER BY w.added_at
        '''

        try:
            results = self.db.query(sql)
            df = pd.DataFrame(results)
            logger.debug(f"获取自选股详细信息: {len(df)} 条")
            return df
        except Exception as e:
            logger.error(f"获取自选股详细信息失败: {e}")
            return pd.DataFrame()

    def clear_old_quotes(self, days: int = 365) -> int:
        """
        清理旧的行情数据

        Args:
            days: 保留最近多少天的数据

        Returns:
            int: 删除的行数
        """
        sql = '''
            DELETE FROM quotes
            WHERE trade_date < date('now', ?)
        '''

        try:
            rowcount = self.db.execute(sql, (f'-{days} days',))
            logger.info(f"清理旧行情数据: 删除 {rowcount} 条")
            return rowcount
        except Exception as e:
            logger.error(f"清理旧行情数据失败: {e}")
            raise
