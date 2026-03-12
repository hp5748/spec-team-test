"""
财经新闻采集器
使用 AkShare 实现财经新闻采集功能
"""

import logging
import time
from typing import Optional
from functools import wraps
from datetime import datetime

import pandas as pd
import akshare as ak

# 配置日志
logger = logging.getLogger(__name__)


def retry(max_retries: int = 3, delay: float = 1.0, exceptions: tuple = (Exception,)):
    """
    重试装饰器

    Args:
        max_retries: 最大重试次数
        delay: 重试间隔(秒)
        exceptions: 需要捕获的异常类型
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            last_exception = None
            for attempt in range(max_retries):
                try:
                    return func(*args, **kwargs)
                except exceptions as e:
                    last_exception = e
                    logger.warning(
                        f"{func.__name__} 第{attempt + 1}次尝试失败: {str(e)}"
                    )
                    if attempt < max_retries - 1:
                        time.sleep(delay)
            logger.error(
                f"{func.__name__} 重试{max_retries}次后仍然失败"
            )
            raise last_exception
        return wrapper
    return decorator


class NewsCollector:
    """财经新闻采集器"""

    def __init__(self):
        """初始化新闻采集器"""
        self._news_cache = None
        self._cache_time = None
        self._cache_ttl = 1800  # 缓存有效期30分钟
        logger.info("NewsCollector 初始化完成")

    @retry(max_retries=3, delay=2.0)
    def get_stock_news(self, symbol: Optional[str] = None, limit: int = 50) -> pd.DataFrame:
        """
        获取股票相关新闻

        Args:
            symbol: 股票代码（如 '000001'），如果为 None 则获取所有股票新闻
            limit: 返回新闻数量限制

        Returns:
            pd.DataFrame: 新闻列表，包含以下列：
                - title: 新闻标题
                - content: 新闻内容
                - source: 新闻来源
                - publish_time: 发布时间
                - url: 新闻链接
                - related_stocks: 相关股票
        """
        logger.info(f"开始获取股票相关新闻, symbol={symbol}")

        try:
            # 获取财经新闻
            news_df = ak.stock_news_em(symbol=symbol if symbol else "")

            if news_df.empty:
                logger.warning("未获取到新闻数据")
                return pd.DataFrame()

            # 标准化列名
            result = pd.DataFrame({
                'title': news_df['新闻标题'] if '新闻标题' in news_df.columns else news_df.iloc[:, 0],
                'content': news_df['新闻内容'] if '新闻内容' in news_df.columns else '',
                'source': news_df['新闻来源'] if '新闻来源' in news_df.columns else '',
                'publish_time': news_df['发布时间'] if '发布时间' in news_df.columns else '',
                'url': news_df['新闻链接'] if '新闻链接' in news_df.columns else '',
                'related_stocks': symbol if symbol else ''
            })

            # 限制返回数量
            if limit > 0:
                result = result.head(limit)

            logger.info(f"成功获取{len(result)}条股票新闻")
            return result

        except Exception as e:
            logger.error(f"获取股票新闻失败: {str(e)}")
            raise

    @retry(max_retries=3, delay=2.0)
    def get_market_news(self, limit: int = 50) -> pd.DataFrame:
        """
        获取市场热点新闻

        Args:
            limit: 返回新闻数量限制

        Returns:
            pd.DataFrame: 新闻列表，包含以下列：
                - title: 新闻标题
                - content: 新闻内容
                - source: 新闻来源
                - publish_time: 发布时间
                - url: 新闻链接
                - category: 新闻分类
        """
        logger.info("开始获取市场热点新闻")

        # 检查缓存
        if self._news_cache is not None and self._cache_time is not None:
            if time.time() - self._cache_time < self._cache_ttl:
                logger.info("使用缓存的市场新闻")
                cached = self._news_cache
                if limit > 0:
                    cached = cached.head(limit)
                return cached

        try:
            all_news = []

            # 获取多个来源的新闻
            news_sources = [
                ('财经新闻', self._fetch_financial_news),
                ('市场动态', self._fetch_market_dynamic),
                ('公告速递', self._fetch_notices)
            ]

            for category, fetch_func in news_sources:
                try:
                    news = fetch_func()
                    if not news.empty:
                        news['category'] = category
                        all_news.append(news)
                except Exception as e:
                    logger.warning(f"获取{category}失败: {str(e)}")
                    continue

            if not all_news:
                logger.warning("未能获取任何市场新闻")
                return pd.DataFrame()

            # 合并所有新闻
            result = pd.concat(all_news, ignore_index=True)

            # 按时间排序（如果有时间字段）
            if 'publish_time' in result.columns:
                result = result.sort_values('publish_time', ascending=False)

            # 限制返回数量
            if limit > 0:
                result = result.head(limit)

            # 更新缓存
            self._news_cache = result
            self._cache_time = time.time()

            logger.info(f"成功获取{len(result)}条市场新闻")
            return result

        except Exception as e:
            logger.error(f"获取市场新闻失败: {str(e)}")
            raise

    def _fetch_financial_news(self) -> pd.DataFrame:
        """
        获取财经新闻

        Returns:
            pd.DataFrame: 财经新闻
        """
        try:
            # 尝试获取财经资讯
            news_df = ak.stock_news_em(symbol="")

            if news_df.empty:
                return pd.DataFrame()

            result = pd.DataFrame({
                'title': news_df['新闻标题'] if '新闻标题' in news_df.columns else news_df.iloc[:, 0],
                'content': news_df['新闻内容'] if '新闻内容' in news_df.columns else '',
                'source': news_df['新闻来源'] if '新闻来源' in news_df.columns else '',
                'publish_time': news_df['发布时间'] if '发布时间' in news_df.columns else '',
                'url': news_df['新闻链接'] if '新闻链接' in news_df.columns else ''
            })

            return result

        except Exception as e:
            logger.warning(f"获取财经新闻失败: {str(e)}")
            return pd.DataFrame()

    def _fetch_market_dynamic(self) -> pd.DataFrame:
        """
        获取市场动态

        Returns:
            pd.DataFrame: 市场动态
        """
        try:
            # 尝试获取市场动态
            # 注意：这里使用股票新闻作为替代，因为 akshare 的新闻接口可能有变化
            news_df = ak.stock_news_em(symbol="财经")

            if news_df.empty:
                return pd.DataFrame()

            result = pd.DataFrame({
                'title': news_df['新闻标题'] if '新闻标题' in news_df.columns else news_df.iloc[:, 0],
                'content': news_df['新闻内容'] if '新闻内容' in news_df.columns else '',
                'source': news_df['新闻来源'] if '新闻来源' in news_df.columns else '',
                'publish_time': news_df['发布时间'] if '发布时间' in news_df.columns else '',
                'url': news_df['新闻链接'] if '新闻链接' in news_df.columns else ''
            })

            return result

        except Exception as e:
            logger.warning(f"获取市场动态失败: {str(e)}")
            return pd.DataFrame()

    def _fetch_notices(self) -> pd.DataFrame:
        """
        获取公告信息

        Returns:
            pd.DataFrame: 公告信息
        """
        try:
            # 尝试获取公告数据
            notice_df = ak.stock_notice_report()

            if notice_df.empty:
                return pd.DataFrame()

            result = pd.DataFrame({
                'title': notice_df['标题'] if '标题' in notice_df.columns else notice_df.iloc[:, 0],
                'content': '',
                'source': '公告',
                'publish_time': notice_df['公告日期'] if '公告日期' in notice_df.columns else '',
                'url': ''
            })

            return result.head(20)  # 只取最近20条公告

        except Exception as e:
            logger.warning(f"获取公告失败: {str(e)}")
            return pd.DataFrame()

    @retry(max_retries=2, delay=1.0)
    def get_industry_news(self, industry: str, limit: int = 30) -> pd.DataFrame:
        """
        获取行业新闻

        Args:
            industry: 行业名称（如 '房地产', '医药'）
            limit: 返回新闻数量限制

        Returns:
            pd.DataFrame: 行业相关新闻
        """
        logger.info(f"开始获取行业 {industry} 的新闻")

        try:
            # 获取所有新闻
            all_news = self.get_market_news(limit=200)

            if all_news.empty:
                return pd.DataFrame()

            # 过滤包含行业关键词的新闻
            mask = (
                all_news['title'].str.contains(industry, case=False, na=False) |
                all_news['content'].str.contains(industry, case=False, na=False)
            )

            result = all_news[mask]

            if limit > 0:
                result = result.head(limit)

            logger.info(f"成功获取{len(result)}条{industry}行业新闻")
            return result

        except Exception as e:
            logger.error(f"获取行业新闻失败: {str(e)}")
            raise

    def get_hot_topics(self, limit: int = 20) -> pd.DataFrame:
        """
        获取市场热点话题

        Args:
            limit: 返回热点数量限制

        Returns:
            pd.DataFrame: 热点话题列表
        """
        logger.info("开始获取市场热点话题")

        try:
            # 获取市场新闻
            news_df = self.get_market_news(limit=100)

            if news_df.empty:
                return pd.DataFrame()

            # 从新闻标题中提取关键词作为热点
            # 这里简单实现，实际可以使用 NLP 技术
            topics = []

            for _, row in news_df.iterrows():
                title = row.get('title', '')
                if title:
                    topics.append({
                        'topic': title[:50] + '...' if len(title) > 50 else title,
                        'source': row.get('source', ''),
                        'publish_time': row.get('publish_time', ''),
                        'url': row.get('url', '')
                    })

            result = pd.DataFrame(topics)

            if limit > 0:
                result = result.head(limit)

            logger.info(f"成功获取{len(result)}个热点话题")
            return result

        except Exception as e:
            logger.error(f"获取热点话题失败: {str(e)}")
            raise

    def search_news(
        self,
        keyword: str,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        limit: int = 50
    ) -> pd.DataFrame:
        """
        搜索新闻

        Args:
            keyword: 搜索关键词
            start_date: 开始日期（格式：'YYYY-MM-DD'）
            end_date: 结束日期（格式：'YYYY-MM-DD'）
            limit: 返回数量限制

        Returns:
            pd.DataFrame: 匹配的新闻列表
        """
        logger.info(f"搜索新闻: keyword={keyword}")

        try:
            # 获取市场新闻
            all_news = self.get_market_news(limit=500)

            if all_news.empty:
                return pd.DataFrame()

            # 过滤关键词
            mask = (
                all_news['title'].str.contains(keyword, case=False, na=False) |
                all_news['content'].str.contains(keyword, case=False, na=False)
            )

            result = all_news[mask]

            # 过滤日期范围
            if 'publish_time' in result.columns and (start_date or end_date):
                # 尝试解析日期
                try:
                    result['publish_date'] = pd.to_datetime(
                        result['publish_time'],
                        errors='coerce'
                    )

                    if start_date:
                        start_dt = pd.to_datetime(start_date)
                        result = result[result['publish_date'] >= start_dt]

                    if end_date:
                        end_dt = pd.to_datetime(end_date)
                        result = result[result['publish_date'] <= end_dt]

                    result = result.drop(columns=['publish_date'])
                except Exception as e:
                    logger.warning(f"日期过滤失败: {str(e)}")

            if limit > 0:
                result = result.head(limit)

            logger.info(f"搜索到{len(result)}条相关新闻")
            return result

        except Exception as e:
            logger.error(f"搜索新闻失败: {str(e)}")
            raise

    def clear_cache(self):
        """清除缓存"""
        self._news_cache = None
        self._cache_time = None
        logger.info("新闻缓存已清除")
