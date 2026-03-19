# 大A股票分析项目 (Daily Stock Analysis)

每日行情追踪与技术指标分析系统，专注于A股市场。

## 功能特性

- 📊 **每日行情抓取** - 自动获取A股实时行情数据
- 📈 **技术指标分析** - MA、MACD、KDJ、RSI、BOLL等
- 📋 **选股策略** - 基于技术指标的自定义选股
- 📉 **可视化报告** - 生成K线图和技术指标图表
- ⏰ **定时任务** - 支持每日自动运行

## 项目结构

```
daily-stock-analysis/
├── data/                   # 数据存储目录
│   ├── raw/               # 原始数据
│   └── processed/         # 处理后数据
├── src/                    # 源代码
│   ├── fetcher/           # 数据抓取模块
│   ├── analyzer/          # 技术分析模块
│   ├── strategies/        # 选股策略
│   └── reports/           # 报告生成
├── config/                 # 配置文件
├── logs/                   # 日志文件
└── output/                 # 输出文件
```

## 数据来源

- 东方财富网
- 新浪财经
- Tushare Pro API

## 技术栈

- Python 3.10+
- pandas / numpy
- akshare (A股数据接口)
- matplotlib / mplfinance (可视化)

## 快速开始

```bash
# 安装依赖
pip install -r requirements.txt

# 运行每日分析
python src/main.py
```

## License

MIT
