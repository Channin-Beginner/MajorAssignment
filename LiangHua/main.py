#!/usr/bin/env python3
"""
量化分析主程序入口
整合数据获取、量化分析、策略回测和LLM分析功能
"""

import asyncio
import sys
import os
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
import argparse
import json
from dotenv import load_dotenv
import pandas as pd

# 添加项目根路径
project_root = Path(__file__).parent.parent.parent
sys.path.append(str(project_root))

# -------------------------- 第一步：设置路径和加载环境变量 --------------------------
# 先加载环境变量，再导入自定义模块

# 设置项目根路径
project_root = Path(__file__).parent.parent
env_file_path = project_root / "mira" / ".env"

print(f"项目根目录: {project_root}")
print(f"环境变量文件路径: {env_file_path}")

# 检查并加载环境变量
if env_file_path.exists():
    load_dotenv(env_file_path)
    print("✅ 已加载环境变量文件")
else:
    print("⚠️ 警告: 未找到.env文件，尝试从系统环境变量加载")

# 添加项目根目录到系统路径
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

# 导入自定义模块
from LiangHua.data_fetcher import DataFetcher
from LiangHua.quant_analysis import QuantitativeAnalyzer
from LiangHua.strategy import BaseStrategy, StrategyFactory, MovingAverageCrossStrategy, CompositeStrategy
from LiangHua.backtest import BacktestEngine, BacktestAnalyzer
from LiangHua.llm_integration import create_llm_analyzer

# 配置日志
import logging
from loguru import logger

# 移除默认日志处理器
logger.remove()

# 添加自定义日志格式
logger.add(
    sys.stdout,
    format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
           "<level>{level: <8}</level> | "
           "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> | "
           "<level>{message}</level>",
    level="INFO",
    colorize=True
)

class QuantAnalysisSystem:
    """量化分析系统主类"""
    
    def __init__(self, use_akshare: bool = True):
        """
        初始化量化分析系统
        
        Args:
            use_akshare: 是否使用akshare作为数据源
        """
        self.data_fetcher = DataFetcher(use_akshare=use_akshare)
        self.quant_analyzer = QuantitativeAnalyzer()
        self.backtest_engine = BacktestEngine()
        self.backtest_analyzer = BacktestAnalyzer()
        self.llm_analyzer = create_llm_analyzer()
        
        # 结果存储
        self.analysis_results = {}
        self.backtest_results = {}
        self.llm_reports = {}
        
        logger.info("量化分析系统初始化完成")
    
    async def run_complete_analysis(self, 
                                  stock_codes: List[str], 
                                  start_date: str, 
                                  end_date: str,
                                  strategy_config: Dict[str, Any] = None,
                                  use_llm: bool = True) -> Dict[str, Any]:
        """
        运行完整的量化分析流程
        
        Args:
            stock_codes: 股票代码列表
            start_date: 开始日期 (YYYY-MM-DD)
            end_date: 结束日期 (YYYY-MM-DD)
            strategy_config: 策略配置
            use_llm: 是否使用LLM分析
            
        Returns:
            Dict: 完整分析结果
        """
        logger.info("开始运行完整量化分析流程")
        logger.info(f"股票代码: {stock_codes}")
        logger.info(f"时间范围: {start_date} 到 {end_date}")
        
        results = {}
        
        try:
            # 1. 获取股票数据
            logger.info("步骤1: 获取股票数据...")
            stock_data = await self._fetch_stock_data(stock_codes, start_date, end_date)
            
            if not stock_data:
                logger.error("无法获取股票数据，分析终止")
                return {"error": "数据获取失败"}
            
            results['stock_data'] = stock_data
            
            # 2. 量化分析和技术指标计算
            logger.info("步骤2: 进行量化分析和技术指标计算...")
            analysis_results = await self._perform_quantitative_analysis(stock_data)
            results['quantitative_analysis'] = analysis_results
            
            # 3. 策略回测
            logger.info("步骤3: 运行策略回测...")
            backtest_results = await self._run_strategy_backtest(stock_data, strategy_config)
            results['backtest_results'] = backtest_results
            
            # 4. LLM智能分析（可选）
            if use_llm and self.llm_analyzer:
                logger.info("步骤4: 使用LLM进行智能分析...")
                llm_reports = await self._generate_llm_reports(backtest_results, stock_codes, f"{start_date}到{end_date}")
                results['llm_reports'] = llm_reports
            else:
                logger.info("跳过LLM分析步骤")
                results['llm_reports'] = {"info": "LLM分析未启用"}
            
            # 5. 生成综合报告
            logger.info("步骤5: 生成综合报告...")
            summary_report = self._generate_summary_report(results)
            results['summary_report'] = summary_report
            
            # 存储结果
            self.analysis_results = results
            
            logger.success("量化分析流程完成")
            return results
            
        except Exception as e:
            logger.error(f"量化分析流程失败: {e}")
            import traceback
            traceback.print_exc()
            return {"error": f"分析失败: {str(e)}"}
    
    async def _fetch_stock_data(self, stock_codes: List[str], start_date: str, end_date: str) -> Dict[str, pd.DataFrame]:
        """获取股票数据"""
        stock_data = {}
        
        for code in stock_codes:
            logger.info(f"获取股票 {code} 的数据...")
            try:
                data = self.data_fetcher.get_stock_data(code, start_date, end_date)
                if data is not None and not data.empty:
                    stock_data[code] = data
                    logger.success(f"成功获取 {code} 数据，共 {len(data)} 条记录")
                else:
                    logger.warning(f"无法获取 {code} 的数据")
            except Exception as e:
                logger.error(f"获取 {code} 数据时出错: {e}")
        
        return stock_data
    
    async def _perform_quantitative_analysis(self, stock_data: Dict[str, pd.DataFrame]) -> Dict[str, Any]:
        """执行量化分析"""
        analysis_results = {}
        
        for code, data in stock_data.items():
            logger.info(f"对 {code} 进行量化分析...")
            try:
                # 计算技术指标
                data_with_indicators = self.quant_analyzer.calculate_technical_indicators(data)
                
                # 计算收益率
                data_with_returns = self.quant_analyzer.calculate_returns(data_with_indicators)
                
                # 生成交易信号
                data_with_signals = self.quant_analyzer.generate_signals(data_with_returns)
                
                # 统计摘要
                stats_summary = self.quant_analyzer.get_statistical_summary(data_with_signals)
                
                analysis_results[code] = {
                    'data': data_with_signals,
                    'statistical_summary': stats_summary,
                    'analysis_timestamp': datetime.now().isoformat()
                }
                
                logger.success(f"{code} 量化分析完成")
                
            except Exception as e:
                logger.error(f"{code} 量化分析失败: {e}")
                analysis_results[code] = {"error": str(e)}
        
        return analysis_results
    
    async def _run_strategy_backtest(self, stock_data: Dict[str, pd.DataFrame], 
                                    strategy_config: Dict[str, Any] = None) -> Dict[str, Any]:
        if strategy_config is None:
            strategy_config = {
                'strategy_type': 'ma_cross',
                'parameters': {'short_window': 5, 'long_window': 20}
            }
        
        backtest_results = {}
        
        for code, data in stock_data.items():
            if 'error' in data:
                logger.warning(f"跳过 {code} 的回测(数据错误)")
                continue
                
            logger.info(f"对 {code} 运行策略回测...")
            try:
                # 创建策略（支持嵌套策略配置）
                strategy = self._create_strategy_from_config(strategy_config)
                
                # 运行回测
                result = self.backtest_engine.run_backtest(
                    data=data,
                    strategy=strategy,
                    quantity_per_trade=1000,  # 每次交易1000股
                    stop_loss=5.0,  # 5%止损
                    take_profit=10.0  # 10%止盈
                )
                
                backtest_results[code] = result
                # 添加到比较器
                self.backtest_analyzer.add_backtest_result(f"{code}_{strategy.name}", result)
                logger.success(f"{code} 回测完成")
                
            except Exception as e:
                logger.error(f"{code} 回测失败: {e}")
                backtest_results[code] = {"error": str(e)}
        
        # 多策略比较
        if len(backtest_results) > 1:
            comparison = self.backtest_analyzer.compare_strategies()
            backtest_results['strategy_comparison'] = comparison
        
        return backtest_results
    
    def _create_strategy_from_config(self, config: Dict[str, Any]) -> BaseStrategy:
        """从配置字典创建策略（支持嵌套策略）"""
        strategy_type = config.get('strategy_type', 'ma_cross')
        parameters = config.get('parameters', {})
        
        # 如果是复合策略，需要递归创建子策略
        if strategy_type in ['composite', 'enhanced_composite']:
            if 'strategies' in parameters:
                strategies = []
                for strategy_config in parameters['strategies']:
                    if isinstance(strategy_config, dict):
                        # 递归创建子策略
                        strategy = self._create_strategy_from_config(strategy_config)
                        strategies.append(strategy)
                    else:
                        # 已经是策略对象
                        strategies.append(strategy_config)
                parameters['strategies'] = strategies
        
        return StrategyFactory.create_strategy(strategy_type, **parameters)
    
    async def _generate_llm_reports(self, backtest_results: Dict[str, Any], 
                                  stock_codes: List[str], period: str) -> Dict[str, Any]:
        """生成LLM分析报告"""
        llm_reports = {}
        
        for code in stock_codes:
            if code not in backtest_results or 'error' in backtest_results[code]:
                logger.warning(f"跳过 {code} 的LLM分析（回测结果不可用）")
                continue
                
            logger.info(f"为 {code} 生成LLM分析报告...")
            try:
                report = await self.llm_analyzer.analyze_backtest_results(
                    backtest_results=backtest_results[code],
                    stock_code=code,
                    period=period
                )
                
                llm_reports[code] = report
                logger.success(f"{code} LLM分析完成")
                
            except Exception as e:
                logger.error(f"{code} LLM分析失败: {e}")
                llm_reports[code] = {"error": str(e)}
        
        return llm_reports
    
    def _generate_summary_report(self, results: Dict[str, Any]) -> Dict[str, Any]:
        """生成综合报告"""
        summary = {
            'report_generated_at': datetime.now().isoformat(),
            'analysis_summary': {},
            'performance_ranking': [],
            'recommendations': []
        }
        
        # 提取关键指标
        performance_data = []
        
        backtest_results = results.get('backtest_results', {})
        for code, result in backtest_results.items():
            if code == 'strategy_comparison' or 'error' in result:
                continue
                
            metrics = result.get('performance_metrics', {})
            performance_data.append({
                'stock_code': code,
                'annual_return': metrics.get('annual_return_pct', 0),
                'max_drawdown': metrics.get('max_drawdown_pct', 0),
                'sharpe_ratio': metrics.get('sharpe_ratio', 0),
                'win_rate': metrics.get('win_rate_pct', 0)
            })
        
        # 按年化收益率排序
        performance_data.sort(key=lambda x: x['annual_return'], reverse=True)
        summary['performance_ranking'] = performance_data
        
        # 生成分析摘要
        if performance_data:
            best_stock = performance_data[0]
            worst_stock = performance_data[-1]
            
            summary['analysis_summary'] = {
                'best_performer': {
                    'stock': best_stock['stock_code'],
                    'annual_return': best_stock['annual_return'],
                    'sharpe_ratio': best_stock['sharpe_ratio']
                },
                'worst_performer': {
                    'stock': worst_stock['stock_code'],
                    'annual_return': worst_stock['annual_return'],
                    'max_drawdown': worst_stock['max_drawdown']
                },
                'average_performance': {
                    'avg_return': sum(x['annual_return'] for x in performance_data) / len(performance_data),
                    'avg_sharpe': sum(x['sharpe_ratio'] for x in performance_data) / len(performance_data)
                }
            }
        
        # 生成投资建议
        recommendations = self._generate_investment_recommendations(performance_data)
        summary['recommendations'] = recommendations
        
        return summary
    
    def _generate_investment_recommendations(self, performance_data: List[Dict]) -> List[str]:
        """生成投资建议"""
        recommendations = []
        
        if not performance_data:
            return ["暂无足够数据生成投资建议"]
        
        # 分析整体表现
        avg_return = sum(x['annual_return'] for x in performance_data) / len(performance_data)
        avg_sharpe = sum(x['sharpe_ratio'] for x in performance_data) / len(performance_data)
        max_drawdown = max(x['max_drawdown'] for x in performance_data)
        
        # 市场环境判断
        if avg_return > 15:
            market_outlook = "牛市"
        elif avg_return > 5:
            market_outlook = "震荡市"
        else:
            market_outlook = "熊市"
        
        recommendations.append(f"市场环境判断: {market_outlook}")
        recommendations.append(f"平均年化收益率: {avg_return:.2f}%")
        recommendations.append(f"平均夏普比率: {avg_sharpe:.2f}")
        
        # 风险提示
        if max_drawdown > 30:
            recommendations.append("⚠️ 高风险提示: 最大回撤超过30%，请注意风险控制")
        elif max_drawdown > 20:
            recommendations.append("⚠️ 中风险提示: 最大回撤超过20%，建议谨慎投资")
        
        # 选股建议
        if len(performance_data) > 1:
            best_stock = performance_data[0]
            recommendations.append(f"💡 推荐关注: {best_stock['stock_code']} "
                                 f"(年化收益{best_stock['annual_return']:.2f}%, "
                                 f"夏普比率{best_stock['sharpe_ratio']:.2f})")
        
        # 策略建议
        if avg_sharpe > 1.0:
            recommendations.append("✅ 策略表现良好，可以考虑实盘验证")
        else:
            recommendations.append("🔧 策略需要优化，建议调整参数或更换策略")
        
        return recommendations
    
    def save_results(self, filepath: str = None):
        """保存分析结果到文件"""
        if not self.analysis_results:
            logger.warning("没有分析结果可保存")
            return
        
        if filepath is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filepath = f"quant_analysis_results_{timestamp}.json"
        
        try:
            # 处理无法序列化的对象（如DataFrame）
            def json_serializer(obj):
                if isinstance(obj, (pd.DataFrame, pd.Series)):
                    return obj.to_dict()
                elif hasattr(obj, 'isoformat'):  # 处理datetime对象
                    return obj.isoformat()
                elif hasattr(obj, '__dict__'):  # 处理自定义对象
                    return obj.__dict__
                else:
                    return str(obj)
            
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(self.analysis_results, f, indent=2, ensure_ascii=False, default=json_serializer)
            
            logger.success(f"分析结果已保存至: {filepath}")
            
        except Exception as e:
            logger.error(f"保存结果失败: {e}")
    
    def display_results(self):
        """在控制台显示分析结果"""
        if not self.analysis_results:
            logger.warning("没有分析结果可显示")
            return
        
        print("\n" + "="*80)
        print("📊 量化分析结果摘要")
        print("="*80)
        
        summary = self.analysis_results.get('summary_report', {})
        backtest_results = self.analysis_results.get('backtest_results', {})
        
        # 显示性能排名
        ranking = summary.get('performance_ranking', [])
        if ranking:
            print("\n🏆 股票性能排名:")
            print("-" * 60)
            for i, stock in enumerate(ranking, 1):
                print(f"{i}. {stock['stock_code']}: "
                      f"年化收益{stock['annual_return']:.2f}% | "
                      f"最大回撤{stock['max_drawdown']:.2f}% | "
                      f"夏普比率{stock['sharpe_ratio']:.2f} | "
                      f"胜率{stock['win_rate']:.2f}%")
        
        # 显示分析摘要
        analysis_summary = summary.get('analysis_summary', {})
        if analysis_summary:
            print("\n📈 分析摘要:")
            print("-" * 40)
            best = analysis_summary.get('best_performer', {})
            worst = analysis_summary.get('worst_performer', {})
            avg = analysis_summary.get('average_performance', {})
            
            if best:
                print(f"最佳表现: {best['stock']} "
                      f"(年化{best['annual_return']:.2f}%, 夏普{best['sharpe_ratio']:.2f})")
            if worst:
                print(f"最差表现: {worst['stock']} "
                      f"(年化{worst['annual_return']:.2f}%, 回撤{worst['max_drawdown']:.2f}%)")
            if avg:
                print(f"平均表现: 年化{avg['avg_return']:.2f}%, 夏普{avg['avg_sharpe']:.2f}")
        
        # 显示投资建议
        recommendations = summary.get('recommendations', [])
        if recommendations:
            print("\n💡 投资建议:")
            print("-" * 40)
            for rec in recommendations:
                print(f"• {rec}")
        
        # 显示LLM分析摘要
        llm_reports = self.analysis_results.get('llm_reports', {})
        if llm_reports and 'error' not in llm_reports.get(list(llm_reports.keys())[0], {}):
            print("\n🤖 AI分析摘要:")
            print("-" * 40)
            for code, report in llm_reports.items():
                if 'error' in report:
                    continue
                ai_analysis = report.get('ai_analysis', '')
                if ai_analysis and len(ai_analysis) > 200:
                    # 显示前200个字符
                    print(f"{code}: {ai_analysis[:200]}...")
                elif ai_analysis:
                    print(f"{code}: {ai_analysis}")
        
        print("\n" + "="*80)


async def async_main(args):
    """异步主函数 - 命令行接口"""
    # 设置结束日期（默认为今天）
    if args.end is None:
        args.end = datetime.now().strftime('%Y-%m-%d')
    
    # 策略配置
    # 在 async_main 函数中修改策略配置
    strategy_configs = {
        'ma_cross': {
            'strategy_type': 'ma_cross',
            'parameters': {'short_window': 5, 'long_window': 20}
        },
        'macd': {
            'strategy_type': 'macd', 
            'parameters': {'fast_period': 12, 'slow_period': 26, 'signal_period': 9}
        },
        'rsi': {
            'strategy_type': 'rsi',
            'parameters': {'period': 14, 'overbought': 70, 'oversold': 30}
        },
        'composite': {
            'strategy_type': 'composite',
            'parameters': {
                'strategies': StrategyFactory.get_default_composite_strategies(),
                'weights': [0.4, 0.3, 0.3]  # 分别为MA、MACD、RSI分配权重
            }
        },
        'enhanced_composite': {
            'strategy_type': 'enhanced_composite', 
            'parameters': {
                'strategies': StrategyFactory.get_default_composite_strategies(),
                'voting_threshold': 0.6,  # 需要60%的投票同意
                'use_weighted_voting': True
            }
        }
    }
    
    strategy_config = strategy_configs.get(args.strategy, strategy_configs['ma_cross'])
    
    # 创建量化分析系统
    quant_system = QuantAnalysisSystem(use_akshare=True)
    
    # 运行完整分析
    results = await quant_system.run_complete_analysis(
        stock_codes=args.stocks,
        start_date=args.start,
        end_date=args.end,
        strategy_config=strategy_config,
        use_llm=not args.no_llm
    )
    
    # 显示结果
    quant_system.display_results()
    
    # 保存结果
    if args.save:
        quant_system.save_results(args.save)
    
    # 显示图表
    if args.plot and 'backtest_results' in results:
        logger.info("图表显示功能待实现")
    
    return results


def command_line_mode(argv=None):
    """命令行模式"""
    parser = argparse.ArgumentParser(description='量化分析系统')
    parser.add_argument('--stocks', nargs='+', default=['000001', '600000'],
                       help='股票代码列表 (默认: 000001 600000)')
    parser.add_argument('--start', default='2024-01-01', 
                       help='开始日期 YYYY-MM-DD (默认: 2024-01-01)')
    parser.add_argument('--end', default=None,
                       help='结束日期 YYYY-MM-DD (默认: 今天)')
    parser.add_argument('--strategy', default='ma_cross',
                       choices=['ma_cross', 'macd', 'rsi', 'composite'],
                       help='交易策略 (默认: ma_cross)')
    parser.add_argument('--no-llm', action='store_true',
                       help='禁用LLM分析')
    parser.add_argument('--save', metavar='FILEPATH',
                       help='保存结果到文件')
    parser.add_argument('--plot', action='store_true',
                       help='显示性能图表')
    
    if argv is None:
        args = parser.parse_args()
    else:
        args = parser.parse_args(argv)
    
    # 运行主程序
    try:
        results = asyncio.run(async_main(args))
        return results
    except KeyboardInterrupt:
        logger.info("程序被用户中断")
    except Exception as e:
        logger.error(f"程序执行错误: {e}")
        import traceback
        traceback.print_exc()


def run_interactive_mode():
    """交互式模式"""
    print("\n" + "="*60)
    print("欢迎使用量化分析系统（交互式模式）")
    print("="*60)
    
    # 获取股票代码
    stocks_input = input("请输入股票代码（多个代码用空格分隔，例如：000001 600000）: ").strip()
    if not stocks_input:
        stocks = ['000001', '600000']
        print(f"使用默认股票代码: {stocks}")
    else:
        stocks = stocks_input.split()
    
    # 获取开始日期
    start_date = input("请输入开始日期（YYYY-MM-DD，默认：2024-01-01）: ").strip()
    if not start_date:
        start_date = '2024-01-01'
        print(f"使用默认开始日期: {start_date}")
    
    # 获取结束日期
    end_date = input("请输入结束日期（YYYY-MM-DD，默认：今天）: ").strip()
    if not end_date:
        end_date = datetime.now().strftime('%Y-%m-%d')
        print(f"使用结束日期: {end_date}")
    
    # 选择策略
    print("\n请选择交易策略：")
    print("1. 移动平均线交叉策略 (MA Cross)")
    print("2. MACD策略")
    print("3. RSI策略")
    print("4. 复合策略")
    strategy_choice = input("请输入选择（1-4，默认1）: ").strip()
    
    strategy_map = {
        '1': 'ma_cross',
        '2': 'macd',
        '3': 'rsi',
        '4': 'composite'
    }
    strategy_type = strategy_map.get(strategy_choice, 'ma_cross')
    
    # 是否使用LLM
    use_llm_input = input("是否使用LLM进行智能分析？(y/n，默认y): ").strip().lower()
    use_llm = not (use_llm_input == 'n' or use_llm_input == 'no')
    
    # 是否保存结果
    save_file = input("请输入保存结果的路径（直接回车则不保存）: ").strip()
    if not save_file:
        save_file = None
    
    # 是否显示图表
    plot_input = input("是否显示性能图表？(y/n，默认n): ").strip().lower()
    show_plot = plot_input == 'y' or plot_input == 'yes'
    
    # 配置策略参数
    strategy_configs = {
        'ma_cross': {
            'strategy_type': 'ma_cross',
            'parameters': {'short_window': 5, 'long_window': 20}
        },
        'macd': {
            'strategy_type': 'macd', 
            'parameters': {'fast_period': 12, 'slow_period': 26, 'signal_period': 9}
        },
        'rsi': {
            'strategy_type': 'rsi',
            'parameters': {'period': 14, 'overbought': 70, 'oversold': 30}
        },
        'composite': {
            'strategy_type': 'composite',
            'parameters': {
                'strategies': [
                    MovingAverageCrossStrategy(5, 20),
                ],
                'weights': [1.0]  # 等权重
            }
        }
    }
    
    strategy_config = strategy_configs.get(strategy_type)
    
    # 创建量化分析系统
    quant_system = QuantAnalysisSystem(use_akshare=True)
    
    # 运行分析
    async def run_analysis():
        return await quant_system.run_complete_analysis(
            stock_codes=stocks,
            start_date=start_date,
            end_date=end_date,
            strategy_config=strategy_config,
            use_llm=use_llm
        )
    
    print("\n开始分析...")
    results = asyncio.run(run_analysis())
    
    # 显示结果
    quant_system.display_results()
    
    # 保存结果
    if save_file:
        quant_system.save_results(save_file)
    
    # 显示图表
    if show_plot and 'backtest_results' in results:
        logger.info("图表显示功能待实现")
    
    return results


if __name__ == "__main__":
    # 检查是否以交互模式运行
    if len(sys.argv) == 1:
        # 没有命令行参数，进入交互模式
        try:
            results = run_interactive_mode()
        except KeyboardInterrupt:
            logger.info("程序被用户中断")
        except Exception as e:
            logger.error(f"程序执行错误: {e}")
            import traceback
            traceback.print_exc()
    else:
        # 命令行参数模式
        try:
            results = command_line_mode()
        except KeyboardInterrupt:
            logger.info("程序被用户中断")
        except Exception as e:
            logger.error(f"程序执行错误: {e}")
            import traceback
            traceback.print_exc()
