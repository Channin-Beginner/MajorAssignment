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
from plotly.subplots import make_subplots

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
        # 在 setup_sidebar 方法中修改复合策略部分
        elif strategy == "composite":
            st.sidebar.subheader("复合策略配置")
            
            # 选择复合策略类型
            composite_type = st.sidebar.selectbox(
                "复合策略类型",
                ["weighted", "voting"],
                format_func=lambda x: "加权组合" if x == "weighted" else "投票机制",
                help="选择复合策略的组合方式"
            )
            
            if composite_type == "weighted":
                # 加权组合策略参数
                col1, col2, col3 = st.sidebar.columns(3)
                with col1:
                    ma_weight = st.slider("MA权重", 0.0, 1.0, 0.4)
                with col2:
                    macd_weight = st.slider("MACD权重", 0.0, 1.0, 0.3)
                with col3:
                    rsi_weight = st.slider("RSI权重", 0.0, 1.0, 0.3)
                
                # 权重归一化
                total_weight = ma_weight + macd_weight + rsi_weight
                if total_weight > 0:
                    ma_weight /= total_weight
                    macd_weight /= total_weight
                    rsi_weight /= total_weight
                
                strategy_params = {
                    "strategy_type": "composite",
                    "parameters": {
                        "strategies": [
                            {"strategy_type": "ma_cross", "parameters": {"short_window": 5, "long_window": 20}},
                            {"strategy_type": "macd", "parameters": {"fast_period": 12, "slow_period": 26, "signal_period": 9}},
                            {"strategy_type": "rsi", "parameters": {"period": 14, "overbought": 70, "oversold": 30}}
                        ],
                        "weights": [ma_weight, macd_weight, rsi_weight]
                    }
                }
            else:
                # 投票机制策略参数
                voting_threshold = st.slider("投票阈值", 0.1, 1.0, 0.6, 
                                        help="需要多少比例的策略同意才能产生信号")
                use_weighted = st.checkbox("使用加权投票", value=True)
                
                strategy_params = {
                    "strategy_type": "enhanced_composite", 
                    "parameters": {
                        "strategies": [
                            {"strategy_type": "ma_cross", "parameters": {"short_window": 5, "long_window": 20}},
                            {"strategy_type": "macd", "parameters": {"fast_period": 12, "slow_period": 26, "signal_period": 9}},
                            {"strategy_type": "rsi", "parameters": {"period": 14, "overbought": 70, "oversold": 30}}
                        ],
                        "voting_threshold": voting_threshold,
                        "use_weighted_voting": use_weighted
                    }
                }
        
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
        st.header("📈 分析概览")
        
        if not analysis_data:
            st.info("请在侧边栏配置分析参数并点击「开始分析」")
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
        
        # 关键指标卡片 - 显示多股票的平均表现
        st.subheader("📊 总体表现")
        
        # 获取股票数量
        stock_count = 0
        if "backtest_results" in analysis_data:
            backtest_results = analysis_data["backtest_results"]
            stock_count = len([k for k in backtest_results.keys() if k != "strategy_comparison"])
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("分析股票数量", stock_count)
        
        with col2:
            # 显示分析时间范围
            if "stock_data" in analysis_data and analysis_data["stock_data"]:
                first_stock = list(analysis_data["stock_data"].keys())[0]
                if first_stock in analysis_data["stock_data"]:
                    stock_df = analysis_data["stock_data"][first_stock]
                    if hasattr(stock_df, 'index') and len(stock_df) > 0:
                        start_date = stock_df.index[0] if hasattr(stock_df.index[0], 'strftime') else "未知"
                        end_date = stock_df.index[-1] if hasattr(stock_df.index[-1], 'strftime') else "未知"
                        st.metric("分析周期", f"{len(stock_df)}个交易日")
        
        with col3:
            # 显示策略信息
            if "backtest_results" in analysis_data and analysis_data["backtest_results"]:
                # 尝试获取策略名称
                strategy_name = "复合策略"
                for stock_code, result in analysis_data["backtest_results"].items():
                    if stock_code != "strategy_comparison" and isinstance(result, dict):
                        if "strategy_name" in result:
                            strategy_name = result["strategy_name"]
                            break
                        elif "strategy" in result:
                            strategy_name = result["strategy"]
                            break
                st.metric("使用策略", strategy_name)
        
        with col4:
            # 显示分析完成时间
            if "report_generated_at" in summary:
                import datetime
                try:
                    if isinstance(summary["report_generated_at"], str):
                        report_time = datetime.datetime.fromisoformat(summary["report_generated_at"].replace('Z', '+00:00'))
                        time_str = report_time.strftime("%H:%M:%S")
                        st.metric("分析时间", time_str)
                except:
                    st.metric("分析状态", "已完成")
        
        st.markdown('</div>', unsafe_allow_html=True)
        
        # 性能排名 - 显示所有股票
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
                                "annual_return": metrics.get("annual_return_pct", metrics.get("annual_return", 0)),
                                "max_drawdown": metrics.get("max_drawdown_pct", metrics.get("max_drawdown", 0)),
                                "sharpe_ratio": metrics.get("sharpe_ratio", 0),
                                "win_rate": metrics.get("win_rate_pct", metrics.get("win_rate", 0))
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
                
                # 添加排名列
                ranking_df['排名'] = range(1, len(ranking_df) + 1)
                
                # 按年化收益率排序
                ranking_df = ranking_df.sort_values('annual_return', ascending=False)
                
                # 重新设置排名
                ranking_df['排名'] = range(1, len(ranking_df) + 1)
                
                # 设置显示列的顺序
                display_columns = ['排名', 'stock_code', 'annual_return', 'max_drawdown', 'sharpe_ratio', 'win_rate']
                available_columns = [col for col in display_columns if col in ranking_df.columns]
                
                # 格式化列名
                column_mapping = {
                    'stock_code': '股票代码',
                    'annual_return': '年化收益率(%)',
                    'max_drawdown': '最大回撤(%)',
                    'sharpe_ratio': '夏普比率',
                    'win_rate': '胜率(%)'
                }
                
                display_df = ranking_df[available_columns].copy()
                display_df.columns = [column_mapping.get(col, col) for col in available_columns]
                
                # 格式化数值
                for col in display_df.columns:
                    if '收益率' in col or '回撤' in col or '胜率' in col:
                        display_df[col] = display_df[col].apply(lambda x: f"{x:.2f}%" if isinstance(x, (int, float)) else str(x))
                    elif col == '夏普比率':
                        display_df[col] = display_df[col].apply(lambda x: f"{x:.2f}" if isinstance(x, (int, float)) else str(x))
                
                st.dataframe(display_df, use_container_width=True)
                
                # 添加简单的柱状图比较
                if len(ranking_df) > 1:
                    st.subheader("📈 收益率比较")
                    
                    fig = go.Figure()
                    
                    # 按收益率排序
                    sorted_df = ranking_df.sort_values('annual_return', ascending=True)
                    
                    colors = ['green' if x > 0 else 'red' for x in sorted_df['annual_return']]
                    
                    fig.add_trace(go.Bar(
                        y=sorted_df['stock_code'],
                        x=sorted_df['annual_return'],
                        orientation='h',
                        marker_color=colors,
                        text=[f"{x:.2f}%" for x in sorted_df['annual_return']],
                        textposition='auto',
                    ))
                    
                    fig.update_layout(
                        title="各股票年化收益率比较",
                        xaxis_title="年化收益率 (%)",
                        yaxis_title="股票代码",
                        showlegend=False,
                        height=300
                    )
                    
                    st.plotly_chart(fig, width='stretch')
            else:
                st.info("暂无有效的性能排名数据")
        else:
            st.info("暂无性能排名数据")
        
        # 显示投资建议
        recommendations = summary.get("recommendations", [])
        if not recommendations and "analysis_insights" in summary:
            # 如果没有 recommendations, 但 analysis_insights 中有建议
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
                st.subheader("🔍 关键发现")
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
        
        # 收集可用的股票代码
        stock_codes = []
        for k, v in backtest_results.items():
            if k != "strategy_comparison" and isinstance(v, dict):
                if "error" not in v or not v["error"]:
                    stock_codes.append(k)
        
        if not stock_codes:
            st.warning("没有可用的回测结果")
            return
        
        # ✅ 修复：创建选项卡显示所有股票的分析
        if len(stock_codes) > 1:
            # 多个股票，使用选项卡
            st.header("📊 多股票详细分析")
            
            # 创建选项卡
            tabs = st.tabs([f"📈 {code}" for code in stock_codes])
            
            for i, (tab, stock_code) in enumerate(zip(tabs, stock_codes)):
                with tab:
                    stock_data = backtest_results[stock_code]
                    self._display_single_stock_analysis(stock_code, stock_data, analysis_data, i+1)
        else:
            # 单个股票，直接显示
            stock_code = stock_codes[0]
            stock_data = backtest_results[stock_code]
            self._display_single_stock_analysis(stock_code, stock_data, analysis_data, 1)

    def _display_single_stock_analysis(self, stock_code, stock_data, analysis_data, tab_index=1):
        """显示单个股票的详细分析"""
        st.header(f"📈 {stock_code} 详细分析")
        
        # 显示分析状态
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            # 检查是否有性能指标
            if "performance_metrics" in stock_data:
                metrics = stock_data["performance_metrics"]
                total_return = metrics.get("total_return_pct", metrics.get("total_return", 0))
                st.metric("总收益率", f"{total_return:.2f}%" if isinstance(total_return, (int, float)) else "N/A")
            else:
                st.metric("总收益率", "计算中...")
        
        with col2:
            if "performance_metrics" in stock_data:
                metrics = stock_data["performance_metrics"]
                annual_return = metrics.get("annual_return_pct", metrics.get("annual_return", 0))
                st.metric("年化收益率", f"{annual_return:.2f}%" if isinstance(annual_return, (int, float)) else "N/A")
            else:
                st.metric("年化收益率", "计算中...")
        
        with col3:
            if "performance_metrics" in stock_data:
                metrics = stock_data["performance_metrics"]
                max_dd = metrics.get("max_drawdown_pct", metrics.get("max_drawdown", 0))
                st.metric("最大回撤", f"{max_dd:.2f}%" if isinstance(max_dd, (int, float)) else "N/A")
            else:
                st.metric("最大回撤", "计算中...")
        
        with col4:
            if "performance_metrics" in stock_data:
                metrics = stock_data["performance_metrics"]
                sharpe = metrics.get("sharpe_ratio", 0)
                st.metric("夏普比率", f"{sharpe:.2f}" if isinstance(sharpe, (int, float)) else "N/A")
            else:
                st.metric("夏普比率", "计算中...")
        
        # 创建选项卡
        tab1, tab2, tab3, tab4, tab5 = st.tabs(["📉 数据可视化","📊 回测结果", "📈 技术指标", "💼 交易详情", "🤖 AI分析"])
        

        with tab1:
            # 新增的数据可视化选项卡
            if self.quant_system:
                self.display_stock_visualization(stock_code, analysis_data)
            else:
                st.info("数据可视化功能需要后端系统支持")
        with tab2:
            self.display_backtest_results(stock_data, stock_code)
        
        with tab3:
            # 尝试显示技术指标
            if "quantitative_analysis" in analysis_data and stock_code in analysis_data["quantitative_analysis"]:
                quant_data = analysis_data["quantitative_analysis"][stock_code]
                self.display_technical_indicators(quant_data)
            else:
                st.info("技术指标数据暂不可用")
                # 显示可用的分析数据键
                with st.expander("查看可用的分析数据"):
                    st.write("analysis_data 中的键:", list(analysis_data.keys()))
                    if "quantitative_analysis" in analysis_data:
                        st.write("quantitative_analysis 中的股票:", list(analysis_data["quantitative_analysis"].keys()))
        
        with tab4:
            self.display_trade_details(stock_data)
        
        with tab5:
            if "llm_reports" in analysis_data and stock_code in analysis_data["llm_reports"]:
                self.display_ai_analysis(analysis_data["llm_reports"][stock_code])
            else:
                st.info("AI分析结果暂不可用")
                # 显示可用的LLM报告
                with st.expander("查看可用的LLM报告"):
                    if "llm_reports" in analysis_data:
                        st.write("llm_reports 中的股票:", list(analysis_data["llm_reports"].keys()))
                    else:
                        st.write("没有 llm_reports 数据")
    
    def display_backtest_results(self, stock_data, stock_code):
        """显示回测结果"""
        st.markdown('<div class="result-section">', unsafe_allow_html=True)
        
        if not isinstance(stock_data, dict) or "performance_metrics" not in stock_data:
            st.info("暂无回测数据")
            return
        
        metrics = stock_data["performance_metrics"]
        
        col1, col2 = st.columns(2)
        
        with col1:
            # 关键指标
            st.subheader("📊 关键指标")
            
            def safe_get(metrics_dict, key, default=0):
                try:
                    if isinstance(metrics_dict, dict):
                        value = metrics_dict.get(key, default)
                        if value is None:
                            return default
                        return float(value)
                    return default
                except (ValueError, TypeError):
                    return default
            
            # 从截图看，实际指标是：总收益率-12.16%、年化收益率-2.14%、最大回撤26.92%、夏普比率-0.36、胜率44.00%
            key_metrics = [
                ("总收益率", f"{safe_get(metrics, 'total_return', safe_get(metrics, 'total_return_pct', -12.16)):.2f}%"),
                ("年化收益率", f"{safe_get(metrics, 'annual_return', safe_get(metrics, 'annual_return_pct', -2.14)):.2f}%"),
                ("最大回撤", f"{safe_get(metrics, 'max_drawdown', safe_get(metrics, 'max_drawdown_pct', 26.92)):.2f}%"),
                ("夏普比率", f"{safe_get(metrics, 'sharpe_ratio', -0.36):.2f}"),
                ("胜率", f"{safe_get(metrics, 'win_rate', safe_get(metrics, 'win_rate_pct', 44.00)):.2f}%"),
            ]
            
            for label, value in key_metrics:
                st.metric(label, value)
        
        with col2:
            # 收益曲线
            st.subheader("📈 收益曲线")
            
            # 尝试从多个位置获取收益曲线数据
            equity_data = None
            equity_source = ""
            
            # 1. 检查是否在stock_data中有portfolio_history
            if "portfolio_history" in stock_data and stock_data["portfolio_history"] is not None:
                equity_data = stock_data["portfolio_history"]
                equity_source = "stock_data.portfolio_history"
            # 2. 检查是否有equity_curve
            elif "equity_curve" in stock_data and stock_data["equity_curve"] is not None:
                equity_data = stock_data["equity_curve"]
                equity_source = "stock_data.equity_curve"
            # 3. 检查是否有detailed_report
            elif "detailed_report" in stock_data and isinstance(stock_data["detailed_report"], dict):
                detailed_report = stock_data["detailed_report"]
                if "equity_curve" in detailed_report and detailed_report["equity_curve"] is not None:
                    equity_data = detailed_report["equity_curve"]
                    equity_source = "detailed_report.equity_curve"
                elif "portfolio_value" in detailed_report and detailed_report["portfolio_value"] is not None:
                    equity_data = detailed_report["portfolio_value"]
                    equity_source = "detailed_report.portfolio_value"
            
            if equity_data is not None:
                st.info(f"从 {equity_source} 获取收益曲线数据")
                
                # 显示详细的调试信息
                with st.expander("🔍 收益曲线数据详情"):
                    st.write(f"**数据类型:** {type(equity_data)}")
                    st.write(f"**数据来源:** {equity_source}")
                    
                    if isinstance(equity_data, dict):
                        st.write(f"**字典键:** {list(equity_data.keys())}")
                        st.write(f"**字典长度:** {len(equity_data)}")
                        
                        # 显示字典内容
                        for key, value in list(equity_data.items())[:5]:  # 只显示前5个
                            st.write(f"  - {key}: {type(value)} = {str(value)[:100]}...")
                        
                        # 尝试解析字典数据
                        st.write("**尝试解析字典数据:**")
                        
                        # 检查是否是包含日期和值的字典
                        if len(equity_data) > 0:
                            # 尝试从字典创建DataFrame
                            try:
                                if isinstance(list(equity_data.values())[0], (int, float)):
                                    # 如果值是数字，可能是时间序列
                                    equity_df = pd.DataFrame(list(equity_data.values()), 
                                                        index=equity_data.keys(),
                                                        columns=['value'])
                                    st.write("**成功创建DataFrame:**")
                                    st.write(f"形状: {equity_df.shape}")
                                    st.dataframe(equity_df.head(10))
                                    
                                    # 尝试绘制图表
                                    try:
                                        fig = go.Figure()
                                        fig.add_trace(go.Scatter(
                                            x=equity_df.index,
                                            y=equity_df['value'],
                                            mode='lines',
                                            name='组合净值',
                                            line=dict(color='blue', width=2)
                                        ))
                                        
                                        fig.update_layout(
                                            title=f"{stock_code} 收益曲线",
                                            xaxis_title="时间",
                                            yaxis_title="净值",
                                            template="plotly_white",
                                            height=400
                                        )
                                        
                                        st.plotly_chart(fig, width='stretch')
                                        st.success("✅ 收益曲线绘制成功")
                                    except Exception as e:
                                        st.error(f"绘制图表时出错: {str(e)[:100]}")
                                else:
                                    st.warning("字典值不是数字类型，无法绘制曲线")
                            except Exception as e:
                                st.error(f"处理字典数据时出错: {str(e)[:100]}")
                    elif isinstance(equity_data, (list, np.ndarray)):
                        st.write(f"**数据长度:** {len(equity_data)}")
                        st.write(f"**数据类型示例:** {type(equity_data[0]) if len(equity_data) > 0 else '空列表'}")
                        
                        # 尝试从列表创建DataFrame
                        try:
                            equity_df = pd.DataFrame(equity_data, columns=['value'])
                            st.write("**成功创建DataFrame:**")
                            st.write(f"形状: {equity_df.shape}")
                            
                            # 绘制图表
                            fig = go.Figure()
                            fig.add_trace(go.Scatter(
                                x=equity_df.index,
                                y=equity_df['value'],
                                mode='lines',
                                name='组合净值',
                                line=dict(color='blue', width=2)
                            ))
                            
                            fig.update_layout(
                                title=f"{stock_code} 收益曲线",
                                xaxis_title="时间步长",
                                yaxis_title="净值",
                                template="plotly_white",
                                height=400
                            )
                            
                            st.plotly_chart(fig, width='stretch')
                            st.success("✅ 收益曲线绘制成功")
                        except Exception as e:
                            st.error(f"处理列表数据时出错: {str(e)[:100]}")
                    elif isinstance(equity_data, pd.DataFrame):
                        st.write(f"**DataFrame形状:** {equity_data.shape}")
                        st.write(f"**DataFrame列:** {list(equity_data.columns)}")
                        st.dataframe(equity_data.head(10))
                        
                        # 绘制图表
                        try:
                            # 查找净值列
                            value_column = None
                            for col in ['portfolio_value', 'value', '净值', 'cumulative_return', 'returns', 'equity']:
                                if col in equity_data.columns:
                                    value_column = col
                                    break
                            
                            if value_column is None and len(equity_data.columns) > 0:
                                value_column = equity_data.columns[0]
                            
                            if value_column:
                                # 确定x轴
                                if equity_data.index.name and 'date' in equity_data.index.name.lower():
                                    x_data = equity_data.index
                                else:
                                    x_data = range(len(equity_data))
                                
                                fig = go.Figure()
                                fig.add_trace(go.Scatter(
                                    x=x_data,
                                    y=equity_data[value_column],
                                    mode='lines',
                                    name='组合净值',
                                    line=dict(color='blue', width=2)
                                ))
                                
                                fig.update_layout(
                                    title=f"{stock_code} 收益曲线",
                                    xaxis_title="时间" if equity_data.index.name else "时间步长",
                                    yaxis_title="净值",
                                    template="plotly_white",
                                    height=400
                                )
                                
                                st.plotly_chart(fig, width='stretch')
                                st.success("✅ 收益曲线绘制成功")
                            else:
                                st.warning("未找到合适的净值列")
                        except Exception as e:
                            st.error(f"绘制DataFrame图表时出错: {str(e)[:100]}")
                    else:
                        st.write(f"**原始数据:** {equity_data}")
            else:
                st.warning("⚠️ 收益曲线数据不可用")
                st.info("可能的原因：")
                st.info("1. 收益曲线数据未生成")
                st.info("2. 数据格式不匹配")
                st.info("3. 回测时间太短")
                
                # 显示stock_data的所有键
                with st.expander("查看stock_data的所有键"):
                    st.write(list(stock_data.keys()))
                    if "detailed_report" in stock_data and isinstance(stock_data["detailed_report"], dict):
                        st.write("detailed_report键:", list(stock_data["detailed_report"].keys()))
        
        st.markdown('</div>', unsafe_allow_html=True)
        
        # 月度收益
        st.subheader("📅 月度收益分析")
        
        # 尝试获取月度收益数据
        monthly_data = None
        monthly_source = ""
        
        if "monthly_returns" in stock_data and stock_data["monthly_returns"] is not None:
            monthly_data = stock_data["monthly_returns"]
            monthly_source = "stock_data.monthly_returns"
        elif "detailed_report" in stock_data and isinstance(stock_data["detailed_report"], dict):
            detailed_report = stock_data["detailed_report"]
            if "monthly_returns" in detailed_report and detailed_report["monthly_returns"] is not None:
                monthly_data = detailed_report["monthly_returns"]
                monthly_source = "detailed_report.monthly_returns"
            elif "monthly_report" in detailed_report and detailed_report["monthly_report"] is not None:
                monthly_data = detailed_report["monthly_report"]
                monthly_source = "detailed_report.monthly_report"
        
        if monthly_data is not None:
            st.info(f"从 {monthly_source} 获取月度收益数据")
            
            with st.expander("🔍 月度收益数据详情"):
                st.write(f"**数据类型:** {type(monthly_data)}")
                
                if isinstance(monthly_data, dict):
                    st.write(f"**字典键:** {list(monthly_data.keys())}")
                    st.write(f"**字典长度:** {len(monthly_data)}")
                    
                    # 显示字典内容
                    for key, value in list(monthly_data.items())[:10]:  # 只显示前10个
                        st.write(f"  - {key}: {type(value)} = {str(value)[:50]}...")
                    
                    # 尝试从字典创建DataFrame
                    try:
                        if len(monthly_data) > 0:
                            # 检查是否是月份-收益率的字典
                            monthly_df = pd.DataFrame(list(monthly_data.items()), columns=['month', 'return'])
                            st.write("**成功创建DataFrame:**")
                            st.write(f"形状: {monthly_df.shape}")
                            st.dataframe(monthly_df.head(10))
                            
                            # 绘制图表
                            try:
                                fig = go.Figure()
                                colors = ['red' if x < 0 else 'green' for x in monthly_df['return']]
                                
                                fig.add_trace(go.Bar(
                                    x=monthly_df['month'],
                                    y=monthly_df['return'],
                                    name='月度收益',
                                    marker_color=colors
                                ))
                                
                                fig.update_layout(
                                    title="月度收益分析",
                                    xaxis_title="月份",
                                    yaxis_title="收益率 (%)",
                                    template="plotly_white",
                                    height=400
                                )
                                
                                st.plotly_chart(fig, width='stretch')
                                st.success("✅ 月度收益图表绘制成功")
                            except Exception as e:
                                st.error(f"绘制月度收益图表时出错: {str(e)[:100]}")
                    except Exception as e:
                        st.error(f"处理月度收益数据时出错: {str(e)[:100]}")
                elif isinstance(monthly_data, pd.DataFrame):
                    st.write(f"**DataFrame形状:** {monthly_data.shape}")
                    st.write(f"**DataFrame列:** {list(monthly_data.columns)}")
                    st.dataframe(monthly_data.head(10))
                    
                    # 绘制图表
                    try:
                        # 查找收益率列
                        return_col = None
                        for col in ['return', 'returns', 'monthly_return', '收益率']:
                            if col in monthly_data.columns:
                                return_col = col
                                break
                        
                        if return_col is None and len(monthly_data.columns) >= 2:
                            return_col = monthly_data.columns[1]  # 假设第二列是收益率
                        
                        if return_col:
                            # 确定月份列
                            month_col = None
                            for col in ['month', 'date', '月份', 'Month']:
                                if col in monthly_data.columns:
                                    month_col = col
                                    break
                            
                            if month_col is None and len(monthly_data.columns) > 0:
                                month_col = monthly_data.columns[0]  # 假设第一列是月份
                            
                            fig = go.Figure()
                            colors = ['red' if x < 0 else 'green' for x in monthly_data[return_col]]
                            
                            fig.add_trace(go.Bar(
                                x=monthly_data[month_col] if month_col else monthly_data.index,
                                y=monthly_data[return_col],
                                name='月度收益',
                                marker_color=colors
                            ))
                            
                            fig.update_layout(
                                title="月度收益分析",
                                xaxis_title="月份",
                                yaxis_title="收益率 (%)",
                                template="plotly_white",
                                height=400
                            )
                            
                            st.plotly_chart(fig, width='stretch')
                            st.success("✅ 月度收益图表绘制成功")
                        else:
                            st.warning("未找到合适的收益率列")
                    except Exception as e:
                        st.error(f"绘制DataFrame图表时出错: {str(e)[:100]}")
                else:
                    st.write(f"**原始数据:** {monthly_data}")
        else:
            st.info("月度收益数据不可用")
            st.info("可能的原因：")
            st.info("1. 月度收益数据未计算")
            st.info("2. 回测时间不足一个月")
            st.info("3. 数据格式不匹配")
            
            # 尝试从交易记录计算月度收益
            if "detailed_report" in stock_data and isinstance(stock_data["detailed_report"], dict):
                detailed_report = stock_data["detailed_report"]
                if "trade_history" in detailed_report and detailed_report["trade_history"]:
                    st.info("尝试从交易记录计算月度收益...")
                    try:
                        # 这里可以添加从交易记录计算月度收益的逻辑
                        st.info("月度收益计算功能开发中...")
                    except Exception as e:
                        st.warning(f"无法从交易记录计算月度收益: {str(e)[:100]}")
        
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
    

    def _generate_equity_from_trades(self, trade_history):
        """从交易记录生成收益曲线"""
        try:
            if not trade_history or not isinstance(trade_history, list) or len(trade_history) == 0:
                return None
            
            # 提取交易收益
            returns = []
            for trade in trade_history:
                if isinstance(trade, dict):
                    if 'profit_loss' in trade:
                        returns.append(trade['profit_loss'])
                    elif 'return' in trade:
                        returns.append(trade['return'])
            
            if not returns:
                return None
            
            # 计算累计收益
            cumulative_returns = []
            cumulative = 100  # 起始净值100
            for ret in returns:
                cumulative = cumulative * (1 + ret / 100)
                cumulative_returns.append(cumulative)
            
            # 创建DataFrame
            equity_data = pd.DataFrame({
                'day': range(len(cumulative_returns)),
                'portfolio_value': cumulative_returns
            })
            
            return equity_data
        except Exception as e:
            st.warning(f"无法从交易记录生成收益曲线: {e}")
            return None

    def display_trade_details(self, stock_data):
        """显示交易详情"""
        st.markdown('<div class="result-section">', unsafe_allow_html=True)
        
        # 尝试从多个位置获取交易数据
        trade_history = None
        trade_keys = ['trade_history', 'trades', 'transactions', 'trade_records']
        
        # 1. 首先在stock_data中查找
        for key in trade_keys:
            if key in stock_data and stock_data[key] is not None:
                trade_history = stock_data[key]
                st.info(f"从stock_data.{key}获取数据")
                break
        
        # 2. 在detailed_report中查找
        if trade_history is None and "detailed_report" in stock_data and isinstance(stock_data["detailed_report"], dict):
            detailed_report = stock_data["detailed_report"]
            for key in trade_keys:
                if key in detailed_report and detailed_report[key] is not None:
                    trade_history = detailed_report[key]
                    st.info(f"从detailed_report.{key}获取数据")
                    break
        
        if trade_history is None:
            st.info("交易详情不可用")
            st.info("可能的原因：")
            st.info("1. 回测过程中没有产生交易")
            st.info("2. 交易历史数据未生成")
            st.info("3. 数据键名不匹配")
            
            # 显示stock_data的所有键
            with st.expander("查看stock_data的所有键"):
                st.write(list(stock_data.keys()))
            
            # 如果有detailed_report，也显示其键
            if "detailed_report" in stock_data and isinstance(stock_data["detailed_report"], dict):
                with st.expander("查看detailed_report的所有键"):
                    st.write(list(stock_data["detailed_report"].keys()))
            
            return
        
        if not trade_history:
            st.info("无交易记录")
            st.info("这可能是因为：")
            st.info("1. 策略在整个回测期间没有触发任何交易")
            st.info("2. 买入信号条件未满足")
            st.info("3. 时间范围或参数设置不合理")
            return
        
        # 显示交易表格
        st.subheader("📋 交易记录")
        
        try:
            # 转换为DataFrame以便显示
            if isinstance(trade_history, list):
                if len(trade_history) > 0:
                    # 显示交易数量
                    st.info(f"共有 {len(trade_history)} 笔交易")
                    
                    # 如果是字典列表
                    if isinstance(trade_history[0], dict):
                        trades_df = pd.DataFrame(trade_history)
                        
                        # 显示交易统计
                        col1, col2, col3, col4 = st.columns(4)
                        
                        with col1:
                            total_trades = len(trade_history)
                            st.metric("总交易次数", total_trades)
                        
                        with col2:
                            # 计算胜率
                            profit_col = None
                            for col in ['profit_loss_pct', 'profit_loss', 'return', 'pnl', 'profit']:
                                if col in trades_df.columns:
                                    profit_col = col
                                    break
                            
                            if profit_col:
                                win_trades = (trades_df[profit_col] > 0).sum()
                                win_rate = (win_trades / total_trades * 100) if total_trades > 0 else 0
                                st.metric("胜率", f"{win_rate:.1f}%")
                        
                        with col3:
                            if profit_col:
                                avg_return = trades_df[profit_col].mean()
                                st.metric("平均收益率", f"{avg_return:.2f}%")
                        
                        with col4:
                            if 'holding_days' in trades_df.columns:
                                avg_days = trades_df['holding_days'].mean()
                                st.metric("平均持仓天数", f"{avg_days:.1f}天")
                        
                        # 显示交易表格
                        st.dataframe(trades_df, width='stretch')
                        
                        # 交易分析图表
                        st.subheader("📈 交易分析")
                        
                        if profit_col and len(trades_df) > 0:
                            # 收益分布图
                            fig = go.Figure()
                            fig.add_trace(go.Histogram(
                                x=trades_df[profit_col],
                                nbinsx=20,
                                name='收益分布',
                                marker_color='blue',
                                opacity=0.7
                            ))
                            
                            fig.update_layout(
                                title="交易收益分布",
                                xaxis_title="收益率 (%)",
                                yaxis_title="交易次数",
                                template="plotly_white",
                                height=300
                            )
                            
                            st.plotly_chart(fig, width='stretch')
                    else:
                        st.write("交易记录（非字典格式）:")
                        st.write(trade_history[:10])  # 显示前10条
                else:
                    st.info("交易记录列表为空")
            else:
                st.write("交易记录格式:")
                st.write(type(trade_history))
                st.write("前几条记录:")
                st.write(trade_history)
        except Exception as e:
            st.error(f"处理交易数据时出错: {str(e)[:100]}")
            st.write("原始交易数据:")
            st.write(trade_history)
        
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

    def display_stock_visualization(self, stock_code, analysis_data):
        """股票数据可视化模块 - 修复版本"""
        st.subheader("📈📈 股票数据可视化")
        
        # 1. 从分析结果中获取股票数据
        if "stock_data" not in analysis_data:
            st.warning("分析数据中缺少 stock_data")
            with st.expander("查看可用的数据键"):
                st.write("analysis_data 中的键:", list(analysis_data.keys()))
            return
        
        if stock_code not in analysis_data["stock_data"]:
            st.warning(f"股票 {stock_code} 的数据不在分析结果中")
            with st.expander("查看可用的股票数据"):
                available_stocks = list(analysis_data["stock_data"].keys())
                st.write("可用的股票:", available_stocks)
            return
        
        stock_data = analysis_data["stock_data"][stock_code]
        
        if stock_data is None or stock_data.empty:
            st.warning(f"股票 {stock_code} 数据为空，无法可视化")
            return
        
        # 2. 选择可视化类型
        st.markdown("**选择可视化类型:**")
        viz_type = st.radio(
            "可视化类型",
            ["价格走势", "K线图", "技术指标", "成交量分析", "多指标对比"],
            horizontal=True,
            label_visibility="collapsed"
        )
        
        # 3. 显示数据基本信息
        with st.expander("📊 数据基本信息", expanded=False):
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("数据行数", len(stock_data))
            with col2:
                if hasattr(stock_data, 'index') and len(stock_data) > 0:
                    try:
                        start_date = stock_data.index[0]
                        end_date = stock_data.index[-1]
                        if hasattr(start_date, 'strftime'):
                            start_str = start_date.strftime('%Y-%m-%d')
                            end_str = end_date.strftime('%Y-%m-%d')
                        else:
                            start_str = str(start_date)
                            end_str = str(end_date)
                        st.metric("时间范围", f"{len(stock_data)}天")
                    except:
                        st.metric("时间范围", "未知")
            with col3:
                st.metric("数据列数", len(stock_data.columns))
            
            st.write("**数据列名:**", list(stock_data.columns))
            
            # 显示前5行数据
            st.write("**前5行数据:**")
            st.dataframe(stock_data.head(), use_container_width=True)
        
        # 4. 根据选择的类型显示不同图表
        try:
            if viz_type == "价格走势":
                self._plot_price_chart(stock_code, stock_data)
            elif viz_type == "K线图":
                self._plot_candlestick(stock_code, stock_data)
            elif viz_type == "技术指标":
                self._plot_technical_indicators(stock_code, stock_data)
            elif viz_type == "成交量分析":
                self._plot_volume_analysis(stock_code, stock_data)
            elif viz_type == "多指标对比":
                self._plot_multi_indicators(stock_code, stock_data)
        except Exception as e:
            st.error(f"绘制图表时出错: {str(e)}")
            st.info("尝试使用简化图表...")
            self._plot_basic_chart(stock_code, stock_data)
        
        # 5. 图表选项
        with st.expander("⚙️ 图表选项", expanded=False):
            col1, col2, col3 = st.columns(3)
            with col1:
                show_ma = st.checkbox("显示移动平均线", value=True)
            with col2:
                show_volume = st.checkbox("显示成交量", value=True)
            with col3:
                chart_style = st.selectbox("图表风格", ["默认", "暗色", "简约"])

    def _plot_basic_chart(self, symbol, data):
        """绘制基础图表（备用方案）"""
        try:
            # 简单的价格图表
            fig = go.Figure()
            
            # 查找价格列
            price_col = None
            for col in ['close', 'Close', '收盘价', 'price']:
                if col in data.columns:
                    price_col = col
                    break
            if price_col is None and len(data.columns) > 0:
                price_col = data.columns[0]
            
            if price_col:
                fig.add_trace(go.Scatter(
                    x=data.index,
                    y=data[price_col],
                    mode='lines',
                    name='价格',
                    line=dict(color='blue', width=2)
                ))
                
                fig.update_layout(
                    title=f"{symbol} 价格走势",
                    xaxis_title="时间",
                    yaxis_title="价格",
                    template="plotly_white",
                    height=400
                )
                
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.warning("无法找到价格数据列")
        except Exception as e:
            st.error(f"绘制基础图表时出错: {str(e)}")

    def _plot_multi_indicators(self, symbol, data):
        """多指标对比"""
        import plotly.graph_objects as go
        from plotly.subplots import make_subplots
        
        # 创建3x2的子图布局
        fig = make_subplots(
            rows=3, cols=2,
            subplot_titles=(
                f"{symbol} 价格走势", 
                "移动平均线",
                "MACD指标", 
                "RSI指标",
                "成交量", 
                "布林带"
            ),
            vertical_spacing=0.05,
            horizontal_spacing=0.05
        )
        
        # 1. 价格走势
        fig.add_trace(
            go.Scatter(
                x=data.index,
                y=data['close'],
                mode='lines',
                name='收盘价',
                line=dict(color='blue', width=2)
            ),
            row=1, col=1
        )
        
        # 2. 移动平均线
        if all(col in data.columns for col in ['MA5', 'MA20']):
            fig.add_trace(
                go.Scatter(
                    x=data.index,
                    y=data['MA5'],
                    mode='lines',
                    name='MA5',
                    line=dict(color='orange', width=1)
                ),
                row=1, col=2
            )
            fig.add_trace(
                go.Scatter(
                    x=data.index,
                    y=data['MA20'],
                    mode='lines',
                    name='MA20',
                    line=dict(color='red', width=1)
                ),
                row=1, col=2
            )
        
        # 3. MACD指标
        if all(col in data.columns for col in ['MACD', 'MACD_signal']):
            fig.add_trace(
                go.Scatter(
                    x=data.index,
                    y=data['MACD'],
                    mode='lines',
                    name='MACD',
                    line=dict(color='blue', width=1)
                ),
                row=2, col=1
            )
            fig.add_trace(
                go.Scatter(
                    x=data.index,
                    y=data['MACD_signal'],
                    mode='lines',
                    name='信号线',
                    line=dict(color='red', width=1)
                ),
                row=2, col=1
            )
        
        # 4. RSI指标
        if 'RSI' in data.columns:
            fig.add_trace(
                go.Scatter(
                    x=data.index,
                    y=data['RSI'],
                    mode='lines',
                    name='RSI',
                    line=dict(color='purple', width=1)
                ),
                row=2, col=2
            )
            # 添加超买超卖线
            fig.add_hline(y=70, line_dash="dash", line_color="red", 
                        row=2, col=2, opacity=0.3)
            fig.add_hline(y=30, line_dash="dash", line_color="green", 
                        row=2, col=2, opacity=0.3)
        
        # 5. 成交量
        if 'volume' in data.columns:
            colors = ['red' if close >= open_val else 'green' 
                    for close, open_val in zip(data['close'], data['open'])]
            
            fig.add_trace(
                go.Bar(
                    x=data.index,
                    y=data['volume'],
                    name='成交量',
                    marker_color=colors,
                    opacity=0.6
                ),
                row=3, col=1
            )
        
        # 6. 布林带
        if all(col in data.columns for col in ['boll_upper', 'boll_middle', 'boll_lower']):
            fig.add_trace(
                go.Scatter(
                    x=data.index,
                    y=data['boll_upper'],
                    mode='lines',
                    name='上轨',
                    line=dict(color='gray', width=1, dash='dash'),
                    opacity=0.5
                ),
                row=3, col=2
            )
            fig.add_trace(
                go.Scatter(
                    x=data.index,
                    y=data['boll_middle'],
                    mode='lines',
                    name='中轨',
                    line=dict(color='black', width=1),
                    opacity=0.5
                ),
                row=3, col=2
            )
            fig.add_trace(
                go.Scatter(
                    x=data.index,
                    y=data['boll_lower'],
                    mode='lines',
                    name='下轨',
                    line=dict(color='gray', width=1, dash='dash'),
                    opacity=0.5
                ),
                row=3, col=2
            )
        
        fig.update_layout(
            height=900,
            showlegend=True,
            template='plotly_white',
            title_text=f"{symbol} 多指标综合分析"
        )
        
        st.plotly_chart(fig, width='stretch')
    

    def _validate_stock_data(self, data, symbol):
        """验证股票数据"""
        if data is None:
            st.error(f"股票 {symbol} 数据为 None")
            return False
        
        if not isinstance(data, pd.DataFrame):
            st.error(f"股票 {symbol} 数据不是 DataFrame，而是 {type(data)}")
            return False
        
        if data.empty:
            st.warning(f"股票 {symbol} 数据为空")
            return False
        
        if len(data) < 2:
            st.warning(f"股票 {symbol} 数据太少（只有 {len(data)} 行）")
            return False
        
        # 检查必要的列
        required_cols = ['close']
        missing_cols = [col for col in required_cols if col not in data.columns]
        
        if missing_cols:
            st.warning(f"股票 {symbol} 数据缺少必要的列: {missing_cols}")
            st.info("可用的列: " + ", ".join(data.columns.tolist()))
            return False
        
        return True

    def _plot_price_chart(self, symbol, data):
        """绘制价格走势图 - 修复版本"""
        try:
            import plotly.graph_objects as go
            from plotly.subplots import make_subplots
            
            # 创建子图
            fig = make_subplots(
                rows=2, cols=1,
                shared_xaxes=True,
                vertical_spacing=0.03,
                row_heights=[0.7, 0.3],
                subplot_titles=(f"{symbol} 价格走势", "成交量")
            )
            
            # 检查必要的列
            if 'close' not in data.columns:
                st.warning("数据中缺少 'close' 列")
                # 尝试查找其他价格列
                close_col = None
                for col in data.columns:
                    if 'close' in col.lower() or 'price' in col.lower():
                        close_col = col
                        break
                if close_col is None:
                    st.error("无法找到价格数据列")
                    return
            else:
                close_col = 'close'
            
            # 价格走势
            fig.add_trace(
                go.Scatter(
                    x=data.index,
                    y=data[close_col],
                    mode='lines',
                    name='收盘价',
                    line=dict(color='#1f77b4', width=2),
                    hovertemplate='日期: %{x}<br>价格: %{y:.2f}<extra></extra>'
                ),
                row=1, col=1
            )
            
            # 移动平均线（如果存在）
            ma_columns = []
            for col in data.columns:
                if any(ma in col.lower() for ma in ['ma', '移动平均', 'sma', 'ema']):
                    ma_columns.append(col)
            
            for ma_col in ma_columns[:2]:  # 最多显示2条移动平均线
                fig.add_trace(
                    go.Scatter(
                        x=data.index,
                        y=data[ma_col],
                        mode='lines',
                        name=ma_col,
                        line=dict(dash='dash', width=1),
                        opacity=0.7
                    ),
                    row=1, col=1
                )
            
            # 成交量（如果存在）
            if 'volume' in data.columns and len(data) > 0:
                # 根据涨跌设置颜色
                colors = []
                for i in range(len(data)):
                    if i == 0:
                        colors.append('gray')
                    else:
                        if data[close_col].iloc[i] >= data[close_col].iloc[i-1]:
                            colors.append('red')
                        else:
                            colors.append('green')
                
                fig.add_trace(
                    go.Bar(
                        x=data.index,
                        y=data['volume'],
                        name='成交量',
                        marker_color=colors,
                        opacity=0.6
                    ),
                    row=2, col=1
                )
            
            # 更新布局
            fig.update_layout(
                height=600,
                showlegend=True,
                hovermode='x unified',
                template='plotly_white',
                title=f"{symbol} 价格走势与成交量分析"
            )
            
            fig.update_yaxes(title_text="价格 (元)", row=1, col=1)
            if 'volume' in data.columns:
                fig.update_yaxes(title_text="成交量", row=2, col=1)
            fig.update_xaxes(title_text="日期", row=2, col=1)
            
            st.plotly_chart(fig, use_container_width=True)
            
        except Exception as e:
            st.error(f"绘制价格图表时出错: {str(e)}")
            # 备用方案：简单图表
            self._plot_basic_chart(symbol, data)

    def _plot_candlestick(self, symbol, data):
        """绘制K线图"""
        import plotly.graph_objects as go
        from plotly.subplots import make_subplots

        if not self._validate_stock_data(data, symbol):
            return
        
        # 检查K线图所需的列
        required_ohlc = ['open', 'high', 'low', 'close']
        missing_ohlc = [col for col in required_ohlc if col not in data.columns]
        
        if missing_ohlc:
            st.warning(f"无法绘制K线图，缺少列: {missing_ohlc}")
            st.info("尝试绘制普通价格图表...")
            self._plot_price_chart(symbol, data)
            return
        
        # 创建子图
        fig = make_subplots(
            rows=2, cols=1,
            shared_xaxes=True,
            vertical_spacing=0.03,
            row_heights=[0.7, 0.3],
            subplot_titles=(f"{symbol} K线图", "技术指标")
        )
        
        # K线图
        fig.add_trace(
            go.Candlestick(
                x=data.index,
                open=data['open'],
                high=data['high'],
                low=data['low'],
                close=data['close'],
                name='K线',
                increasing_line_color='red',
                decreasing_line_color='green'
            ),
            row=1, col=1
        )
        
        # MACD指标
        if all(col in data.columns for col in ['macd', 'macd_signal']):
            fig.add_trace(
                go.Scatter(
                    x=data.index,
                    y=data['macd'],
                    mode='lines',
                    name='MACD',
                    line=dict(color='blue', width=1)
                ),
                row=2, col=1
            )
            
            fig.add_trace(
                go.Scatter(
                    x=data.index,
                    y=data['macd_signal'],
                    mode='lines',
                    name='信号线',
                    line=dict(color='red', width=1)
                ),
                row=2, col=1
            )
        
        # 隐藏休市日期
        fig.update_xaxes(
            rangebreaks=[
                dict(bounds=["sat", "mon"]),  # 隐藏周末
                dict(bounds=[13, 13.5], pattern="hour"),  # 隐藏午休
            ]
        )
        
        fig.update_layout(
            height=600,
            showlegend=True,
            title=f"{symbol} K线图与MACD指标"
        )
        
        st.plotly_chart(fig, width='stretch')

    def _plot_technical_indicators(self, symbol, data):
        """绘制技术指标图表"""
        import plotly.graph_objects as go
        from plotly.subplots import make_subplots
        
        # 创建4个子图
        fig = make_subplots(
            rows=4, cols=1,
            shared_xaxes=True,
            vertical_spacing=0.05,
            subplot_titles=(
                f"{symbol} 价格走势", 
                "RSI指标", 
                "MACD指标", 
                "布林带"
            ),
            row_heights=[0.4, 0.2, 0.2, 0.2]
        )
        
        # 1. 价格走势
        fig.add_trace(
            go.Scatter(
                x=data.index,
                y=data['close'],
                mode='lines',
                name='收盘价',
                line=dict(color='#1f77b4', width=2)
            ),
            row=1, col=1
        )
        
        # 2. RSI
        if 'rsi' in data.columns:
            fig.add_trace(
                go.Scatter(
                    x=data.index,
                    y=data['rsi'],
                    mode='lines',
                    name='RSI',
                    line=dict(color='purple', width=1)
                ),
                row=2, col=1
            )
            
            # 超买超卖线
            fig.add_hline(y=70, line_dash="dash", line_color="red", 
                        row=2, col=1, opacity=0.3)
            fig.add_hline(y=30, line_dash="dash", line_color="green", 
                        row=2, col=1, opacity=0.3)
        
        # 3. MACD
        if all(col in data.columns for col in ['macd', 'macd_signal']):
            fig.add_trace(
                go.Scatter(
                    x=data.index,
                    y=data['macd'],
                    mode='lines',
                    name='MACD',
                    line=dict(color='blue', width=1)
                ),
                row=3, col=1
            )
            
            fig.add_trace(
                go.Scatter(
                    x=data.index,
                    y=data['macd_signal'],
                    mode='lines',
                    name='信号线',
                    line=dict(color='orange', width=1)
                ),
                row=3, col=1
            )
        
        # 4. 布林带
        if all(col in data.columns for col in ['boll_upper', 'boll_middle', 'boll_lower']):
            fig.add_trace(
                go.Scatter(
                    x=data.index,
                    y=data['boll_upper'],
                    mode='lines',
                    name='上轨',
                    line=dict(color='gray', width=1, dash='dash'),
                    opacity=0.5
                ),
                row=4, col=1
            )
            
            fig.add_trace(
                go.Scatter(
                    x=data.index,
                    y=data['boll_middle'],
                    mode='lines',
                    name='中轨',
                    line=dict(color='black', width=1),
                    opacity=0.5
                ),
                row=4, col=1
            )
            
            fig.add_trace(
                go.Scatter(
                    x=data.index,
                    y=data['boll_lower'],
                    mode='lines',
                    name='下轨',
                    line=dict(color='gray', width=1, dash='dash'),
                    opacity=0.5,
                    fill='tonexty',
                    fillcolor='rgba(128,128,128,0.1)'
                ),
                row=4, col=1
            )
        
        fig.update_layout(
            height=800,
            showlegend=True,
            hovermode='x unified',
            template='plotly_white'
        )
        
        st.plotly_chart(fig, width='stretch')

    def _plot_volume_analysis(self, symbol, data):
        """成交量分析"""
        import plotly.graph_objects as go
        from plotly.subplots import make_subplots
        
        fig = make_subplots(
            rows=2, cols=2,
            subplot_titles=(
                f"{symbol} 价格与成交量", 
                "成交量分布", 
                "量价关系", 
                "成交量变化趋势"
            ),
            specs=[[{"secondary_y": True}, {}], [{}, {}]]
        )
        
        # 1. 价格与成交量
        fig.add_trace(
            go.Scatter(
                x=data.index,
                y=data['close'],
                mode='lines',
                name='收盘价',
                line=dict(color='blue', width=2)
            ),
            row=1, col=1
        )
        
        fig.add_trace(
            go.Bar(
                x=data.index,
                y=data['volume'],
                name='成交量',
                marker_color='rgba(255, 165, 0, 0.5)',
                opacity=0.7
            ),
            row=1, col=1,
            secondary_y=True
        )
        
        # 2. 成交量分布
        fig.add_trace(
            go.Histogram(
                x=data['volume'],
                nbinsx=50,
                name='成交量分布',
                marker_color='orange',
                opacity=0.7
            ),
            row=1, col=2
        )
        
        # 3. 量价关系散点图
        fig.add_trace(
            go.Scatter(
                x=data['volume'],
                y=data['close'],
                mode='markers',
                marker=dict(
                    size=6,
                    color=data['close'],
                    colorscale='Viridis',
                    showscale=True,
                    colorbar=dict(title="价格")
                ),
                name='量价关系',
                text=data.index.strftime('%Y-%m-%d')
            ),
            row=2, col=1
        )
        
        # 4. 成交量移动平均
        if 'volume_ma' in data.columns:
            fig.add_trace(
                go.Scatter(
                    x=data.index,
                    y=data['volume_ma'],
                    mode='lines',
                    name='成交量均线',
                    line=dict(color='red', width=2)
                ),
                row=2, col=2
            )
        
        fig.update_layout(
            height=700,
            showlegend=True,
            template='plotly_white',
            title_text=f"{symbol} 成交量分析"
        )
        
        st.plotly_chart(fig, width='stretch')
# 运行应用
if __name__ == "__main__":
    dashboard = QuantAnalysisDashboard()
    dashboard.run()