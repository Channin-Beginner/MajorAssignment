import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime, timedelta
import json
import sys
import asyncio
import traceback
from pathlib import Path
import math

# 添加项目路径
project_root = Path(__file__).parent.parent
sys.path.append(str(project_root))

# 页面配置
st.set_page_config(
    page_title="量化分析系统",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 自定义CSS样式
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 10px;
        margin: 0.5rem 0;
    }
    .positive {
        color: #00cc96;
    }
    .negative {
        color: #ef553b;
    }
    .analysis-in-progress {
        text-align: center;
        padding: 2rem;
        background-color: #f8f9fa;
        border-radius=10px;
        margin: 2rem 0;
    }
    .result-section {
        background-color: white;
        border-radius: 10px;
        padding: 1.5rem;
        margin: 1rem 0;
        box-shadow: 0 2px 8px rgba(0,0,0,0.1);
    }
    .debug-box {
        background-color: #f8f9fa;
        border-left: 4px solid #6c757d;
        padding: 1rem;
        margin: 1rem 0;
    }
    .error-box {
        background-color: #f8d7da;
        border-left: 4px solid #dc3545;
        padding: 1rem;
        margin: 1rem 0;
    }
</style>
""", unsafe_allow_html=True)

class QuantAnalysisDashboard:
    """量化分析系统仪表板"""
    
    def __init__(self):
        self.analysis_results = {}
        self.quant_system = None
        self.error_message = None
        
        # 尝试导入后端分析系统
        try:
            # 从main.py导入后端分析类
            from main import QuantAnalysisSystem
            self.backend_available = True
            self.quant_system = self._safe_init_quant_system()
        except ImportError as e:
            st.warning(f"无法导入后端分析模块: {e}")
            st.warning("将使用模拟数据进行演示")
            self.backend_available = False
        except Exception as e:
            st.error(f"后端系统初始化失败: {e}")
            self.backend_available = False
    
    def _safe_init_quant_system(self):
        """安全初始化量化分析系统"""
        try:
            from main import QuantAnalysisSystem
            system = QuantAnalysisSystem(use_akshare=True)
            return system
        except Exception as e:
            st.error(f"测试初始化失败: {e}")
            return None
    
    def setup_sidebar(self):
        """设置侧边栏"""
        st.sidebar.title("⚙️ 分析配置")
        
        # 股票代码输入
        st.sidebar.subheader("📊 股票选择")
        stock_input = st.sidebar.text_input(
            "股票代码（多个用空格分隔）",
            value="600519",
            help="输入要分析的股票代码，多个代码用空格分隔"
        )
        stock_codes = [code.strip() for code in stock_input.split() if code.strip()]
        
        if not stock_codes:
            stock_codes = ["600519"]
        
        # 时间范围选择
        st.sidebar.subheader("📅 时间范围")
        col1, col2 = st.sidebar.columns(2)
        with col1:
            start_date = st.date_input(
                "开始日期",
                value=datetime(2020, 1, 1),
                max_value=datetime.today()
            )
        with col2:
            end_date = st.date_input(
                "结束日期", 
                value=datetime.today(),
                max_value=datetime.today()
            )
        
        # 策略选择
        st.sidebar.subheader("🎯 交易策略")
        strategy = st.sidebar.selectbox(
            "选择分析策略",
            ["ma_cross", "macd", "rsi", "composite"],
            format_func=lambda x: {
                "ma_cross": "移动平均线交叉",
                "macd": "MACD策略", 
                "rsi": "RSI策略",
                "composite": "复合策略"
            }.get(x, x),
            index=0,  # 默认选择移动平均线交叉
            help="选择要使用的量化交易策略"
        )
        
        # 根据选择的策略显示参数
        strategy_params = {}
        if strategy == "ma_cross":
            col1, col2 = st.sidebar.columns(2)
            with col1:
                short_window = st.slider("短期窗口", 5, 50, 5)
            with col2:
                long_window = st.slider("长期窗口", 20, 200, 20)
            strategy_params = {
                "strategy_type": "ma_cross",
                "parameters": {"short_window": short_window, "long_window": long_window}
            }
        elif strategy == "macd":
            col1, col2, col3 = st.sidebar.columns(3)
            with col1:
                fast_period = st.slider("快线周期", 5, 20, 12)
            with col2:
                slow_period = st.slider("慢线周期", 20, 50, 26)
            with col3:
                signal_period = st.slider("信号周期", 5, 20, 9)
            strategy_params = {
                "strategy_type": "macd",
                "parameters": {
                    "fast_period": fast_period,
                    "slow_period": slow_period, 
                    "signal_period": signal_period
                }
            }
        elif strategy == "rsi":
            col1, col2, col3 = st.sidebar.columns(3)
            with col1:
                period = st.slider("RSI周期", 5, 30, 14)
            with col2:
                overbought = st.slider("超买阈值", 60, 90, 70)
            with col3:
                oversold = st.slider("超卖阈值", 10, 40, 30)
            strategy_params = {
                "strategy_type": "rsi",
                "parameters": {"period": period, "overbought": overbought, "oversold": oversold}
            }
        else:  # composite策略
            # 简化复合策略参数
            strategy_params = {
                "strategy_type": "ma_cross",  # 暂时使用ma_cross
                "parameters": {"short_window": 5, "long_window": 20}
            }
            st.sidebar.info("复合策略暂时使用移动平均线交叉策略")
        
        # 分析选项
        st.sidebar.subheader("🔧 分析选项")
        use_llm = st.sidebar.checkbox("使用AI分析", value=True, help="启用LLM智能分析功能")
        show_charts = st.sidebar.checkbox("显示详细图表", value=True)
        
        # 操作按钮
        st.sidebar.markdown("---")
        
        # 使用st.form来避免页面自动刷新
        with st.sidebar.form("analysis_form"):
            analyze_btn = st.form_submit_button("🚀 开始分析", type="primary", width='stretch')
        
        reset_btn = st.sidebar.button("🔄 重置配置", width='stretch')
        
        return {
            "stock_codes": stock_codes,
            "start_date": start_date.strftime("%Y-%m-%d"),
            "end_date": end_date.strftime("%Y-%m-%d"),
            "strategy_config": strategy_params,
            "use_llm": use_llm,
            "show_charts": show_charts,
            "analyze_clicked": analyze_btn,
            "reset_clicked": reset_btn
        }
    
    def display_header(self):
        """显示页头"""
        st.markdown('<h1 class="main-header">📈 智能量化分析系统</h1>', unsafe_allow_html=True)
        
        # 系统状态指示器
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            status = "正常" if self.backend_available else "异常"
            delta_color = "normal" if self.backend_available else "inverse"
            st.metric("后端状态", status, delta="在线" if self.backend_available else "离线", delta_color=delta_color)
        with col2:
            st.metric("数据源", "akshare", delta="可用")
        with col3:
            ai_status = "激活" if self.backend_available else "未启用"
            st.metric("AI分析", ai_status, delta="就绪" if self.backend_available else "未就绪")
        with col4:
            st.metric("最后更新", datetime.now().strftime("%H:%M:%S"))
        
        st.markdown("---")
    
    def display_debug_info(self, results):
        """显示调试信息"""
        with st.expander("🔧 调试信息（展开查看详细数据）"):
            st.write("**结果类型:**", type(results).__name__)
            
            if isinstance(results, dict):
                st.write("**结果键:**", list(results.keys()))
                
                for key, value in results.items():
                    st.subheader(f"📦 {key}")
                    
                    if key == "stock_data" and isinstance(value, dict):
                        for stock_code, stock_df in value.items():
                            if isinstance(stock_df, pd.DataFrame):
                                st.write(f"**{stock_code} 数据形状:**", stock_df.shape)
                                st.write(f"**{stock_code} 数据列:**", list(stock_df.columns))
                                with st.expander(f"查看 {stock_code} 前5行数据"):
                                    st.dataframe(stock_df.head())
                            else:
                                st.write(f"**{stock_code} 数据类型:**", type(stock_df))
                    
                    elif key == "summary_report" and isinstance(value, dict):
                        st.write("**总结报告内容:**")
                        # 使用JSON格式更清晰地显示
                        st.json(value)
                    
                    elif key == "backtest_results" and isinstance(value, dict):
                        st.write("**回测结果:**")
                        for stock_code, backtest_data in value.items():
                            if stock_code != "strategy_comparison":
                                if isinstance(backtest_data, dict) and "error" in backtest_data:
                                    st.error(f"- {stock_code}: 回测错误: {backtest_data['error']}")
                                elif isinstance(backtest_data, dict):
                                    st.success(f"- {stock_code}: 回测成功")
                    
                    elif key == "llm_reports" and isinstance(value, dict):
                        st.write("**LLM报告数量:**", len(value))
                        for stock_code, llm_data in value.items():
                            if isinstance(llm_data, dict) and "ai_analysis" in llm_data:
                                st.write(f"- {stock_code}: ✓ LLM分析可用")
                            else:
                                st.write(f"- {stock_code}: ✗ LLM分析不可用")
                    
                    else:
                        st.write(f"**数据类型:**", type(value))
                        st.write(f"**值:**", str(value)[:200] + "..." if len(str(value)) > 200 else str(value))
            else:
                st.write("**原始结果:**", str(results)[:500])
    
    def display_error_info(self, error_msg):
        """显示错误信息"""
        st.markdown(f"""
        <div class="error-box">
            <h4>❌ 分析过程中发生错误</h4>
            <p><strong>错误信息：</strong> {error_msg}</p>
            <p><strong>可能的原因：</strong></p>
            <ul>
                <li>回测计算中出现除以零错误（常见于波动率或收益率计算）</li>
                <li>数据不完整或存在异常值</li>
                <li>策略参数设置不合理</li>
            </ul>
            <p><strong>建议解决方案：</strong></p>
            <ul>
                <li>尝试不同的时间范围</li>
                <li>调整策略参数</li>
                <li>选择不同的股票</li>
                <li>简化分析配置</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)
    
    def display_overview(self, analysis_data):
        """显示概览信息"""
        st.header("📊 分析概览")
        
        if not analysis_data:
            st.info("👆 请在侧边栏配置分析参数并点击「开始分析」")
            return
        
        # 检查是否有错误
        if "error" in analysis_data:
            self.display_error_info(analysis_data["error"])
            return
        
        # 显示调试信息
        self.display_debug_info(analysis_data)
        
        # 检查是否有总结报告
        if "summary_report" not in analysis_data:
            st.warning("分析结果不完整，请检查后端日志")
            return
        
        summary = analysis_data["summary_report"]
        
        st.markdown('<div class="result-section">', unsafe_allow_html=True)
        
        # 关键指标卡片
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            # 尝试从不同位置获取年化收益
            avg_return = 0
            
            # 首先检查总结报告中是否有平均收益
            if "average_performance" in summary and isinstance(summary["average_performance"], dict):
                avg_perf = summary["average_performance"]
                if "avg_return" in avg_perf:
                    try:
                        avg_return = float(avg_perf["avg_return"])
                    except (ValueError, TypeError):
                        avg_return = 0
            
            # 如果没有，尝试从回测结果中计算平均收益
            if avg_return == 0 and "backtest_results" in analysis_data:
                backtest_results = analysis_data["backtest_results"]
                if isinstance(backtest_results, dict):
                    returns = []
                    for stock_code, stock_data in backtest_results.items():
                        if stock_code != "strategy_comparison" and isinstance(stock_data, dict):
                            metrics = stock_data.get("performance_metrics", {})
                            if metrics and "annual_return_pct" in metrics:
                                try:
                                    returns.append(float(metrics["annual_return_pct"]))
                                except (ValueError, TypeError):
                                    continue
                    
                    if returns:
                        avg_return = sum(returns) / len(returns)
            
            delta_color = "normal" if avg_return >= 0 else "inverse"
            st.metric(
                "平均年化收益率", 
                f"{avg_return:.2f}%" if avg_return != 0 else "N/A",
                delta=f"{avg_return:.2f}%" if avg_return != 0 else "N/A",
                delta_color=delta_color
            )
        
        with col2:
            # 获取夏普比率
            avg_sharpe = 0
            
            # 首先检查总结报告中是否有平均夏普比率
            if "average_performance" in summary and isinstance(summary["average_performance"], dict):
                avg_perf = summary["average_performance"]
                if "avg_sharpe" in avg_perf:
                    try:
                        avg_sharpe = float(avg_perf["avg_sharpe"])
                    except (ValueError, TypeError):
                        avg_sharpe = 0
            
            # 如果没有，尝试从回测结果中计算平均夏普比率
            if avg_sharpe == 0 and "backtest_results" in analysis_data:
                backtest_results = analysis_data["backtest_results"]
                if isinstance(backtest_results, dict):
                    sharpes = []
                    for stock_code, stock_data in backtest_results.items():
                        if stock_code != "strategy_comparison" and isinstance(stock_data, dict):
                            metrics = stock_data.get("performance_metrics", {})
                            if metrics and "sharpe_ratio" in metrics:
                                try:
                                    sharpes.append(float(metrics["sharpe_ratio"]))
                                except (ValueError, TypeError):
                                    continue
                    
                    if sharpes:
                        avg_sharpe = sum(sharpes) / len(sharpes)
            
            st.metric("平均夏普比率", f"{avg_sharpe:.2f}" if avg_sharpe != 0 else "N/A")
        
        with col3:
            # 计算最大回撤
            max_dd = 0
            
            # 首先检查总结报告中是否有最大回撤
            if "average_performance" in summary and isinstance(summary["average_performance"], dict):
                avg_perf = summary["average_performance"]
                if "avg_max_drawdown" in avg_perf:
                    try:
                        max_dd = float(avg_perf["avg_max_drawdown"])
                    except (ValueError, TypeError):
                        max_dd = 0
            
            # 如果没有，尝试从回测结果中计算最大回撤
            if max_dd == 0 and "backtest_results" in analysis_data:
                backtest_results = analysis_data["backtest_results"]
                if isinstance(backtest_results, dict):
                    drawdowns = []
                    for stock_code, stock_data in backtest_results.items():
                        if stock_code != "strategy_comparison" and isinstance(stock_data, dict):
                            metrics = stock_data.get("performance_metrics", {})
                            if metrics and "max_drawdown_pct" in metrics:
                                try:
                                    drawdowns.append(float(metrics["max_drawdown_pct"]))
                                except (ValueError, TypeError):
                                    continue
                    
                    if drawdowns:
                        max_dd = max(drawdowns) if drawdowns else 0
            
            st.metric("最大回撤", f"{max_dd:.2f}%" if max_dd != 0 else "N/A")
        
        with col4:
            # 计算胜率
            win_rate = 0
            
            # 首先检查总结报告中是否有平均胜率
            if "average_performance" in summary and isinstance(summary["average_performance"], dict):
                avg_perf = summary["average_performance"]
                if "avg_win_rate" in avg_perf:
                    try:
                        win_rate = float(avg_perf["avg_win_rate"])
                    except (ValueError, TypeError):
                        win_rate = 0
            
            # 如果没有，尝试从回测结果中计算平均胜率
            if win_rate == 0 and "backtest_results" in analysis_data:
                backtest_results = analysis_data["backtest_results"]
                if isinstance(backtest_results, dict):
                    win_rates = []
                    for stock_code, stock_data in backtest_results.items():
                        if stock_code != "strategy_comparison" and isinstance(stock_data, dict):
                            metrics = stock_data.get("performance_metrics", {})
                            if metrics and "win_rate_pct" in metrics:
                                try:
                                    win_rates.append(float(metrics["win_rate_pct"]))
                                except (ValueError, TypeError):
                                    continue
                    
                    if win_rates:
                        win_rate = sum(win_rates) / len(win_rates)
            
            st.metric("平均胜率", f"{win_rate:.2f}%" if win_rate != 0 else "N/A")
        
        st.markdown('</div>', unsafe_allow_html=True)
        
        # 性能排名
        st.subheader("🏆 股票性能排名")
        
        # 检查是否有性能排名数据
        performance_ranking = summary.get("performance_ranking", [])
        
        if not performance_ranking and "backtest_results" in analysis_data:
            # 从回测结果中创建性能排名
            backtest_results = analysis_data["backtest_results"]
            if isinstance(backtest_results, dict):
                performance_data = []
                for stock_code, stock_data in backtest_results.items():
                    if stock_code != "strategy_comparison" and isinstance(stock_data, dict):
                        metrics = stock_data.get("performance_metrics", {})
                        if metrics:
                            perf_item = {
                                "stock_code": stock_code,
                                "annual_return": metrics.get("annual_return_pct", 0),
                                "max_drawdown": metrics.get("max_drawdown_pct", 0),
                                "sharpe_ratio": metrics.get("sharpe_ratio", 0),
                                "win_rate": metrics.get("win_rate_pct", 0)
                            }
                            performance_data.append(perf_item)
                
                if performance_data:
                    performance_ranking = performance_data
        
        if isinstance(performance_ranking, list) and len(performance_ranking) > 0:
            # 确保数据格式正确
            valid_items = []
            for item in performance_ranking:
                if isinstance(item, dict):
                    valid_items.append(item)
            
            if valid_items:
                ranking_df = pd.DataFrame(valid_items)
                st.dataframe(ranking_df, width='stretch')
            else:
                st.info("暂无有效的性能排名数据")
        else:
            st.info("暂无性能排名数据")
        
        # 显示投资建议
        recommendations = summary.get("recommendations", [])
        
        if not recommendations and "analysis_insights" in summary:
            # 如果没有recommendations，但analysis_insights中有建议
            insights = summary.get("analysis_insights", "")
            if insights:
                st.subheader("💡 分析见解")
                st.write(insights)
        elif recommendations and isinstance(recommendations, list) and len(recommendations) > 0:
            st.subheader("💡 投资建议")
            for rec in recommendations:
                if rec:  # 确保不是空字符串
                    st.write(f"• {rec}")
        elif "key_findings" in summary:
            # 检查是否有其他关键发现
            key_findings = summary.get("key_findings", "")
            if key_findings:
                st.subheader("💡 关键发现")
                st.write(key_findings)
    
    def display_stock_analysis(self, analysis_data):
        """显示个股分析"""
        if not analysis_data or "backtest_results" not in analysis_data:
            st.info("暂无回测结果可显示")
            return
        
        backtest_results = analysis_data["backtest_results"]
        
        if not isinstance(backtest_results, dict):
            st.warning("回测结果格式不正确")
            return
        
        # 只显示第一个股票的分析
        stock_codes = []
        for k, v in backtest_results.items():
            if k != "strategy_comparison" and isinstance(v, dict):
                if "error" not in v or not v["error"]:
                    stock_codes.append(k)
        
        if not stock_codes:
            st.warning("没有可用的回测结果")
            return
        
        stock_code = stock_codes[0]
        stock_data = backtest_results[stock_code]
        
        st.header(f"📈 {stock_code} 详细分析")
        
        # 创建选项卡
        tab1, tab2, tab3, tab4 = st.tabs(["回测结果", "技术指标", "交易详情", "AI分析"])
        
        with tab1:
            self.display_backtest_results(stock_data, stock_code)
        
        with tab2:
            # 尝试显示技术指标
            if "quantitative_analysis" in analysis_data and stock_code in analysis_data["quantitative_analysis"]:
                quant_data = analysis_data["quantitative_analysis"][stock_code]
                self.display_technical_indicators(quant_data)
        
        with tab3:
            self.display_trade_details(stock_data)
        
        with tab4:
            if "llm_reports" in analysis_data and stock_code in analysis_data["llm_reports"]:
                self.display_ai_analysis(analysis_data["llm_reports"][stock_code])
            else:
                st.info("AI分析结果暂不可用")
    
    def display_backtest_results(self, stock_data, stock_code):
        """显示回测结果"""
        st.markdown('<div class="result-section">', unsafe_allow_html=True)
        
        if not isinstance(stock_data, dict) or "performance_metrics" not in stock_data:
            st.info("暂无回测数据")
            return
        
        metrics = stock_data["performance_metrics"]
        detailed_report = stock_data.get("detailed_report", {})
        
        col1, col2 = st.columns(2)
        
        with col1:
            # 关键指标
            st.subheader("📊 关键指标")
            
            # 安全地获取指标值
            def safe_get(metrics_dict, key, default=0):
                try:
                    value = metrics_dict.get(key, default)
                    if value is None:
                        return default
                    return float(value)
                except (ValueError, TypeError):
                    return default
            
            key_metrics = [
                ("总收益率", f"{safe_get(metrics, 'total_return_pct'):.2f}%"),
                ("年化收益率", f"{safe_get(metrics, 'annual_return_pct'):.2f}%"),
                ("最大回撤", f"{safe_get(metrics, 'max_drawdown_pct'):.2f}%"),
                ("夏普比率", f"{safe_get(metrics, 'sharpe_ratio'):.2f}"),
                ("胜率", f"{safe_get(metrics, 'win_rate_pct'):.2f}%"),
                ("盈亏比", f"{safe_get(metrics, 'profit_factor'):.2f}"),
                ("交易次数", int(safe_get(metrics, 'total_trades', 0))),
                ("盈利交易", int(safe_get(metrics, 'winning_trades', 0))),
                ("亏损交易", int(safe_get(metrics, 'losing_trades', 0))),
            ]
            
            for label, value in key_metrics:
                st.metric(label, value)
        
        with col2:
            # 收益曲线
            st.subheader("📈 收益曲线")
            if "equity_curve" in detailed_report and detailed_report["equity_curve"] is not None:
                equity_data = detailed_report["equity_curve"]
                
                # 添加调试信息
                with st.expander("📊 收益曲线数据详情"):
                    st.write(f"数据类型: {type(equity_data)}")
                    if isinstance(equity_data, pd.DataFrame):
                        st.write(f"数据形状: {equity_data.shape}")
                        st.write(f"数据列: {list(equity_data.columns)}")
                        st.dataframe(equity_data.head(10))
                    elif isinstance(equity_data, (list, np.ndarray)):
                        st.write(f"数据长度: {len(equity_data)}")
                        st.write(f"前10个值: {equity_data[:10]}")
                
                fig = self.create_equity_curve_chart(equity_data)
                st.plotly_chart(fig, width='stretch')
            else:
                st.warning("⚠️ 收益曲线数据不可用")
                st.info("可能的原因：")
                st.info("1. 回测过程中没有生成收益曲线数据")
                st.info("2. 数据格式不匹配")
                st.info("3. 回测时间太短，无法生成有效曲线")
        
        st.markdown('</div>', unsafe_allow_html=True)
        
        # 月度收益
        st.subheader("📅 月度收益分析")
        if "monthly_returns" in detailed_report and detailed_report["monthly_returns"] is not None:
            monthly_data = detailed_report["monthly_returns"]
            
            # 添加调试信息
            with st.expander("📊 月度收益数据详情"):
                st.write(f"数据类型: {type(monthly_data)}")
                if isinstance(monthly_data, pd.DataFrame):
                    st.write(f"数据形状: {monthly_data.shape}")
                    st.write(f"数据列: {list(monthly_data.columns)}")
                    st.dataframe(monthly_data.head())
                elif isinstance(monthly_data, (list, np.ndarray)):
                    st.write(f"数据长度: {len(monthly_data)}")
                    st.write(f"前10个值: {monthly_data[:10]}")
            
            fig = self.create_monthly_returns_chart(monthly_data)
            st.plotly_chart(fig, width='stretch')
        else:
            st.warning("⚠️ 月度收益数据不可用")
            st.info("可能的原因：")
            st.info("1. 月度收益数据未计算")
            st.info("2. 回测时间不足一个月")
            st.info("3. 数据格式不匹配")
    
    def display_technical_indicators(self, quant_data):
        """显示技术指标"""
        st.markdown('<div class="result-section">', unsafe_allow_html=True)
        
        if "data" not in quant_data:
            st.info("技术指标数据不可用")
            return
        
        data = quant_data["data"]
        
        col1, col2 = st.columns(2)
        
        with col1:
            # 价格和移动平均线
            st.subheader("价格与移动平均线")
            if all(col in data.columns for col in ['close', 'MA5', 'MA20']):
                fig = self.create_price_ma_chart(data)
                st.plotly_chart(fig, width='stretch')
            else:
                # 尝试查找其他可能的列名
                close_col = None
                ma5_col = None
                ma20_col = None
                
                for col in data.columns:
                    if 'close' in col.lower():
                        close_col = col
                    elif 'ma5' in col.lower():
                        ma5_col = col
                    elif 'ma20' in col.lower():
                        ma20_col = col
                
                if close_col and ma5_col and ma20_col:
                    fig = go.Figure()
                    fig.add_trace(go.Scatter(
                        x=data.index,
                        y=data[close_col],
                        name='收盘价',
                        line=dict(color='black')
                    ))
                    fig.add_trace(go.Scatter(
                        x=data.index,
                        y=data[ma5_col],
                        name='MA5',
                        line=dict(color='blue', dash='dash')
                    ))
                    fig.add_trace(go.Scatter(
                        x=data.index,
                        y=data[ma20_col],
                        name='MA20',
                        line=dict(color='red', dash='dash')
                    ))
                    fig.update_layout(
                        title="价格与移动平均线",
                        xaxis_title="日期",
                        yaxis_title="价格",
                        template="plotly_white",
                        height=400
                    )
                    st.plotly_chart(fig, width='stretch')
                else:
                    st.info("移动平均线数据不可用")
        
        with col2:
            # MACD指标
            st.subheader("MACD指标")
            if all(col in data.columns for col in ['MACD', 'MACD_signal', 'MACD_hist']):
                fig = self.create_macd_chart(data)
                st.plotly_chart(fig, width='stretch')
            else:
                # 尝试查找其他可能的列名
                macd_found = False
                for col in data.columns:
                    if 'macd' in col.lower() and 'signal' not in col.lower() and 'hist' not in col.lower():
                        macd_col = col
                        signal_col = None
                        hist_col = None
                        
                        # 查找信号线和柱状图
                        for c in data.columns:
                            if 'signal' in c.lower() or 'dif' in c.lower():
                                signal_col = c
                            elif 'hist' in c.lower() or 'bar' in c.lower():
                                hist_col = c
                        
                        if macd_col and signal_col:
                            fig = go.Figure()
                            fig.add_trace(go.Scatter(
                                x=data.index,
                                y=data[macd_col],
                                name='MACD',
                                line=dict(color='blue')
                            ))
                            fig.add_trace(go.Scatter(
                                x=data.index,
                                y=data[signal_col],
                                name='信号线',
                                line=dict(color='red')
                            ))
                            
                            if hist_col:
                                colors = ['green' if x >= 0 else 'red' for x in data[hist_col]]
                                fig.add_trace(go.Bar(
                                    x=data.index,
                                    y=data[hist_col],
                                    name='MACD柱',
                                    marker_color=colors
                                ))
                            
                            fig.update_layout(
                                title="MACD指标",
                                xaxis_title="日期",
                                yaxis_title="MACD值",
                                template="plotly_white",
                                height=400
                            )
                            st.plotly_chart(fig, width='stretch')
                            macd_found = True
                            break
                
                if not macd_found:
                    st.info("MACD指标数据不可用")
        
        st.markdown('</div>', unsafe_allow_html=True)
    
    # 在 display_trade_details 方法中，修改显示逻辑：
    def display_trade_details(self, stock_data):
        """显示交易详情"""
        st.markdown('<div class="result-section">', unsafe_allow_html=True)
        
        if "detailed_report" not in stock_data:
            st.info("详细报告数据不可用")
            return
        
        detailed_report = stock_data["detailed_report"]
        
        if "trade_history" not in detailed_report:
            st.info("交易详情不可用")
            st.info("可能的原因：")
            st.info("1. 回测过程中没有产生交易")
            st.info("2. 交易历史数据未生成")
            st.info("3. 数据格式不匹配")
            return
        
        trade_history = detailed_report["trade_history"]
        
        if not trade_history:
            st.info("无交易记录")
            st.info("可能的原因：")
            st.info("1. 策略在整个回测期间没有触发任何交易")
            st.info("2. 买入信号条件未满足")
            st.info("3. 时间范围或参数设置不合理")
            return
        
        # 显示交易表格
        st.subheader("📋 交易记录")
        
        # 检查trade_history的数据类型
        if isinstance(trade_history, list) and len(trade_history) > 0:
            # 转换为DataFrame以便显示
            try:
                trades_df = pd.DataFrame(trade_history)
                
                # 添加调试信息
                with st.expander("📊 交易数据详情"):
                    st.write(f"交易记录数: {len(trade_history)}")
                    st.write(f"数据列: {list(trades_df.columns)}")
                    st.dataframe(trades_df.head())
                
                st.dataframe(trades_df, width='stretch')
                
                # 交易统计
                st.subheader("📊 交易统计")
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    win_trades = len([t for t in trade_history if isinstance(t, dict) and t.get("profit_loss_pct", 0) > 0])
                    total_trades = len(trade_history)
                    win_rate = (win_trades / total_trades * 100) if total_trades > 0 else 0
                    st.metric("胜率", f"{win_rate:.1f}%")
                
                with col2:
                    if win_trades > 0:
                        profits = [t.get("profit_loss_pct", 0) for t in trade_history if isinstance(t, dict) and t.get("profit_loss_pct", 0) > 0]
                        avg_profit = np.mean(profits) if profits else 0
                    else:
                        avg_profit = 0
                    st.metric("平均盈利", f"{avg_profit:.2f}%")
                
                with col3:
                    loss_trades = total_trades - win_trades
                    if loss_trades > 0:
                        losses = [abs(t.get("profit_loss_pct", 0)) for t in trade_history if isinstance(t, dict) and t.get("profit_loss_pct", 0) < 0]
                        avg_loss = np.mean(losses) if losses else 0
                    else:
                        avg_loss = 0
                    st.metric("平均亏损", f"{avg_loss:.2f}%")
            except Exception as e:
                st.error(f"处理交易数据时出错: {e}")
                st.write("原始交易数据:")
                st.write(trade_history[:5])  # 显示前5条交易记录
        else:
            st.info("交易记录格式不正确")
            st.write(f"交易记录类型: {type(trade_history)}")
            st.write(f"交易记录内容: {trade_history}")
        
        st.markdown('</div>', unsafe_allow_html=True)
    
    def display_ai_analysis(self, ai_data):
        """显示AI分析结果"""
        st.markdown('<div class="result-section">', unsafe_allow_html=True)
        
        if "error" in ai_data:
            st.error(f"AI分析错误: {ai_data['error']}")
            return
        
        # AI评分
        col1, col2, col3 = st.columns(3)
        
        with col1:
            if "ai_analysis" in ai_data:
                st.metric("AI分析状态", "已完成")
            else:
                st.metric("AI分析状态", "未完成")
        
        with col2:
            if "key_metrics" in ai_data:
                st.metric("分析指标数", len(ai_data["key_metrics"]))
        
        with col3:
            if "analysis_timestamp" in ai_data:
                st.metric("分析时间", ai_data["analysis_timestamp"].split()[1][:8])
        
        # 详细分析
        st.subheader("🤖 AI分析报告")
        if "ai_analysis" in ai_data and ai_data["ai_analysis"]:
            st.write(ai_data["ai_analysis"])
        else:
            st.info("AI分析内容不可用")
        
        st.markdown('</div>', unsafe_allow_html=True)
    
    def create_equity_curve_chart(self, data):
        """创建收益曲线图"""
        try:
            if not isinstance(data, pd.DataFrame):
                if isinstance(data, (list, np.ndarray)):
                    data = pd.DataFrame(data)
                else:
                    return self._create_empty_chart("收益曲线（数据格式错误）")
            
            fig = go.Figure()
            
            # 查找净值列
            value_column = None
            for col in ['portfolio_value', 'value', '净值', 'equity']:
                if col in data.columns:
                    value_column = col
                    break
            
            if value_column is None and len(data.columns) > 0:
                value_column = data.columns[0]
            
            if value_column:
                x_values = data.index if hasattr(data, 'index') else range(len(data))
                y_values = data[value_column]
                
                fig.add_trace(go.Scatter(
                    x=x_values,
                    y=y_values,
                    name='组合净值',
                    line=dict(color='blue')
                ))
            
            fig.update_layout(
                title="收益曲线",
                xaxis_title="时间",
                yaxis_title="净值",
                template="plotly_white",
                height=400
            )
            return fig
        except Exception as e:
            return self._create_error_chart(f"创建收益曲线时出错: {str(e)}")
    
    def create_monthly_returns_chart(self, data):
        """创建月度收益图表"""
        if not isinstance(data, pd.DataFrame):
            data = pd.DataFrame(data)
        
        fig = go.Figure()
        colors = ['red' if x < 0 else 'green' for x in data['return']]
        fig.add_trace(go.Bar(
            x=data['month'],
            y=data['return'],
            name='月度收益',
            marker_color=colors
        ))
        
        fig.update_layout(
            title="月度收益",
            xaxis_title="月份",
            yaxis_title="收益率 (%)",
            template="plotly_white",
            height=400
        )
        return fig
    
    def create_price_ma_chart(self, data):
        """创建价格和移动平均线图表"""
        fig = go.Figure()
        
        # 价格线
        fig.add_trace(go.Scatter(
            x=data.index,
            y=data['close'],
            name='收盘价',
            line=dict(color='black')
        ))
        
        # 移动平均线
        fig.add_trace(go.Scatter(
            x=data.index,
            y=data['MA5'],
            name='MA5',
            line=dict(color='blue', dash='dash')
        ))
        
        fig.add_trace(go.Scatter(
            x=data.index,
            y=data['MA20'],
            name='MA20',
            line=dict(color='red', dash='dash')
        ))
        
        fig.update_layout(
            title="价格与移动平均线",
            xaxis_title="日期",
            yaxis_title="价格",
            template="plotly_white",
            height=400
        )
        return fig
    
    def create_macd_chart(self, data):
        """创建MACD图表"""
        fig = go.Figure()
        
        fig.add_trace(go.Scatter(
            x=data.index,
            y=data['MACD'],
            name='MACD',
            line=dict(color='blue')
        ))
        
        fig.add_trace(go.Scatter(
            x=data.index,
            y=data['MACD_signal'],
            name='信号线',
            line=dict(color='red')
        ))
        
        # MACD柱状图
        colors = ['green' if x >= 0 else 'red' for x in data['MACD_hist']]
        fig.add_trace(go.Bar(
            x=data.index,
            y=data['MACD_hist'],
            name='MACD柱',
            marker_color=colors
        ))
        
        fig.update_layout(
            title="MACD指标",
            xaxis_title="日期",
            yaxis_title="MACD值",
            template="plotly_white",
            height=400
        )
        return fig
    
    def _create_empty_chart(self, title="暂无数据"):
        """创建空图表"""
        fig = go.Figure()
        fig.add_annotation(
            text=title,
            xref="paper", yref="paper",
            x=0.5, y=0.5,
            showarrow=False,
            font=dict(size=16, color="gray")
        )
        fig.update_layout(
            xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
            yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
            height=400
        )
        return fig
    
    def _create_error_chart(self, error_msg):
        """创建错误图表"""
        fig = go.Figure()
        fig.add_annotation(
            text=f"图表生成失败: {error_msg[:50]}...",
            xref="paper", yref="paper",
            x=0.5, y=0.5,
            showarrow=False,
            font=dict(size=16, color="red")
        )
        fig.update_layout(
            xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
            yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
            height=400
        )
        return fig
    
    def run(self):
        """运行主界面"""
        # 显示页头
        self.display_header()
        
        # 设置侧边栏并获取配置
        config = self.setup_sidebar()
        
        # 如果点击了重置按钮
        if config["reset_clicked"]:
            st.session_state.clear()
            st.rerun()
        
        # 如果点击了分析按钮，执行分析
        if config["analyze_clicked"]:
            with st.spinner("🔍 正在执行量化分析，这可能需要几分钟..."):
                try:
                    # 执行分析
                    results = asyncio.run(self.perform_real_analysis(config))
                    self.analysis_results = results
                    
                    # 将结果保存到session state以便下次使用
                    st.session_state.analysis_results = results
                    
                except Exception as e:
                    st.error(f"执行分析时出错: {e}")
                    self.analysis_results = {"error": str(e)}
            
            # 重新运行以显示结果
            st.rerun()
        
        # 从session state恢复分析结果
        if 'analysis_results' in st.session_state and not self.analysis_results:
            self.analysis_results = st.session_state.analysis_results
        
        # 显示概览信息
        self.display_overview(self.analysis_results)
        
        # 显示详细分析结果
        if self.analysis_results and "error" not in self.analysis_results:
            self.display_stock_analysis(self.analysis_results)
    
    async def perform_real_analysis(self, config):
        """执行真实的后端分析"""
        if not self.backend_available or not self.quant_system:
            st.error("后端分析系统不可用，使用模拟数据")
            return self.perform_mock_analysis(config)
        
        try:
            # 显示进度指示器
            progress_bar = st.progress(0)
            status_text = st.empty()
            
            # 步骤1: 获取股票数据
            status_text.text("📊 步骤1/5: 正在获取股票数据...")
            progress_bar.progress(20)
            
            # 步骤2-5: 执行完整分析
            status_text.text("🔍 步骤2-5/5: 正在执行完整量化分析...")
            
            try:
                # 添加安全包装，防止除以零错误
                results = await self._safe_quant_analysis(config)
                progress_bar.progress(100)
                status_text.text("✅ 分析完成！")
                return results
                
            except ZeroDivisionError as e:
                error_msg = f"计算过程中出现除以零错误: {str(e)}"
                st.error(f"⚠️ {error_msg}")
                return {
                    "error": error_msg,
                    "summary_report": {
                        "report_generated_at": datetime.now().isoformat(),
                        "performance_ranking": [],
                        "recommendations": ["分析过程中出现除以零错误，请调整参数或时间范围"]
                    }
                }
            except Exception as e:
                error_msg = f"分析过程中出现错误: {str(e)}"
                st.error(f"❌ {error_msg}")
                return {"error": error_msg}
                
        except Exception as e:
            error_msg = f"执行分析时出错: {str(e)}"
            st.error(f"❌ {error_msg}")
            return {"error": error_msg}
    
    async def _safe_quant_analysis(self, config):
        """安全的量化分析，处理可能的除以零错误"""
        try:
            return await self.quant_system.run_complete_analysis(
                stock_codes=config["stock_codes"],
                start_date=config["start_date"],
                end_date=config["end_date"],
                strategy_config=config["strategy_config"],
                use_llm=config["use_llm"]
            )
        except ZeroDivisionError as e:
            # 重新抛出，让上层处理
            raise
        except Exception as e:
            # 其他异常也重新抛出
            raise
    
    def perform_mock_analysis(self, config):
        """执行模拟分析（用于测试）"""
        import random
        
        # 生成模拟数据
        mock_results = {
            "summary_report": {
                "report_generated_at": datetime.now().isoformat(),
                "analysis_summary": {
                    "best_performer": {
                        "stock": config["stock_codes"][0] if config["stock_codes"] else "600519",
                        "annual_return": 12.5,
                        "sharpe_ratio": 1.8
                    },
                    "worst_performer": {
                        "stock": config["stock_codes"][0] if config["stock_codes"] else "600519",
                        "annual_return": 8.3,
                        "max_drawdown": 15.2
                    },
                    "average_performance": {
                        "avg_return": 10.5,
                        "avg_sharpe": 1.2
                    }
                },
                "performance_ranking": [
                    {
                        "stock_code": code,
                        "annual_return": round(random.uniform(5, 20), 2),
                        "max_drawdown": round(random.uniform(5, 25), 2),
                        "sharpe_ratio": round(random.uniform(0.5, 2.5), 2),
                        "win_rate": round(random.uniform(40, 70), 2)
                    }
                    for code in config["stock_codes"][:3]  # 只显示前3个
                ],
                "recommendations": [
                    "市场环境判断: 震荡市",
                    f"平均年化收益率: 10.5%",
                    f"平均夏普比率: 1.2",
                    "💡 推荐关注: 600519 (年化收益12.5%, 夏普比率1.8)",
                    "✅ 策略表现良好，可以考虑实盘验证"
                ]
            }
        }
        
        return mock_results

# 运行应用
if __name__ == "__main__":
    dashboard = QuantAnalysisDashboard()
    dashboard.run()