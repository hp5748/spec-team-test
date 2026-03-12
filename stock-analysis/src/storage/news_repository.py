"""
新闻数据仓库模块
负责新闻数据的存储与查询
"""
import pandas as pd
import logging
from typing import Optional
from datetime import datetime
import json

from .database import Database

logger = logging.getLogger(__name__)


class NewsRepository:
    """新闻数据仓库类"""

    def __init__(self, db: Database):
        """
        初始化新闻数据仓库

        Args:
            db: 数据库实例
        """
        self.db = db

    def save_news(self, news_data: pd.DataFrame) -> int:
        """
        批量保存新闻

        Args:
            news_data: 新闻数据 DataFrame，需包含以下列：
                - title: 新闻标题
                - content: 新闻内容（可选）
                - source: 新闻来源（可选）
                - publish_time: 发布时间
                - url: 新闻链接（可选）
                - related_symbols: 相关股票代码（可选，可以是列表或逗号分隔的字符串）
                - sentiment: 情感标签（可选，如 positive/negative/neutral）

        Returns:
            int: 影响的行数
        """
        if news_data.empty:
            logger.warning("新闻数据为空，跳过保存")
            return 0

        # 确保必要的列存在
        if 'title' not in news_data.columns:
            raise ValueError("缺少必要列: title")

        sql = '''
            INSERT INTO news
            (title, content, source, publish_time, url, related_symbols, sentiment)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        '''

        # 准备参数列表
        params_list = []
        for _, row in news_data.iterrows():
            # 处理 related_symbols 字段
            related_symbols = row.get('related_symbols')
            if isinstance(related_symbols, list):
                related_symbols = ','.join(related_symbols)
            elif related_symbols is None:
                related_symbols = ''

            params = (
                str(row.get('title', '')),
                row.get('content'),
                row.get('source'),
                row.get('publish_time'),
                row.get('url'),
                related_symbols,
                row.get('sentiment')
            )
            params_list.append(params)

        try:
            rowcount = self.db.execute_many(sql, params_list)
            logger.info(f"批量保存新闻数据: {len(params_list)} 条")
            return rowcount
        except Exception as e:
            logger.error(f"批量保存新闻数据失败: {e}")
            raise

    def save_single_news(self, news_item: dict) -> int:
        """
        保存单条新闻

        Args:
            news_item: 新闻数据字典

        Returns:
            int: 影响的行数
        """
        sql = '''
            INSERT INTO news
            (title, content, source, publish_time, url, related_symbols, sentiment)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        '''

        # 处理 related_symbols 字段
        related_symbols = news_item.get('related_symbols')
        if isinstance(related_symbols, list):
            related_symbols = ','.join(related_symbols)
        elif related_symbols is None:
            related_symbols = ''

        params = (
            news_item.get('title'),
            news_item.get('content'),
            news_item.get('source'),
            news_item.get('publish_time'),
            news_item.get('url'),
            related_symbols,
            news_item.get('sentiment')
        )

        try:
            rowcount = self.db.execute(sql, params)
            logger.debug(f"保存单条新闻: {news_item.get('title')}")
            return rowcount
        except Exception as e:
            logger.error(f"保存单条新闻失败: {e}")
            raise

    def get_news(
        self,
        symbol: str = None,
        limit: int = 50,
        start_time: str = None,
        end_time: str = None,
        source: str = None,
        sentiment: str = None
    ) -> pd.DataFrame:
        """
        获取新闻

        Args:
            symbol: 股票代码，为 None 时获取所有新闻
            limit: 返回条数限制
            start_time: 开始时间
            end_time: 结束时间
            source: 新闻来源
            sentiment: 情感标签

        Returns:
            pd.DataFrame: 新闻数据
        """
        sql = '''
            SELECT id, title, content, source, publish_time, url,
                   related_symbols, sentiment, created_at
            FROM news
            WHERE 1=1
        '''
        params = []

        # 按股票代码筛选
        if symbol:
            sql += " AND (related_symbols LIKE ? OR related_symbols LIKE ? OR related_symbols LIKE ?)"
            params.extend([
                f'{symbol}',           # 只有一个股票代码
                f'%,{symbol},%',       # 在中间
                f'{symbol},%',         # 在开头
                f'%,{symbol}'          # 在结尾
            ])

        # 按时间范围筛选
        if start_time:
            sql += ' AND publish_time >= ?'
            params.append(start_time)

        if end_time:
            sql += ' AND publish_time <= ?'
            params.append(end_time)

        # 按来源筛选
        if source:
            sql += ' AND source = ?'
            params.append(source)

        # 按情感筛选
        if sentiment:
            sql += ' AND sentiment = ?'
            params.append(sentiment)

        sql += ' ORDER BY publish_time DESC LIMIT ?'
        params.append(limit)

        try:
            results = self.db.query(sql, tuple(params))
            df = pd.DataFrame(results)
            logger.debug(f"查询新闻: {len(df)} 条")
            return df
        except Exception as e:
            logger.error(f"查询新闻失败: {e}")
            return pd.DataFrame()

    def get_news_by_id(self, news_id: int) -> Optional[dict]:
        """
        根据ID获取新闻详情

        Args:
            news_id: 新闻ID

        Returns:
            Optional[dict]: 新闻详情，不存在时返回 None
        """
        sql = '''
            SELECT id, title, content, source, publish_time, url,
                   related_symbols, sentiment, created_at
            FROM news
            WHERE id = ?
        '''

        try:
            result = self.db.query_one(sql, (news_id,))
            return result
        except Exception as e:
            logger.error(f"获取新闻详情失败: {news_id}, 错误: {e}")
            return None

    def search_news(
        self,
        keyword: str,
        limit: int = 50
    ) -> pd.DataFrame:
        """
        搜索新闻（按标题或内容关键词）

        Args:
            keyword: 搜索关键词
            limit: 返回条数限制

        Returns:
            pd.DataFrame: 新闻数据
        """
        sql = '''
            SELECT id, title, content, source, publish_time, url,
                   related_symbols, sentiment, created_at
            FROM news
            WHERE title LIKE ? OR content LIKE ?
            ORDER BY publish_time DESC
            LIMIT ?
        '''
        search_pattern = f'%{keyword}%'
        params = (search_pattern, search_pattern, limit)

        try:
            results = self.db.query(sql, params)
            df = pd.DataFrame(results)
            logger.debug(f"搜索新闻: 关键词 '{keyword}', {len(df)} 条")
            return df
        except Exception as e:
            logger.error(f"搜索新闻失败: {keyword}, 错误: {e}")
            return pd.DataFrame()

    def get_news_count(
        self,
        symbol: str = None,
        start_time: str = None,
        end_time: str = None
    ) -> int:
        """
        获取新闻数量统计

        Args:
            symbol: 股票代码
            start_time: 开始时间
            end_time: 结束时间

        Returns:
            int: 新闻数量
        """
        sql = 'SELECT COUNT(*) as count FROM news WHERE 1=1'
        params = []

        if symbol:
            sql += " AND related_symbols LIKE ?"
            params.append(f'%{symbol}%')

        if start_time:
            sql += ' AND publish_time >= ?'
            params.append(start_time)

        if end_time:
            sql += ' AND publish_time <= ?'
            params.append(end_time)

        try:
            result = self.db.query_one(sql, tuple(params))
            return result['count'] if result else 0
        except Exception as e:
            logger.error(f"获取新闻数量失败: {e}")
            return 0

    def get_news_sources(self) -> list:
        """
        获取所有新闻来源列表

        Returns:
            list: 新闻来源列表
        """
        sql = '''
            SELECT DISTINCT source
            FROM news
            WHERE source IS NOT NULL AND source != ''
            ORDER BY source
        '''

        try:
            results = self.db.query(sql)
            sources = [row['source'] for row in results]
            logger.debug(f"获取新闻来源: {len(sources)} 个")
            return sources
        except Exception as e:
            logger.error(f"获取新闻来源失败: {e}")
            return []

    def get_sentiment_statistics(
        self,
        symbol: str = None,
        start_time: str = None,
        end_time: str = None
    ) -> dict:
        """
        获取情感统计

        Args:
            symbol: 股票代码
            start_time: 开始时间
            end_time: 结束时间

        Returns:
            dict: 情感统计数据
        """
        sql = '''
            SELECT sentiment, COUNT(*) as count
            FROM news
            WHERE sentiment IS NOT NULL
        '''
        params = []

        if symbol:
            sql += " AND related_symbols LIKE ?"
            params.append(f'%{symbol}%')

        if start_time:
            sql += ' AND publish_time >= ?'
            params.append(start_time)

        if end_time:
            sql += ' AND publish_time <= ?'
            params.append(end_time)

        sql += ' GROUP BY sentiment'

        try:
            results = self.db.query(sql, tuple(params))
            stats = {row['sentiment']: row['count'] for row in results}
            logger.debug(f"获取情感统计: {stats}")
            return stats
        except Exception as e:
            logger.error(f"获取情感统计失败: {e}")
            return {}

    def delete_old_news(self, days: int = 90) -> int:
        """
        删除旧新闻

        Args:
            days: 保留最近多少天的新闻

        Returns:
            int: 删除的行数
        """
        sql = '''
            DELETE FROM news
            WHERE publish_time < date('now', ?)
        '''

        try:
            rowcount = self.db.execute(sql, (f'-{days} days',))
            logger.info(f"删除旧新闻: 删除 {rowcount} 条")
            return rowcount
        except Exception as e:
            logger.error(f"删除旧新闻失败: {e}")
            raise

    def delete_news_by_id(self, news_id: int) -> int:
        """
        根据ID删除新闻

        Args:
            news_id: 新闻ID

        Returns:
            int: 删除的行数
        """
        sql = 'DELETE FROM news WHERE id = ?'

        try:
            rowcount = self.db.execute(sql, (news_id,))
            logger.info(f"删除新闻: ID={news_id}")
            return rowcount
        except Exception as e:
            logger.error(f"删除新闻失败: {news_id}, 错误: {e}")
            raise
