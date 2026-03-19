"""
技术指标分析模块 - 计算各类技术指标
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Tuple
from loguru import logger


class TechnicalAnalyzer:
    """技术指标分析器"""
    
    @staticmethod
    def calculate_ma(df: pd.DataFrame, periods: List[int] = [5, 10, 20, 60]) -> pd.DataFrame:
        """计算移动平均线"""
        for period in periods:
            df[f'MA{period}'] = df['close'].rolling(window=period).mean()
        return df
    
    @staticmethod
    def calculate_ema(df: pd.DataFrame, periods: List[int] = [12, 26]) -> pd.DataFrame:
        """计算指数移动平均线"""
        for period in periods:
            df[f'EMA{period}'] = df['close'].ewm(span=period, adjust=False).mean()
        return df
    
    @staticmethod
    def calculate_macd(df: pd.DataFrame, fast: int = 12, slow: int = 26, 
                       signal: int = 9) -> pd.DataFrame:
        """计算MACD指标"""
        ema_fast = df['close'].ewm(span=fast, adjust=False).mean()
        ema_slow = df['close'].ewm(span=slow, adjust=False).mean()
        
        df['MACD_DIF'] = ema_fast - ema_slow
        df['MACD_DEA'] = df['MACD_DIF'].ewm(span=signal, adjust=False).mean()
        df['MACD_HIST'] = (df['MACD_DIF'] - df['MACD_DEA']) * 2
        
        return df
    
    @staticmethod
    def calculate_kdj(df: pd.DataFrame, n: int = 9, m1: int = 3, m2: int = 3) -> pd.DataFrame:
        """计算KDJ指标"""
        low_n = df['low'].rolling(window=n).min()
        high_n = df['high'].rolling(window=n).max()
        
        rsv = (df['close'] - low_n) / (high_n - low_n) * 100
        rsv = rsv.fillna(50)
        
        df['KDJ_K'] = rsv.ewm(alpha=1/m1, adjust=False).mean()
        df['KDJ_D'] = df['KDJ_K'].ewm(alpha=1/m2, adjust=False).mean()
        df['KDJ_J'] = 3 * df['KDJ_K'] - 2 * df['KDJ_D']
        
        return df
    
    @staticmethod
    def calculate_rsi(df: pd.DataFrame, periods: List[int] = [6, 12, 24]) -> pd.DataFrame:
        """计算RSI指标"""
        for period in periods:
            delta = df['close'].diff()
            gain = delta.where(delta > 0, 0)
            loss = (-delta).where(delta < 0, 0)
            
            avg_gain = gain.rolling(window=period).mean()
            avg_loss = loss.rolling(window=period).mean()
            
            rs = avg_gain / avg_loss
            df[f'RSI{period}'] = 100 - (100 / (1 + rs))
        
        return df
    
    @staticmethod
    def calculate_boll(df: pd.DataFrame, period: int = 20, std_dev: int = 2) -> pd.DataFrame:
        """计算布林带"""
        df['BOLL_MID'] = df['close'].rolling(window=period).mean()
        std = df['close'].rolling(window=period).std()
        
        df['BOLL_UPPER'] = df['BOLL_MID'] + std_dev * std
        df['BOLL_LOWER'] = df['BOLL_MID'] - std_dev * std
        
        return df
    
    @staticmethod
    def calculate_volume_ma(df: pd.DataFrame, periods: List[int] = [5, 10, 20]) -> pd.DataFrame:
        """计算成交量均线"""
        for period in periods:
            df[f'VOL_MA{period}'] = df['volume'].rolling(window=period).mean()
        return df
    
    def analyze_all(self, df: pd.DataFrame) -> pd.DataFrame:
        """计算所有技术指标"""
        df = df.copy()
        
        df = self.calculate_ma(df)
        df = self.calculate_ema(df)
        df = self.calculate_macd(df)
        df = self.calculate_kdj(df)
        df = self.calculate_rsi(df)
        df = self.calculate_boll(df)
        df = self.calculate_volume_ma(df)
        
        logger.info(f"技术指标计算完成, 共 {len(df.columns)} 个指标")
        return df
    
    def get_signals(self, df: pd.DataFrame) -> Dict:
        """
        获取交易信号
        
        Returns:
            dict: 包含各种交易信号
        """
        signals = {}
        latest = df.iloc[-1]
        prev = df.iloc[-2]
        
        # MACD金叉/死叉
        signals['macd_golden_cross'] = (
            prev['MACD_DIF'] <= prev['MACD_DEA'] and 
            latest['MACD_DIF'] > latest['MACD_DEA']
        )
        signals['macd_death_cross'] = (
            prev['MACD_DIF'] >= prev['MACD_DEA'] and 
            latest['MACD_DIF'] < latest['MACD_DEA']
        )
        
        # KDJ超买超卖
        signals['kdj_oversold'] = latest['KDJ_J'] < 20
        signals['kdj_overbought'] = latest['KDJ_J'] > 80
        
        # RSI超买超卖
        signals['rsi_oversold'] = latest['RSI6'] < 30
        signals['rsi_overbought'] = latest['RSI6'] > 70
        
        # 均线多头排列
        if all(f'MA{p}' in df.columns for p in [5, 10, 20, 60]):
            signals['ma_bullish'] = (
                latest['MA5'] > latest['MA10'] > latest['MA20'] > latest['MA60']
            )
        else:
            signals['ma_bullish'] = False
        
        # 价格突破布林带
        signals['boll_breakout_up'] = latest['close'] > latest['BOLL_UPPER']
        signals['boll_breakout_down'] = latest['close'] < latest['BOLL_LOWER']
        
        return signals


if __name__ == "__main__":
    import sys
    sys.path.append('..')
    from fetcher.data_fetcher import StockDataFetcher
    
    # 测试
    fetcher = StockDataFetcher()
    df = fetcher.get_history_data("600519", start_date="20240101")
    
    if not df.empty:
        analyzer = TechnicalAnalyzer()
        df = analyzer.analyze_all(df)
        signals = analyzer.get_signals(df)
        
        print(df[['close', 'MA5', 'MA20', 'MACD_DIF', 'MACD_DEA', 'KDJ_K', 'RSI6']].tail())
        print("\n交易信号:")
        for k, v in signals.items():
            print(f"  {k}: {v}")
