"""
选股策略模块 - 基于技术指标的选股策略
"""
import pandas as pd
from typing import List, Dict, Tuple
from loguru import logger
import sys
sys.path.append('..')
from analyzer.technical_analyzer import TechnicalAnalyzer


class StockSelector:
    """股票筛选器"""
    
    def __init__(self):
        self.analyzer = TechnicalAnalyzer()
        self.strategies = {
            'ma_bullish': self._strategy_ma_bullish,
            'macd_golden_cross': self._strategy_macd_golden_cross,
            'kdj_oversold': self._strategy_kdj_oversold,
            'rsi_oversold': self._strategy_rsi_oversold,
            'volume_breakout': self._strategy_volume_breakout,
            'boll_squeeze': self._strategy_boll_squeeze,
        }
    
    def _strategy_ma_bullish(self, df: pd.DataFrame) -> Tuple[bool, float]:
        """均线多头排列策略"""
        latest = df.iloc[-1]
        score = 0
        
        # 多头排列
        if latest['MA5'] > latest['MA10'] > latest['MA20'] > latest['MA60']:
            score = 1.0
            # 加分：股价在各均线之上
            if latest['close'] > latest['MA5']:
                score += 0.5
        
        return score > 0, score
    
    def _strategy_macd_golden_cross(self, df: pd.DataFrame) -> Tuple[bool, float]:
        """MACD金叉策略"""
        if len(df) < 2:
            return False, 0
        
        latest = df.iloc[-1]
        prev = df.iloc[-2]
        score = 0
        
        # DIF上穿DEA
        if prev['MACD_DIF'] <= prev['MACD_DEA'] and latest['MACD_DIF'] > latest['MACD_DEA']:
            score = 1.0
            # 加分：零轴上方金叉更强
            if latest['MACD_DIF'] > 0:
                score += 0.5
            # 加分：MACD柱状图为正
            if latest['MACD_HIST'] > 0:
                score += 0.3
        
        return score > 0, score
    
    def _strategy_kdj_oversold(self, df: pd.DataFrame, oversold_level: float = 20) -> Tuple[bool, float]:
        """KDJ超卖反弹策略"""
        latest = df.iloc[-1]
        score = 0
        
        if latest['KDJ_J'] < oversold_level:
            score = 1.0
            # 加分：K值上穿D值
            if len(df) >= 2:
                prev = df.iloc[-2]
                if prev['KDJ_K'] <= prev['KDJ_D'] and latest['KDJ_K'] > latest['KDJ_D']:
                    score += 0.5
        
        return score > 0, score
    
    def _strategy_rsi_oversold(self, df: pd.DataFrame, period: int = 6, 
                               oversold_level: float = 30) -> Tuple[bool, float]:
        """RSI超卖策略"""
        latest = df.iloc[-1]
        score = 0
        
        rsi_col = f'RSI{period}'
        if rsi_col in df.columns:
            if latest[rsi_col] < oversold_level:
                score = 1.0
                # 加分：RSI开始回升
                if len(df) >= 2:
                    prev = df.iloc[-2]
                    if latest[rsi_col] > prev[rsi_col]:
                        score += 0.3
        
        return score > 0, score
    
    def _strategy_volume_breakout(self, df: pd.DataFrame, 
                                  volume_ratio: float = 2.0) -> Tuple[bool, float]:
        """放量突破策略"""
        latest = df.iloc[-1]
        score = 0
        
        # 今日成交量是5日均量的2倍以上
        if latest['volume'] > latest['VOL_MA5'] * volume_ratio:
            score = 1.0
            # 加分：股价上涨
            if len(df) >= 2:
                if latest['close'] > df.iloc[-2]['close']:
                    score += 0.5
            # 加分：突破前高
            if len(df) >= 20:
                high_20 = df['high'].iloc[-21:-1].max()
                if latest['close'] > high_20:
                    score += 0.5
        
        return score > 0, score
    
    def _strategy_boll_squeeze(self, df: pd.DataFrame) -> Tuple[bool, float]:
        """布林带收口突破策略"""
        if len(df) < 30:
            return False, 0
        
        latest = df.iloc[-1]
        boll_width = latest['BOLL_UPPER'] - latest['BOLL_LOWER']
        
        # 计算过去20天布林带平均宽度
        avg_width = (df['BOLL_UPPER'].iloc[-21:-1] - df['BOLL_LOWER'].iloc[-21:-1]).mean()
        
        score = 0
        # 布林带收口
        if boll_width < avg_width * 0.7:
            score = 0.5
            # 突破上轨
            if latest['close'] > latest['BOLL_UPPER']:
                score = 1.5
            # 接近下轨（可能反弹）
            elif latest['close'] < latest['BOLL_LOWER'] * 1.02:
                score = 1.0
        
        return score > 0, score
    
    def select(self, df: pd.DataFrame, strategies: List[str] = None) -> Dict:
        """
        执行选股策略
        
        Args:
            df: 包含技术指标的DataFrame
            strategies: 要使用的策略列表，None则使用全部
        
        Returns:
            dict: 包含信号和综合得分
        """
        if strategies is None:
            strategies = list(self.strategies.keys())
        
        results = {}
        total_score = 0
        matched_strategies = []
        
        for strategy_name in strategies:
            if strategy_name in self.strategies:
                matched, score = self.strategies[strategy_name](df)
                results[strategy_name] = {
                    'matched': matched,
                    'score': score
                }
                if matched:
                    matched_strategies.append(strategy_name)
                    total_score += score
        
        results['total_score'] = total_score
        results['matched_strategies'] = matched_strategies
        results['signal_count'] = len(matched_strategies)
        
        return results
    
    def batch_select(self, stock_data: Dict[str, pd.DataFrame], 
                     strategies: List[str] = None,
                     min_score: float = 1.0) -> List[Dict]:
        """
        批量选股
        
        Args:
            stock_data: {股票代码: DataFrame} 字典
            strategies: 策略列表
            min_score: 最低得分筛选
        
        Returns:
            list: 符合条件的股票列表
        """
        results = []
        
        for symbol, df in stock_data.items():
            if df.empty:
                continue
            
            try:
                # 计算技术指标
                df = self.analyzer.analyze_all(df)
                
                # 执行选股
                selection = self.select(df, strategies)
                
                if selection['total_score'] >= min_score:
                    results.append({
                        'symbol': symbol,
                        'close': df.iloc[-1]['close'],
                        'change_pct': df.iloc[-1]['change_pct'],
                        **selection
                    })
            except Exception as e:
                logger.warning(f"选股分析失败 {symbol}: {e}")
        
        # 按得分排序
        results.sort(key=lambda x: x['total_score'], reverse=True)
        
        return results


if __name__ == "__main__":
    from fetcher.data_fetcher import StockDataFetcher
    
    # 测试
    fetcher = StockDataFetcher()
    selector = StockSelector()
    
    # 获取几只股票数据测试
    symbols = ["600519", "000858", "000333"]
    stock_data = {}
    
    for symbol in symbols:
        df = fetcher.get_history_data(symbol, start_date="20240101")
        if not df.empty:
            stock_data[symbol] = df
    
    # 批量选股
    results = selector.batch_select(stock_data, min_score=1.0)
    
    print("选股结果:")
    for r in results:
        print(f"  {r['symbol']}: 得分={r['total_score']:.1f}, 策略={r['matched_strategies']}")
