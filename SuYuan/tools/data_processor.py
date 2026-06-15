    # SuYuan/tools/data_processor.py
import json
from typing import List, Dict, Any
from datetime import datetime
from loguru import logger

class DataProcessor:
    """数据处理工具，用于结构化搜索结果"""
    
    def __init__(self):
        self.news_data = []
    
    def process_search_results(self, search_results: Dict[str, Any]) -> List[Dict[str, Any]]:
        """处理Google搜索结果并结构化"""
        processed_news = []
        
        if not search_results or "organic" not in search_results:
            return processed_news
        
        for item in search_results.get("organic", []):
            try:
                news_item = {
                    "title": item.get("title", ""),
                    "link": item.get("link", ""),
                    "snippet": item.get("snippet", ""),
                    "source": self._extract_source(item.get("link", "")),
                    "date": self._extract_date(item),
                    "importance_score": self._calculate_importance(item)
                }
                processed_news.append(news_item)
            except Exception as e:
                logger.warning(f"处理新闻项失败: {e}")
                continue
        
        return processed_news
    
    def _extract_source(self, url: str) -> str:
        """从URL中提取新闻来源"""
        import re
        # 简单的来源提取逻辑
        domain_pattern = r'https?://(?:www\.)?([^/]+)'
        match = re.search(domain_pattern, url)
        return match.group(1) if match else "未知来源"
    
    def _extract_date(self, item: Dict[str, Any]) -> str:
        """提取新闻日期"""
        # 这里可以添加更复杂的日期提取逻辑
        return item.get("date", datetime.now().strftime("%Y-%m-%d"))
    
    def _calculate_importance(self, item: Dict[str, Any]) -> float:
        """计算新闻重要性分数"""
        score = 0.0
        
        # 基于标题长度
        title = item.get("title", "")
        score += min(len(title) / 100, 1.0) * 0.3
        
        # 基于摘要长度
        snippet = item.get("snippet", "")
        score += min(len(snippet) / 200, 1.0) * 0.4
        
        # 基于来源权威性（简单实现）
        source = self._extract_source(item.get("link", ""))
        authoritative_sources = ["xinhuanet", "people", "cctv", "sina", "sohu"]
        if any(auth_source in source for auth_source in authoritative_sources):
            score += 0.3
        
        return round(score, 2)