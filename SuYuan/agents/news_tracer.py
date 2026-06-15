# SuYuanCopy/agents/news_tracer.py
import asyncio
from typing import Dict, Any, List, Optional
from loguru import logger
import time

# 新增导入
from SuYuanCopy.agents.web_crawler import NewsWebCrawler
from SuYuanCopy.tools.google_search import GoogleSearchTool
from SuYuanCopy.agents.causal_analyzer import CausalAnalyzer
from SuYuanCopy.utils.ranking import NewsRanker
from SuYuanCopy.tools.data_processor import DataProcessor
from SuYuanCopy.config import Config

class NewsTracingAgent:
    """新闻溯源智能体 - 集成Google搜索和爬虫"""
    
    def __init__(self, max_depth: int = 3):
        print("🔧 开始初始化NewsTracingAgent...")
        
        # 初始化组件
        self.search_tool = GoogleSearchTool(query="")
        self.crawler = NewsWebCrawler()  # 新增爬虫工具
        self.data_processor = DataProcessor()
        self.ranker = NewsRanker()
        self.causal_analyzer = CausalAnalyzer()
        
        # 配置参数
        self.max_depth = max_depth
        self.max_google_results = 10
        self.max_crawler_results = 5
        self.min_crawl_quality = 0.6
        
        print("✅ NewsTracingAgent 初始化完成，所有组件就绪")
    
    async def _crawl_news_from_urls(self, news_data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """从新闻URL爬取详细信息"""
        try:
            if not news_data:
                return []
            
            # 提取要爬取的URL（质量较高的新闻）
            urls_to_crawl = []
            for news in news_data[:self.max_crawler_results]:  # 只爬取前几条
                url = news.get('link')
                if url and self._is_crawlable_url(url):
                    urls_to_crawl.append(url)
            
            if not urls_to_crawl:
                return []
            
            logger.info(f"🕷️ 开始爬取 {len(urls_to_crawl)} 个新闻页面")
            
            # 并发爬取
            crawled_news = await self.crawler.crawl_news_urls(urls_to_crawl)
            
            # 将爬取结果与原始新闻数据合并
            enhanced_news = self._enhance_with_crawled_data(news_data, crawled_news)
            
            logger.info(f"✅ 爬取完成，增强 {len(crawled_news)} 条新闻")
            return enhanced_news
            
        except Exception as e:
            logger.error(f"❌ 爬取新闻失败: {e}")
            return news_data  # 返回原始数据
    
    def _enhance_with_crawled_data(self, original_news: List[Dict[str, Any]], 
                                 crawled_news: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """用爬取的数据增强原始新闻"""
        # 创建URL到爬取数据的映射
        crawled_map = {news['url']: news for news in crawled_news}
        
        enhanced_news = []
        for news in original_news:
            enhanced = news.copy()
            url = news.get('link')
            
            if url and url in crawled_map:
                crawled = crawled_map[url]
                
                # 增强字段
                if crawled.get('content'):
                    enhanced['crawled_content'] = crawled['content']
                    # 如果有爬取的内容，更新摘要
                    if crawled.get('summary'):
                        enhanced['snippet'] = crawled['summary']
                
                if crawled.get('publish_time'):
                    enhanced['crawled_date'] = crawled['publish_time']
                
                if crawled.get('author'):
                    enhanced['author'] = crawled['author']
                
                if crawled.get('keywords'):
                    enhanced['keywords'] = crawled['keywords']
                
                # 质量分数
                if crawled.get('quality_score'):
                    enhanced['crawled_quality'] = crawled['quality_score']
            
            enhanced_news.append(enhanced)
        
        return enhanced_news
    
    def _is_crawlable_url(self, url: str) -> bool:
        """判断URL是否可爬取"""
        if not url or not url.startswith('http'):
            return False
        
        # 检查是否为新闻网站
        news_domains = [
            'news', 'sina', 'sohu', '163', 'qq', 'people', 'xinhua',
            'cctv', 'chinanews', 'xinhuanet', 'ifeng', 'huanqiu',
            'caixin', 'yicai', 'nbd', 'jrj', 'cnstock'
        ]
        
        for domain in news_domains:
            if domain in url:
                return True
        
        return False
    
    async def _hybrid_search(self, query: str, depth: int) -> List[Dict[str, Any]]:
        """混合搜索：Google搜索 + 爬虫抓取"""
        logger.info(f"🔍 第{depth}层混合搜索: {query}")
        
        # 1. Google搜索
        search_query = f"{query} 新闻" if depth == 0 else f"{query} 事件原因 背景"
        google_results = await self.search_tool._call_async(query=search_query)
        
        if not google_results or "error" in google_results:
            logger.warning(f"⚠️ Google搜索无结果: {query}")
            return []
        
        # 2. 处理Google搜索结果
        processed_news = self.data_processor.process_search_results(google_results)
        
        if not processed_news:
            logger.warning(f"⚠️ 搜索结果处理失败: {query}")
            return []
        
        # 3. 去重和初步排序
        unique_news = self.ranker.filter_duplicates(processed_news)
        
        # 4. 爬取重要新闻获取详细信息
        enhanced_news = await self._crawl_news_from_urls(unique_news)
        
        # 5. 最终排序
        ranked_news = self.ranker.rank_by_importance(enhanced_news)
        
        logger.info(f"✅ 第{depth}层搜索完成: 获取 {len(ranked_news)} 条新闻")
        return ranked_news
    
    def _generate_next_query(self, news_data: List[Dict[str, Any]], original_query: str) -> str:
        """生成下一层搜索查询"""
        if not news_data:
            return original_query + " 深度分析"
        
        # 取最重要的新闻
        important_news = news_data[:3]
        
        # 从重要新闻中提取关键词
        query_candidates = []
        for news in important_news:
            title = news.get('title', '')
            
            # 提取可能的实体
            entities = self._extract_entities_from_title(title)
            if entities:
                # 使用实体 + 原因/背景
                for entity in entities[:2]:  # 最多取2个实体
                    query_candidates.append(f"{entity} 事件原因")
                    query_candidates.append(f"{entity} 背景分析")
            
            # 如果标题包含事件描述
            if '事件' in title or '原因' in title or '背景' in title:
                # 简化标题作为查询
                simplified = title.replace('...', '').replace('事件', '').strip()
                if len(simplified) > 5:
                    query_candidates.append(f"{simplified} 深度分析")
        
        # 去重
        query_candidates = list(set(query_candidates))
        
        if query_candidates:
            # 选择最相关的查询
            selected_query = query_candidates[0]
            
            # 避免与原始查询完全相同
            if selected_query != original_query and len(selected_query) > 5:
                logger.info(f"📝 生成下一层查询: {selected_query}")
                return selected_query
        
        # 回退方案
        return original_query + " 深度分析 背景原因"
    
    def _extract_entities_from_title(self, title: str) -> List[str]:
        """从标题提取实体"""
        import re
        
        # 提取中文词汇
        chinese_words = re.findall(r'[\u4e00-\u9fff]{2,5}', title)
        
        # 过滤停用词
        stop_words = {'事件', '新闻', '报道', '最新', '原因', '背景'}
        entities = [word for word in chinese_words if word not in stop_words]
        
        return entities[:5]  # 返回前5个实体
    
    async def trace_news(self, query: str) -> Dict[str, Any]:
        """执行新闻溯源"""
        start_time = time.time()
        logger.info(f"🎯 开始新闻溯源，查询: {query}")
        
        all_news = []
        current_query = query
        
        try:
            for depth in range(self.max_depth):
                logger.info(f"📊 第{depth}层溯源，查询: {current_query}")
                
                # 执行混合搜索
                layer_news = await self._hybrid_search(current_query, depth)
                
                if not layer_news:
                    logger.warning(f"⚠️ 第{depth}层无结果")
                    break
                
                # 添加到总新闻列表
                all_news.extend(layer_news)
                
                # 生成下一层查询
                if depth < self.max_depth - 1:
                    next_query = self._generate_next_query(layer_news, current_query)
                    
                    # 检查是否应该继续
                    if next_query and next_query != current_query:
                        current_query = next_query
                    else:
                        logger.info(f"⏹️ 查询无变化，停止递归")
                        break
                else:
                    logger.info(f"🏁 达到最大深度 {self.max_depth}")
            
            # 去重和排序
            unique_news = self.ranker.filter_duplicates(all_news)
            ranked_news = self.ranker.rank_by_importance(unique_news)
            
            # 因果分析
            causal_analysis = await self.causal_analyzer.analyze_causality(ranked_news, query)
            
            elapsed_time = time.time() - start_time
            
            return {
                "success": True,
                "query": query,
                "depth": min(depth + 1, self.max_depth),
                "news_count": len(ranked_news),
                "ranked_news": ranked_news,
                "causal_analysis": causal_analysis,
                "timestamp": elapsed_time,
                "model": "混合搜索（Google + 爬虫）"
            }
            
        except Exception as e:
            logger.error(f"❌ 新闻溯源失败: {e}")
            return {
                "success": False,
                "error": str(e),
                "query": query,
                "news_count": 0,
                "ranked_news": [],
                "causal_analysis": {"success": False, "error": str(e)},
                "timestamp": time.time() - start_time
            }
    
    async def close(self):
        """关闭所有资源"""
        try:
            await self.crawler.close()
            logger.info("✅ 爬虫工具已关闭")
        except Exception as e:
            logger.error(f"❌ 关闭爬虫失败: {e}")