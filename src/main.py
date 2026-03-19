"""
大A股票分析系统 - 主程序入口
"""
import os
import sys
from datetime import datetime
from pathlib import Path
import yaml
from loguru import logger

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from fetcher.data_fetcher import StockDataFetcher
from analyzer.technical_analyzer import TechnicalAnalyzer
from strategies.stock_selector import StockSelector


class DailyStockAnalysis:
    """每日股票分析主类"""
    
    def __init__(self, config_path: str = None):
        self.config = self._load_config(config_path or "config/config.yaml")
        self.fetcher = StockDataFetcher()
        self.analyzer = TechnicalAnalyzer()
        self.selector = StockSelector()
        
        # 配置日志
        self._setup_logging()
    
    def _load_config(self, config_path: str) -> dict:
        """加载配置文件"""
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f)
        except FileNotFoundError:
            logger.warning(f"配置文件不存在: {config_path}, 使用默认配置")
            return {}
    
    def _setup_logging(self):
        """配置日志"""
        log_config = self.config.get('logging', {})
        log_file = log_config.get('file', './logs/analysis.log')
        log_level = log_config.get('level', 'INFO')
        
        # 确保日志目录存在
        os.makedirs(os.path.dirname(log_file), exist_ok=True)
        
        logger.add(
            log_file,
            rotation=log_config.get('rotation', '10 MB'),
            level=log_level,
            encoding='utf-8'
        )
    
    def get_stock_pool(self) -> list:
        """获取股票池"""
        symbols = []
        
        # 从关注列表获取
        watch_list = self.config.get('stock_pool', {}).get('watch_list', [])
        symbols.extend(watch_list)
        
        # 从指数成分股获取
        index_config = self.config.get('stock_pool', {}).get('index_constituents', {})
        if index_config.get('enabled'):
            for index_code in index_config.get('indices', []):
                constituents = self.fetcher.get_index_constituents(index_code)
                symbols.extend(constituents)
                logger.info(f"获取指数 {index_code} 成分股 {len(constituents)} 只")
        
        # 去重
        symbols = list(set(symbols))
        logger.info(f"股票池共 {len(symbols)} 只股票")
        
        return symbols
    
    def run_daily_analysis(self) -> dict:
        """
        执行每日分析
        
        Returns:
            dict: 分析结果
        """
        logger.info("=" * 50)
        logger.info(f"开始每日分析 - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        logger.info("=" * 50)
        
        # 获取股票池
        symbols = self.get_stock_pool()
        
        # 批量获取数据
        logger.info("正在获取股票数据...")
        stock_data = self.fetcher.get_multiple_stocks(symbols)
        logger.info(f"成功获取 {len(stock_data)} 只股票数据")
        
        # 批量选股
        logger.info("正在执行选股策略...")
        strategies = [k for k, v in self.config.get('strategies', {}).items() if v.get('enabled')]
        results = self.selector.batch_select(stock_data, strategies, min_score=1.0)
        logger.info(f"筛选出 {len(results)} 只符合条件的股票")
        
        # 汇总结果
        summary = {
            'date': datetime.now().strftime('%Y-%m-%d'),
            'total_stocks': len(symbols),
            'data_fetched': len(stock_data),
            'selected_count': len(results),
            'top_picks': results[:10] if results else [],
            'all_results': results
        }
        
        # 打印Top结果
        if results:
            logger.info("\n" + "=" * 50)
            logger.info("今日选股结果 (Top 10):")
            logger.info("=" * 50)
            for i, r in enumerate(results[:10], 1):
                logger.info(
                    f"{i}. {r['symbol']} | "
                    f"收盘: {r['close']:.2f} | "
                    f"涨幅: {r['change_pct']:.2f}% | "
                    f"得分: {r['total_score']:.1f} | "
                    f"策略: {', '.join(r['matched_strategies'])}"
                )
        else:
            logger.warning("今日无符合选股条件的股票")
        
        logger.info("\n分析完成!")
        return summary
    
    def analyze_single_stock(self, symbol: str) -> dict:
        """
        分析单只股票
        
        Args:
            symbol: 股票代码
        
        Returns:
            dict: 分析结果
        """
        logger.info(f"分析股票: {symbol}")
        
        # 获取数据
        df = self.fetcher.get_history_data(symbol)
        if df.empty:
            return {'error': f'无法获取 {symbol} 数据'}
        
        # 计算技术指标
        df = self.analyzer.analyze_all(df)
        
        # 获取信号
        signals = self.analyzer.get_signals(df)
        
        # 选股分析
        selection = self.selector.select(df)
        
        # 最新行情
        latest = df.iloc[-1]
        
        return {
            'symbol': symbol,
            'date': latest.name.strftime('%Y-%m-%d'),
            'close': latest['close'],
            'change_pct': latest['change_pct'],
            'volume': latest['volume'],
            'turnover': latest['turnover'],
            'indicators': {
                'MA5': latest['MA5'],
                'MA10': latest['MA10'],
                'MA20': latest['MA20'],
                'MACD_DIF': latest['MACD_DIF'],
                'MACD_DEA': latest['MACD_DEA'],
                'KDJ_K': latest['KDJ_K'],
                'KDJ_D': latest['KDJ_D'],
                'KDJ_J': latest['KDJ_J'],
                'RSI6': latest['RSI6'],
                'BOLL_UPPER': latest['BOLL_UPPER'],
                'BOLL_LOWER': latest['BOLL_LOWER'],
            },
            'signals': signals,
            'selection': selection
        }


def main():
    """主函数"""
    # 创建输出目录
    os.makedirs("output", exist_ok=True)
    os.makedirs("data/raw", exist_ok=True)
    os.makedirs("data/processed", exist_ok=True)
    
    # 初始化分析器
    analysis = DailyStockAnalysis()
    
    # 执行每日分析
    result = analysis.run_daily_analysis()
    
    # 保存结果
    import json
    output_file = f"output/analysis_{result['date']}.json"
    with open(output_file, 'w', encoding='utf-8') as f:
        # 转换为可序列化格式
        save_result = {
            'date': result['date'],
            'total_stocks': result['total_stocks'],
            'data_fetched': result['data_fetched'],
            'selected_count': result['selected_count'],
            'top_picks': [
                {
                    'symbol': r['symbol'],
                    'close': float(r['close']),
                    'change_pct': float(r['change_pct']),
                    'total_score': float(r['total_score']),
                    'matched_strategies': r['matched_strategies']
                }
                for r in result['top_picks']
            ]
        }
        json.dump(save_result, f, ensure_ascii=False, indent=2)
    
    logger.info(f"结果已保存至: {output_file}")
    
    return result


if __name__ == "__main__":
    main()
