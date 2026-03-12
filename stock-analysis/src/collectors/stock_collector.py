"""
股票数据采集器
使用 AkShare 实现股票数据采集功能
"""

import logging
import time
from typing import Optional
from functools import wraps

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


class StockCollector:
    """股票数据采集器"""

    def __init__(self):
        """初始化股票数据采集器"""
        self._stock_list_cache = None
        self._cache_time = None
        self._cache_ttl = 3600  # 缓存有效期1小时
        logger.info("StockCollector 初始化完成")

    @retry(max_retries=3, delay=2.0)
    def get_stock_list(self) -> pd.DataFrame:
        """
        获取A股股票列表（代码、名称、行业等）

        Returns:
            pd.DataFrame: 股票列表，包含以下列：
                - code: 股票代码
                - name: 股票名称
                - industry: 所属行业
                - market: 所属市场（沪市/深市）
        """
        logger.info("开始获取A股股票列表")

        # 检查缓存
        if self._stock_list_cache is not None and self._cache_time is not None:
            if time.time() - self._cache_time < self._cache_ttl:
                logger.info(f"使用缓存的股票列表，共{len(self._stock_list_cache)}只股票")
                return self._stock_list_cache

        try:
            # 获取A股股票列表
            stock_info = ak.stock_zh_a_spot_em()

            # 标准化列名
            result = pd.DataFrame({
                'code': stock_info['代码'],
                'name': stock_info['名称'],
                'price': stock_info['最新价'],
                'change_percent': stock_info['涨跌幅'],
                'change_amount': stock_info['涨跌额'],
                'volume': stock_info['成交量'],
                'amount': stock_info['成交额'],
                'amplitude': stock_info['振幅'],
                'high': stock_info['最高'],
                'low': stock_info['最低'],
                'open': stock_info['今开'],
                'prev_close': stock_info['昨收'],
            })

            # 添加市场标识
            result['market'] = result['code'].apply(
                lambda x: '沪市' if x.startswith(('6', '9')) else '深市'
            )

            # 更新缓存
            self._stock_list_cache = result
            self._cache_time = time.time()

            logger.info(f"成功获取{len(result)}只A股股票")
            return result

        except Exception as e:
            logger.error(f"获取股票列表失败: {str(e)}")
            raise

    @retry(max_retries=3, delay=1.0)
    def get_realtime_quote(self, symbol: str) -> dict:
        """
        获取单只股票实时行情

        Args:
            symbol: 股票代码（如 '000001'）

        Returns:
            dict: 实时行情数据，包含：
                - code: 股票代码
                - name: 股票名称
                - price: 最新价
                - open: 开盘价
                - high: 最高价
                - low: 最低价
                - prev_close: 昨收价
                - volume: 成交量
                - amount: 成交额
                - change_percent: 涨跌幅
                - change_amount: 涨跌额
                - bid_price: 买一价
                - ask_price: 卖一价
                - timestamp: 时间戳
        """
        logger.info(f"开始获取股票 {symbol} 的实时行情")

        try:
            # 获取实时行情
            df = ak.stock_zh_a_spot_em()
            stock_data = df[df['代码'] == symbol]

            if stock_data.empty:
                logger.warning(f"未找到股票 {symbol} 的数据")
                return {}

            row = stock_data.iloc[0]

            result = {
                'code': symbol,
                'name': row['名称'],
                'price': float(row['最新价']) if pd.notna(row['最新价']) else 0.0,
                'open': float(row['今开']) if pd.notna(row['今开']) else 0.0,
                'high': float(row['最高']) if pd.notna(row['最高']) else 0.0,
                'low': float(row['最低']) if pd.notna(row['最低']) else 0.0,
                'prev_close': float(row['昨收']) if pd.notna(row['昨收']) else 0.0,
                'volume': int(row['成交量']) if pd.notna(row['成交量']) else 0,
                'amount': float(row['成交额']) if pd.notna(row['成交额']) else 0.0,
                'change_percent': float(row['涨跌幅']) if pd.notna(row['涨跌幅']) else 0.0,
                'change_amount': float(row['涨跌额']) if pd.notna(row['涨跌额']) else 0.0,
                'amplitude': float(row['振幅']) if pd.notna(row['振幅']) else 0.0,
                'turnover_rate': float(row['换手率']) if pd.notna(row['换手率']) else 0.0,
                'pe_ratio': float(row['市盈率-动态']) if pd.notna(row['市盈率-动态']) else 0.0,
                'pb_ratio': float(row['市净率']) if pd.notna(row['市净率']) else 0.0,
                'total_market_value': float(row['总市值']) if pd.notna(row['总市值']) else 0.0,
                'circulating_market_value': float(row['流通市值']) if pd.notna(row['流通市值']) else 0.0,
                'timestamp': pd.Timestamp.now().isoformat()
            }

            logger.info(f"成功获取股票 {symbol} 的实时行情: 价格={result['price']}")
            return result

        except Exception as e:
            logger.error(f"获取股票 {symbol} 实时行情失败: {str(e)}")
            raise

    @retry(max_retries=3, delay=1.5)
    def get_history_kline(
        self,
        symbol: str,
        period: str = 'daily',
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        adjust: str = 'qfq'
    ) -> pd.DataFrame:
        """
        获取历史K线数据

        Args:
            symbol: 股票代码（如 '000001'）
            period: 周期类型，支持：
                - 'daily': 日K线
                - 'weekly': 周K线
                - 'monthly': 月K线
            start_date: 开始日期（格式：'YYYYMMDD'，如 '20230101'）
            end_date: 结束日期（格式：'YYYYMMDD'，如 '20231231'）
            adjust: 复权类型，支持：
                - 'qfq': 前复权
                - 'hfq': 后复权
                - '': 不复权

        Returns:
            pd.DataFrame: K线数据，包含以下列：
                - date: 日期
                - open: 开盘价
                - high: 最高价
                - low: 最低价
                - close: 收盘价
                - volume: 成交量
                - amount: 成交额
                - change_percent: 涨跌幅
                - change_amount: 涨跌额
                - turnover_rate: 换手率
        """
        logger.info(
            f"开始获取股票 {symbol} 的历史K线数据, "
            f"周期={period}, 开始={start_date}, 结束={end_date}"
        )

        try:
            # 映射周期参数
            period_map = {
                'daily': '101',      # 日K线
                'weekly': '102',     # 周K线
                'monthly': '103'     # 月K线
            }

            # 映射复权参数
            adjust_map = {
                'qfq': '',           # 前复权
                'hfq': 'hfq',        # 后复权
                '': ''               # 不复权
            }

            ak_period = period_map.get(period, '101')

            # 获取K线数据
            df = ak.stock_zh_a_hist(
                symbol=symbol,
                period=ak_period,
                start_date=start_date if start_date else '19900101',
                end_date=end_date if end_date else pd.Timestamp.now().strftime('%Y%m%d'),
                adjust=adjust_map.get(adjust, '')
            )

            if df.empty:
                logger.warning(f"未获取到股票 {symbol} 的K线数据")
                return pd.DataFrame()

            # 标准化列名
            result = pd.DataFrame({
                'date': df['日期'],
                'open': df['开盘'],
                'high': df['最高'],
                'low': df['最低'],
                'close': df['收盘'],
                'volume': df['成交量'],
                'amount': df['成交额'],
                'amplitude': df['振幅'],
                'change_percent': df['涨跌幅'],
                'change_amount': df['涨跌额'],
                'turnover_rate': df['换手率']
            })

            # 确保日期格式正确
            result['date'] = pd.to_datetime(result['date'])

            logger.info(f"成功获取股票 {symbol} 的历史K线数据，共{len(result)}条记录")
            return result

        except Exception as e:
            logger.error(f"获取股票 {symbol} 历史K线失败: {str(e)}")
            raise

    @retry(max_retries=3, delay=1.0)
    def get_stock_info(self, symbol: str) -> dict:
        """
        获取股票基本信息（行业、市值、PE等）

        Args:
            symbol: 股票代码（如 '000001'）

        Returns:
            dict: 股票基本信息，包含：
                - code: 股票代码
                - name: 股票名称
                - industry: 所属行业
                - sector: 所属板块
                - list_date: 上市日期
                - total_shares: 总股本
                - circulating_shares: 流通股本
                - total_market_value: 总市值
                - circulating_market_value: 流通市值
                - pe_ratio: 市盈率
                - pb_ratio: 市净率
                - roe: 净资产收益率
        """
        logger.info(f"开始获取股票 {symbol} 的基本信息")

        try:
            result = {
                'code': symbol,
                'name': '',
                'industry': '',
                'sector': '',
                'list_date': '',
                'total_shares': 0,
                'circulating_shares': 0,
                'total_market_value': 0,
                'circulating_market_value': 0,
                'pe_ratio': 0.0,
                'pb_ratio': 0.0,
                'roe': 0.0
            }

            # 获取实时行情中的基本信息
            try:
                df = ak.stock_zh_a_spot_em()
                stock_data = df[df['代码'] == symbol]

                if not stock_data.empty:
                    row = stock_data.iloc[0]
                    result['name'] = row['名称']
                    result['pe_ratio'] = float(row['市盈率-动态']) if pd.notna(row['市盈率-动态']) else 0.0
                    result['pb_ratio'] = float(row['市净率']) if pd.notna(row['市净率']) else 0.0
                    result['total_market_value'] = float(row['总市值']) if pd.notna(row['总市值']) else 0.0
                    result['circulating_market_value'] = float(row['流通市值']) if pd.notna(row['流通市值']) else 0.0
            except Exception as e:
                logger.warning(f"获取实时行情数据时出错: {str(e)}")

            # 获取个股信息
            try:
                stock_info_df = ak.stock_individual_info_em(symbol=symbol)

                if not stock_info_df.empty:
                    info_dict = dict(zip(stock_info_df['item'], stock_info_df['value']))

                    # 映射字段
                    result['industry'] = info_dict.get('行业', '')
                    result['list_date'] = info_dict.get('上市时间', '')
                    result['total_shares'] = self._parse_share_value(info_dict.get('总市值', '0'))
                    result['circulating_shares'] = self._parse_share_value(info_dict.get('流通市值', '0'))

                    # 如果名称为空，从个股信息中获取
                    if not result['name']:
                        result['name'] = info_dict.get('股票简称', '')
            except Exception as e:
                logger.warning(f"获取个股详细信息时出错: {str(e)}")

            # 获取财务指标
            try:
                financial_df = ak.stock_financial_analysis_indicator(symbol=symbol)

                if not financial_df.empty:
                    latest = financial_df.iloc[0]
                    result['roe'] = float(latest.get('净资产收益率', 0)) if pd.notna(latest.get('净资产收益率')) else 0.0
            except Exception as e:
                logger.warning(f"获取财务指标时出错: {str(e)}")

            logger.info(f"成功获取股票 {symbol} 的基本信息: {result['name']}")
            return result

        except Exception as e:
            logger.error(f"获取股票 {symbol} 基本信息失败: {str(e)}")
            raise

    def _parse_share_value(self, value_str: str) -> float:
        """
        解析股本/市值字符串

        Args:
            value_str: 数值字符串（如 '1.23万亿'）

        Returns:
            float: 数值（单位：股或元）
        """
        try:
            if not value_str or value_str == '0':
                return 0.0

            value_str = str(value_str).strip()

            # 处理中文单位
            if '万亿' in value_str:
                return float(value_str.replace('万亿', '')) * 1e12
            elif '亿' in value_str:
                return float(value_str.replace('亿', '')) * 1e8
            elif '万' in value_str:
                return float(value_str.replace('万', '')) * 1e4
            else:
                return float(value_str)
        except Exception:
            return 0.0

    def search_stock(self, keyword: str) -> pd.DataFrame:
        """
        搜索股票

        Args:
            keyword: 搜索关键词（股票代码或名称）

        Returns:
            pd.DataFrame: 匹配的股票列表
        """
        logger.info(f"搜索股票: {keyword}")

        try:
            stock_list = self.get_stock_list()

            # 在代码或名称中搜索
            mask = (
                stock_list['code'].str.contains(keyword, case=False, na=False) |
                stock_list['name'].str.contains(keyword, case=False, na=False)
            )

            result = stock_list[mask]
            logger.info(f"搜索到{len(result)}只匹配的股票")
            return result

        except Exception as e:
            logger.error(f"搜索股票失败: {str(e)}")
            raise

    def get_market_overview(self) -> dict:
        """
        获取市场概况

        Returns:
            dict: 市场概况数据
        """
        logger.info("开始获取市场概况")

        try:
            # 获取大盘指数
            sh_index = ak.stock_zh_index_daily(symbol="sh000001")
            sz_index = ak.stock_zh_index_daily(symbol="sz399001")

            # 获取所有股票
            all_stocks = self.get_stock_list()

            # 统计涨跌情况
            up_count = len(all_stocks[all_stocks['change_percent'] > 0])
            down_count = len(all_stocks[all_stocks['change_percent'] < 0])
            flat_count = len(all_stocks[all_stocks['change_percent'] == 0])

            result = {
                'sh_index': {
                    'code': '000001',
                    'name': '上证指数',
                    'price': float(sh_index.iloc[-1]['close']) if not sh_index.empty else 0.0,
                    'change_percent': 0.0  # 需要计算
                },
                'sz_index': {
                    'code': '399001',
                    'name': '深证成指',
                    'price': float(sz_index.iloc[-1]['close']) if not sz_index.empty else 0.0,
                    'change_percent': 0.0  # 需要计算
                },
                'up_count': up_count,
                'down_count': down_count,
                'flat_count': flat_count,
                'total_count': len(all_stocks),
                'timestamp': pd.Timestamp.now().isoformat()
            }

            # 计算指数涨跌幅
            if len(sh_index) >= 2:
                prev_close = float(sh_index.iloc[-2]['close'])
                curr_close = float(sh_index.iloc[-1]['close'])
                result['sh_index']['change_percent'] = round(
                    (curr_close - prev_close) / prev_close * 100, 2
                )

            if len(sz_index) >= 2:
                prev_close = float(sz_index.iloc[-2]['close'])
                curr_close = float(sz_index.iloc[-1]['close'])
                result['sz_index']['change_percent'] = round(
                    (curr_close - prev_close) / prev_close * 100, 2
                )

            logger.info(
                f"市场概况: 上涨{up_count}只, 下跌{down_count}只, 平盘{flat_count}只"
            )
            return result

        except Exception as e:
            logger.error(f"获取市场概况失败: {str(e)}")
            raise
