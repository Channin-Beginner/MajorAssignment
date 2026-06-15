# MajorAssignment - 专业综合实训项目集

## 项目简介
本专业实训项目集包含多个独立的数据科学与量化金融方向的综合案例，涵盖**股票量化分析**、**数据可视化**、**机器学习建模**等多个前沿技术领域。项目采用模块化设计，每个子项目均可独立运行与扩展。

## 项目组成

### 1. LiangHua - 股票量化分析系统
**功能概述**:
- 多数据源接入（akshare/Tushare/Yahoo Finance）
- 技术指标计算（MA/MACD/RSI/KDJ/BOLL等）
- 策略回测引擎（均线交叉/复合策略）
- LLM智能分析报告生成
- Streamlit交互式Dashboard

**技术栈**:
- Python + pandas + numpy
- akshare数据接口
- backtrader回测框架
- LangChain + LLM API
- Streamlit可视化

**核心模块**:
```

LiangHua/
├── data_fetcher.py      # 数据获取模块
├── quant_analysis.py    # 量化分析引擎
├── strategy.py          # 策略工厂（支持自定义策略）
├── backtest.py          # 回测引擎与绩效评估
├── llm_integration.py   # LLM智能分析集成
├── quant_dashboard.py   # Streamlit交互界面
└── main.py              # 主程序入口
```
**快速开始**:
```
bash
cd LiangHua
pip install -r requirements.txt
streamlit run quant_dashboard.py
```
### 2. SuYuan - 溯源分析模块
**功能概述**:
- 数据血缘追踪
- 特征重要性分析
- 模型决策解释

### 3. Mira - 环境配置中心
**功能概述**:
- `.env`环境变量管理
- API密钥安全存储
- 多环境配置切换

## 技术特色

### 1. 量化分析系统亮点
- **多策略支持**: 内置均线交叉、动量、均值回归等经典策略
- **LLM赋能**: 自动生成自然语言分析报告（持仓建议/风险提示）
- **可视化看板**: 实时展示K线图/资金曲线/回撤分析
- **异步编程**: asyncio并发获取多只股票数据

### 2. 工程化实践
- 模块化架构设计（高内聚低耦合）
- 日志系统（loguru结构化日志）
- 异常处理与容错机制
- 配置文件分离（.env + YAML）

## 典型应用场景

### 场景1: 单股技术分析
```
python
from LiangHua.data_fetcher import DataFetcher
from LiangHua.quant_analysis import QuantitativeAnalyzer

# 获取数据
fetcher = DataFetcher(use_akshare=True)
data = fetcher.get_stock_data("600519", "2023-01-01", "2023-12-31")

# 计算指标
analyzer = QuantitativeAnalyzer()
data_with_indicators = analyzer.calculate_technical_indicators(data)

# 生成信号
signals = analyzer.generate_signals(data_with_indicators)
```
### 场景2: 策略回测
```
python
from LiangHua.strategy import MovingAverageCrossStrategy
from LiangHua.backtest import BacktestEngine

# 定义策略
strategy = MovingAverageCrossStrategy(short_window=5, long_window=20)

# 执行回测
engine = BacktestEngine(initial_capital=100000)
results = engine.run_backtest(data, strategy)

# 绩效评估
print(f"年化收益率: {results['annual_return']:.2%}")
print(f"最大回撤: {results['max_drawdown']:.2%}")
print(f"夏普比率: {results['sharpe_ratio']:.2f}")
```
### 场景3: LLM智能分析
```
python
from LiangHua.llm_integration import create_llm_analyzer

llm = create_llm_analyzer()
report = llm.generate_analysis_report(
    stock_code="600519",
    backtest_results=results,
    period="2023年度"
)
print(report)
```
## 数据源说明
- **akshare**: 免费开源的中国金融市场数据接口
- **Tushare Pro**: 需要积分的高级数据源
- **Yahoo Finance**: 国际股票市场数据

## 注意事项
1. 首次运行需在`mira/.env`配置API密钥（LLM/Tushare等）
2. akshare数据源受网络影响可能不稳定
3. 回测结果仅供参考，不构成投资建议

## 扩展方向
- 接入更多数据源（Wind/东方财富）
- 实现机器学习策略（LSTM/Transformer预测）
- 增加风险管理模块（VaR计算/压力测试）
- 部署为Web服务（FastAPI + Vue前端）

## 许可证
MIT License
```
