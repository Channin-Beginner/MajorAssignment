# SuYuan/utils/ranking.py
from typing import List, Dict, Any
from loguru import logger

class NewsRanker:
    """新闻排序工具，根据重要性排序"""
    
    @staticmethod
    def rank_by_importance(news_list: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """根据重要性分数对新闻进行排序"""
        try:
            return sorted(
                news_list, 
                key=lambda x: x.get("importance_score", 0), 
                reverse=True
            )
        except Exception as e:
            logger.error(f"新闻排序失败: {e}")
            return news_list
    
    @staticmethod
    def filter_duplicates(news_list: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """过滤重复新闻"""
        seen_titles = set()
        unique_news = []
        
        for news in news_list:
            title = news.get("title", "").lower().strip()
            if title and title not in seen_titles:
                seen_titles.add(title)
                unique_news.append(news)
        
        return unique_news