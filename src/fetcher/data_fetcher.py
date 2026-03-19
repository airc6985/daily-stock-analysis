"""
数据抓取模块 - 从多个数据源获取A股行情数据
"""
import akshare as ak
import pandas as pd
from typing import List, Optional
from datetime import datetime, timedelta
from loguru import logger


class StockDataFetcher:
    """A股数据抓取器"""
    
    def __init__(self):
        self.source = "akshare"
    
    def get_realtime_quote(self, symbol: str) -> dict:
        """获取实时行情"""
        try:
            df = ak.stock_zh_a_spot_em()
            stock = df[df['代码'] == symbol]
            if not stock.empty:
                return {
                    'symbol': symbol,
                    'name': stock['名称'].values[0],
                    'price': float(stock['最新价'].values[0]),
                    'change': float(stock['涨跌幅'].values[0]),
                    'volume': int(stock['成交量'].values[0]),
                    'amount': float(stock['成交额'].values[0]),
                    'high': float(stock['最高'].values[0]),
                    'low': float(stock['最低'].values[0]),
                    'open': float(stock['今开'].values[0]),
                    'prev_close': float(stock['昨收'].values[0]),
                }
        except Exception as e:
            logger.error(f"获取实时行情失败 {symbol}: {e}")
        return None
    
    def get_history_data(self, symbol: str, period: str = "daily", 
                         start_date: str = None, end_date: str = None,
                         adjust: str = "qfq") -> pd.DataFrame:
        """
        获取历史K线数据
        
        Args:
            symbol: 股票代码
            period: 周期 (daily, weekly, monthly)
            start_date: 开始日期 (YYYYMMDD)
            end_date: 结束日期 (YYYYMMDD)
            adjust: 复权类型 (qfq-前复权, hfq-后复权, 空-不复权)
        """
        try:
            df = ak.stock_zh_a_hist(
                symbol=symbol,
                period=period,
                start_date=start_date or "20200101",
                end_date=end_date or datetime.now().strftime("%Y%m%d"),
                adjust=adjust
            )
            
            if df.empty:
                logger.warning(f"未获取到数据 {symbol}")
                return pd.DataFrame()
            
            # 标准化列名
            df.columns = ['date', 'open', 'close', 'high', 'low', 'volume', 'amount', 
                          'amplitude', 'change_pct', 'change_amt', 'turnover']
            df['symbol'] = symbol
            df['date'] = pd.to_datetime(df['date'])
            df.set_index('date', inplace=True)
            
            logger.info(f"获取 {symbol} 历史数据成功, 共 {len(df)} 条记录")
            return df
            
        except Exception as e:
            logger.error(f"获取历史数据失败 {symbol}: {e}")
            return pd.DataFrame()
    
    def get_stock_list(self) -> pd.DataFrame:
        """获取A股股票列表"""
        try:
            df = ak.stock_zh_a_spot_em()
            return df[['代码', '名称', '总市值', '流通市值', '行业']]
        except Exception as e:
            logger.error(f"获取股票列表失败: {e}")
            return pd.DataFrame()
    
    def get_index_constituents(self, index_code: str) -> List[str]:
        """获取指数成分股"""
        try:
            if index_code == "000300":
                df = ak.index_stock_cons_weight_csindex(symbol=index_code)
                return df['成分券代码'].tolist()
            else:
                df = ak.index_stock_cons(symbol=index_code)
                return df['品种代码'].tolist()
        except Exception as e:
            logger.error(f"获取指数成分股失败 {index_code}: {e}")
            return []
    
    def get_multiple_stocks(self, symbols: List[str], 
                           start_date: str = None,
                           end_date: str = None) -> dict:
        """批量获取多只股票数据"""
        result = {}
        for symbol in symbols:
            df = self.get_history_data(symbol, start_date=start_date, end_date=end_date)
            if not df.empty:
                result[symbol] = df
        return result


if __name__ == "__main__":
    # 测试
    fetcher = StockDataFetcher()
    
    # 测试获取历史数据
    df = fetcher.get_history_data("600519", start_date="20240101")
    print(df.tail())
    
    # 测试实时行情
    quote = fetcher.get_realtime_quote("600519")
    print(quote)
