# SuYuan/__init__.py
"""
新闻溯源与因果分析系统
基于大模型调用工具进行新闻溯源及因果分析的系统
"""

__version__ = "1.0.0"
__author__ = "News Tracing Team"
__description__ = "基于大模型的智能新闻溯源系统"

from SuYuanCopy.config import Config
from SuYuanCopy.agents.news_tracer import NewsTracingAgent
from SuYuanCopy.agents.causal_analyzer import CausalAnalyzer
from SuYuanCopy.tools.google_search import GoogleSearchTool
from SuYuanCopy.tools.data_processor import DataProcessor

__all__ = [
    'Config',
    'NewsTracingAgent', 
    'CausalAnalyzer',
    'GoogleSearchTool',
    'DataProcessor'
]