# SuYuan/app.py
# SuYuan/app.py
from pathlib import Path
import streamlit as st
import asyncio
import pandas as pd
from datetime import datetime
from typing import Dict, Any, List
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from dotenv import load_dotenv
import os
import sys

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
    
    # 调试：打印关键环境变量
    print(f"SERPER_API_KEY 是否存在: {'SERPER_API_KEY' in os.environ}")
    print(f"ARK_API_KEY 是否存在: {'ARK_API_KEY' in os.environ}")
    
    # 打印所有以API或KEY结尾的环境变量
    print("\n🔑 环境变量状态:")
    for key, value in os.environ.items():
        if key.endswith(('API', 'KEY')):
            masked_value = value[:10] + "..." + value[-5:] if len(value) > 20 else "***已设置***"
            print(f"  {key}: {masked_value}")
    
else:
    print("⚠️ 警告: 未找到.env文件，尝试从系统环境变量加载")

# 添加项目根目录到系统路径
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

# -------------------------- 第二步：现在导入自定义模块 --------------------------
try:
    from SuYuanCopy.config import Config
    from SuYuanCopy.agents.news_tracer import NewsTracingAgent
    from SuYuanCopy.utils.ranking import NewsRanker
    from loguru import logger
    print("✅ 自定义模块导入成功")
except ImportError as e:
    print(f"❌ 模块导入失败: {e}")
    st.error(f"模块导入失败: {e}")
    st.stop()

# -------------------------- 修改验证函数 --------------------------
def validate_env_variables() -> bool:
    """验证必要的环境变量是否存在 - 宽松验证"""
    required_vars = ['SERPER_API_KEY']
    missing_vars = []
    
    for var in required_vars:
        if not os.getenv(var):
            missing_vars.append(var)
    
    if missing_vars:
        error_msg = f"缺少必要的环境变量: {', '.join(missing_vars)}"
        print(f"❌ {error_msg}")
        
        # 打印当前可用的环境变量（仅调试用）
        print("当前可用的环境变量:")
        for key, value in os.environ.items():
            if 'API' in key or 'KEY' in key:
                print(f"  {key}: {'***已设置***' if value else '空'}")
        
        return False
    
    print("✅ 必要的环境变量已设置")
    return True

def validate_ark_config() -> bool:
    """验证豆包模型配置"""
    ark_api_key = os.getenv("ARK_API_KEY")
    ark_base_url = os.getenv("ARK_BASE_URL")
    
    if not ark_api_key:
        print("⚠️ 警告: ARK_API_KEY 未设置，豆包模型将无法使用")
        return False
    
    print(f"✅ 豆包模型配置:")
    print(f"  - API密钥: {'***已设置***' if ark_api_key else '未设置'}")
    print(f"  - 基础URL: {ark_base_url or '使用默认值'}")
    print(f"  - 模型: {os.getenv('ARK_MODEL', 'doubao-seed-1-6-flash-250715')}")
    
    return True

# -------------------------- 修改 NewsTracingApp 类 --------------------------
class NewsTracingApp:
    """新闻溯源Streamlit应用 - 修复版本"""
    
    def __init__(self):
        self.agent = None
        self.initialize_session_state()

    def initialize_session_state(self):
        """初始化会话状态"""
        if 'agent' not in st.session_state:
            try:
                st.session_state.agent = NewsTracingAgent()
                print("✅ NewsTracingAgent 初始化成功")
            except Exception as e:
                print(f"❌ NewsTracingAgent 初始化失败: {e}")
                st.error(f"智能体初始化失败: {e}")
                st.session_state.agent = None
        
        if 'search_history' not in st.session_state:
            st.session_state.search_history = []
        if 'current_results' not in st.session_state:
            st.session_state.current_results = None
        if 'is_loading' not in st.session_state:
            st.session_state.is_loading = False
        if 'current_query' not in st.session_state:
            st.session_state.current_query = "蔡徐坤为什么被叫做鸡哥"
        if 'run_history_search' not in st.session_state:
            st.session_state.run_history_search = False
            
        self.agent = st.session_state.agent
    
    def setup_sidebar(self):
        """设置侧边栏"""
        with st.sidebar:
            st.title("⚙️ 系统设置")
            
            # 显示环境状态
            st.subheader("🔧 系统状态")
            env_status = st.empty()
            
            # 检查环境变量
            if validate_env_variables():
                env_status.success("✅ 基础配置正常")
            else:
                env_status.error("❌ 缺少必要配置")
            
            if validate_ark_config():
                st.success("✅ 豆包模型配置正常")
            else:
                st.warning("⚠️ 豆包模型配置不完整")
            
            # 搜索参数设置
            st.subheader("搜索参数")
            max_results = st.slider("最大结果数", 5, 20, 15)
            max_depth = st.slider("最大溯源深度", 1, 5, 3)
            
            # 模型信息
            st.subheader("模型信息")
            st.info(f"当前模型: Doubao-Seed-1.6")
            st.write(f"模型名称: {os.getenv('ARK_MODEL')}")
            
            # 搜索历史
            st.subheader("📚 搜索历史")
            if st.session_state.search_history:
                for i, history in enumerate(st.session_state.search_history[-5:]):
                    col1, col2 = st.columns([3, 1])
                    with col1:
                        st.text(f"{i+1}. {history['query'][:30]}...")
                    with col2:
                        if st.button("🔍", key=f"history_btn_{i}"):
                            st.session_state.current_query = history['query']
                            st.session_state.run_history_search = True
                            st.session_state.current_results = history.get('results')
                            st.rerun()
            else:
                st.info("暂无搜索历史")
            
            # 系统信息
            st.subheader("ℹ️ 系统信息")
            st.write(f"版本: 1.0.0")
            st.write(f"最后更新: 2024-12-24")
            
            return {
                "max_results": max_results,
                "max_depth": max_depth,
                "model": "doubao-seed-1-6"
            }
    
    def display_news_panel(self, news_data: List[Dict[str, Any]]):
        """显示新闻面板"""
        st.header("📰 相关新闻")
        
        if not news_data:
            st.warning("未找到相关新闻")
            return
        
        # 创建新闻数据框
        news_df = self._prepare_news_dataframe(news_data)
        
        # 显示统计信息
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("新闻总数", len(news_data))
        with col2:
            avg_score = news_df['重要性'].mean() if not news_df.empty else 0
            st.metric("平均重要性", f"{avg_score:.2f}")
        with col3:
            sources_count = news_df['来源'].nunique() if not news_df.empty else 0
            st.metric("来源数量", sources_count)
        
        # 显示新闻表格
        st.dataframe(
            news_df,
            use_container_width=True,
            hide_index=True,
            column_config={
                "标题": st.column_config.TextColumn(width="large"),
                "来源": st.column_config.TextColumn(width="small"),
                "重要性": st.column_config.ProgressColumn(
                    width="small", format="%.2f", min_value=0, max_value=1
                ),
                "摘要": st.column_config.TextColumn(width="large"),
                "链接": st.column_config.LinkColumn(width="small")
            }
        )
    
    def _prepare_news_dataframe(self, news_data: List[Dict[str, Any]]) -> pd.DataFrame:
        """准备新闻数据框"""
        df_data = []
        for news in news_data:
            df_data.append({
                "标题": news.get("title", "无标题"),
                "来源": news.get("source", "未知来源"),
                "重要性": news.get("importance_score", 0),
                "摘要": news.get("snippet", "无摘要"),
                "链接": news.get("link", "#"),
                "日期": news.get("date", "未知日期")
            })
        
        return pd.DataFrame(df_data)
    
    def display_causal_analysis(self, analysis_result: Dict[str, Any]):
        """显示因果分析结果"""
        st.header("🔗 因果分析")
        
        if not analysis_result.get("success", False):
            st.error("因果分析失败")
            if "error" in analysis_result:
                st.error(f"错误信息: {analysis_result['error']}")
            return
        
        analysis_content = analysis_result.get("analysis", "")
        
        # 显示分析结果
        with st.expander("📊 详细分析结果", expanded=True):
            st.markdown(analysis_content)
        
        # 显示分析统计
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("分析深度", analysis_result.get("depth", 0))
        with col2:
            st.metric("涉及新闻", analysis_result.get("news_count", 0))
        with col3:
            success_rate = "100%" if analysis_result.get("success") else "0%"
            st.metric("分析成功率", success_rate)

    async def run_search(self, query: str, settings: Dict[str, Any]):
        """执行搜索操作"""
        try:
            st.session_state.is_loading = True
            
            if not self.agent:
                st.error("智能体未初始化，无法执行搜索")
                return None
            
            # 更新agent配置
            self.agent.max_depth = settings["max_depth"]
            
            # 执行溯源
            with st.spinner("🔍 正在搜索和分析新闻..."):
                results = await self.agent.trace_news(query)
            
            # 保存结果和历史
            st.session_state.current_results = results
            st.session_state.search_history.append({
                "query": query,
                "timestamp": datetime.now(),
                "results": results
            })
            
            return results
            
        except Exception as e:
            logger.error(f"搜索失败: {e}")
            st.error(f"搜索过程中出现错误: {str(e)}")
            return None
        finally:
            st.session_state.is_loading = False
    
    def main_interface(self):
        """主界面"""
        # 页面配置
        st.set_page_config(
            page_title="新闻溯源与因果分析系统",
            page_icon="🔍",
            layout="wide",
            initial_sidebar_state="expanded"
        )
        
        # 标题和描述
        st.title("🔍 新闻溯源与因果分析系统（豆包模型）")
        st.markdown("""
        > 基于豆包大语言模型的智能新闻溯源系统，能够自动检索相关新闻、分析因果关系，并提供多层次的溯源结果。
        """)
        
        # 检查环境和Agent
        col1, col2 = st.columns(2)
        with col1:
            if validate_env_variables():
                st.success("✅ 系统环境配置正常")
            else:
                st.error("❌ 缺少必要的环境变量")
                st.info("💡 请检查.env文件中是否包含SERPER_API_KEY")
        
        with col2:
            if self.agent:
                st.success("✅ 智能体初始化成功")
            else:
                st.error("❌ 智能体初始化失败")
                return
        
        # 获取侧边栏设置
        settings = self.setup_sidebar()
        
        # 搜索输入框
        col1, col2 = st.columns([3, 1])
        with col1:
            query = st.text_input(
                "🔍 输入要搜索的新闻话题",
                value=st.session_state.current_query,  # 使用session state中的当前查询
                placeholder="例如：蔡徐坤为什么被叫做鸡哥"
            )
        with col2:
            st.write("")  # 垂直间距
            search_clicked = st.button("开始溯源", type="primary", use_container_width=True)
        
        # 检查是否需要执行历史搜索
        should_search = False
        
        if search_clicked and query:
            st.session_state.current_query = query
            should_search = True
        elif st.session_state.run_history_search:
            should_search = True
            st.session_state.run_history_search = False
            # 历史搜索时，使用保存的结果
            if st.session_state.current_results:
                # 如果已经有结果，直接显示
                should_search = False
        
        # 执行搜索
        if should_search and not st.session_state.is_loading:
            # 异步执行搜索
            try:
                with st.spinner("🔍 正在搜索和分析新闻..."):
                    results = asyncio.run(self.run_search(st.session_state.current_query, settings))
                    
                    if results and results.get("success"):
                        st.success("✅ 搜索完成！")
                    elif results and "error" in results:
                        st.error(f"搜索失败: {results.get('error')}")
                    else:
                        st.warning("搜索完成但未获得有效结果")
            except Exception as e:
                st.error(f"执行搜索时发生错误: {str(e)}")
        
        # 显示结果
        if st.session_state.current_results and not st.session_state.is_loading:
            results = st.session_state.current_results
            
            # 显示主要结果区域
            tab1, tab2, tab3 = st.tabs(["📰 新闻列表", "🔗 因果分析", "📊 数据统计"])
            
            with tab1:
                news_data = results.get("ranked_news", [])
                self.display_news_panel(news_data)
            
            with tab2:
                analysis_result = results.get("causal_analysis", {})
                self.display_causal_analysis(analysis_result)
            
            with tab3:
                self.display_statistics(results)
        
        # 加载状态显示
        elif st.session_state.is_loading:
            self.display_loading_state()
    
    def display_loading_state(self):
        """显示加载状态"""
        st.header("⏳ 正在分析中...")
        
        # 进度条
        progress_bar = st.progress(0)
        
        # 模拟进度更新
        for i in range(100):
            # 这里可以添加实际的进度更新逻辑
            progress_bar.progress(i + 1)
        
        # 加载动画
        with st.expander("查看详细进度", expanded=True):
            st.write("🔍 搜索相关新闻...")
            st.write("📊 分析新闻重要性...")
            st.write("🔗 构建因果关系...")
            st.write("📈 生成分析报告...")
    
    def display_statistics(self, results: Dict[str, Any]):
        """显示统计数据"""
        st.header("📈 数据统计")
        
        # 基础统计
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            news_count = len(results.get("ranked_news", []))
            st.metric("总新闻数", news_count)
        
        with col2:
            depth = results.get("depth", 0)
            st.metric("溯源深度", depth)
        
        with col3:
            success = results.get("success", False)
            status = "成功" if success else "失败"
            st.metric("分析状态", status)
        
        with col4:
            timestamp = results.get("timestamp", 0)
            if timestamp:
                st.metric("处理时间", f"{timestamp:.2f}秒")
        
        # 详细统计信息
        if results.get("causal_analysis", {}).get("success"):
            analysis_text = results["causal_analysis"].get("analysis", "")
            self._display_text_analysis(analysis_text)
    
    def _display_text_analysis(self, analysis_text: str):
        """显示文本分析统计"""
        # 简单的文本分析
        word_count = len(analysis_text.split())
        sentence_count = analysis_text.count('。') + analysis_text.count('！') + analysis_text.count('？')
        paragraph_count = analysis_text.count('\n\n') + 1
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("分析字数", word_count)
        with col2:
            st.metric("句子数量", sentence_count)
        with col3:
            st.metric("段落数量", paragraph_count)
        
        # 关键词提取（简单实现）
        keywords = self._extract_keywords(analysis_text)
        if keywords:
            st.write("**关键词:**", ", ".join(keywords[:10]))
    
    def _extract_keywords(self, text: str) -> List[str]:
        """简单的关键词提取"""
        # 这里实现一个简单的关键词提取逻辑
        import re
        from collections import Counter
        
        # 移除标点符号
        text = re.sub(r'[^\w\s]', '', text)
        
        # 分词
        words = text.split()
        
        # 过滤停用词
        stopwords = {'的', '了', '是', '在', '和', '有', '为', '就', '都', '也', '很', '与', '但', '而', '或'}
        filtered_words = [word for word in words if word not in stopwords and len(word) > 1]
        
        # 统计词频
        word_counts = Counter(filtered_words)
        
        return [word for word, count in word_counts.most_common(5)]

def main():
    """主函数"""
    try:
        # 验证环境变量
        env_ok = validate_env_variables()
        model_ok = validate_ark_config()
        
        if not env_ok:
            st.warning("⚠️ 系统配置不完整，某些功能可能受限")
        
        # 创建应用实例
        app = NewsTracingApp()
        app.main_interface()
        
    except Exception as e:
        st.error(f"系统启动时发生未知错误: {str(e)}")
        import traceback
        with st.expander("查看详细错误信息"):
            st.code(traceback.format_exc())

if __name__ == "__main__":
    # 配置日志
    import logging
    logging.basicConfig(level=logging.INFO)
    
    main()