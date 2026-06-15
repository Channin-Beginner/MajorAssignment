# SuYuanCopy/tools/google_search.py
import os
import httpx
import asyncio
from typing import Dict, Any, Optional
from loguru import logger

class GoogleSearchTool:
    """Google搜索工具 - 修复版本"""
    
    def __init__(self, query: str = "", num_results: int = 10):
        self.query = query
        self.num_results = num_results
    
    async def _call_async(self, query: Optional[str] = None) -> Dict[str, Any]:
        """异步执行Google搜索"""
        if query is not None:
            self.query = query
        
        if not self.query or not self.query.strip():
            return {"organic": [], "error": "搜索查询不能为空"}
        
        # 修正API端点
        api_key = os.getenv("SERPER_API_KEY")
        base_url = "https://google.serper.dev/search"  # 修正端点
        
        if not api_key:
            logger.error("缺少SERPER_API_KEY环境变量")
            return {"error": "缺少搜索API密钥", "organic": []}
        
        headers = {
            "X-API-KEY": api_key,
            "Content-Type": "application/json"
        }
        
        payload = {
            "q": self.query,
            "num": self.num_results
        }
        
        async with httpx.AsyncClient(timeout=30.0) as client:
            try:
                logger.info(f"执行Google搜索: {self.query}")
                response = await client.post(
                    base_url,
                    headers=headers,
                    json=payload
                )
                
                if response.status_code == 200:
                    data = response.json()
                    return data
                else:
                    logger.error(f"搜索API错误: {response.status_code}")
                    return {
                        "error": f"API错误: {response.status_code}",
                        "organic": [],
                        "status_code": response.status_code
                    }
                    
            except Exception as e:
                logger.error(f"Google搜索失败: {e}")
                return {"error": str(e), "organic": []}