# SuYuanCopy/agents/causal_analyzer.py
import os
import asyncio
import json
import re
from typing import Dict, Any, List, Tuple
from loguru import logger
from mira.mira import HumanMessage, AIMessage, SystemMessage, OpenRouterLLM, OpenAIArgs
from SuYuanCopy.config import Config

class CausalAnalyzer:
    """因果分析工具，使用mira库调用豆包模型分析新闻因果关系"""
    
    def __init__(self):
        self.llm = self._setup_llm()
        self.system_prompt = """你是一个专业的新闻因果分析专家。请分析以下新闻内容之间的因果关系，
        找出事件发展的逻辑链条。请用清晰的结构化方式呈现分析结果。"""
        
        if self.llm:
            print("✅ CausalAnalyzer 初始化成功")
    
    def _setup_llm(self):
        """使用mira库设置豆包模型客户端"""
        try:
            # 获取配置
            api_key = Config.get_ark_api_key()
            base_url = Config.get_ark_base_url()
            model = Config.get_ark_model()
            
            if not api_key:
                print("⚠️ 警告: 豆包API密钥未设置")
                return None
            
            print(f"🔧 初始化豆包客户端 (mira):")
            print(f"   API密钥: {'***已设置***' if api_key else '未设置'}")
            print(f"   基础URL: {base_url}")
            print(f"   模型: {model}")
            
            # 创建OpenAI参数配置
            args = OpenAIArgs(
                model=model,
                api_key=api_key,
                base_url=base_url,
                temperature=0.3,
                max_completion_tokens=2000,
                stream=False
            )
            
            # 创建LLM实例
            return OpenRouterLLM(args=args)
            
        except Exception as e:
            print(f"❌ 豆包客户端初始化失败: {e}")
            logger.error(f"设置豆包客户端失败: {e}")
            return None
    
    async def analyze_causality(self, news_data: List[Dict[str, Any]], query: str) -> Dict[str, Any]:
        """使用mira库分析新闻因果关系"""
        if not self.llm:
            return {
                "success": False,
                "error": "豆包客户端未初始化",
                "analysis": "无法进行因果分析，客户端未初始化",
                "model": "豆包-Seed-1.6"
            }
        
        try:
            # 构建分析内容
            analysis_content = self._build_analysis_content(news_data, query)
            
            # 构建消息列表
            messages = [
                SystemMessage(content=self.system_prompt),
                HumanMessage(content=analysis_content)
            ]
            
            print(f"📡 调用豆包API (mira): {self.llm.args.model}")
            print(f"   消息数量: {len(messages)}")
            print(f"   温度: {self.llm.args.temperature}")
            
            # 使用mira库调用豆包模型
            response_messages = await self.llm.forward(messages=messages)
            
            # 调试：打印返回结果结构
            print(f"🔍 API返回结果类型: {type(response_messages)}")
            print(f"🔍 API返回结果长度: {len(response_messages) if response_messages else 0}")
            
            if response_messages and isinstance(response_messages, list):
                print(f"🔍 第一层长度: {len(response_messages)}")
                if response_messages[0] and isinstance(response_messages[0], list):
                    print(f"🔍 第二层长度: {len(response_messages[0])}")
                    for i, msg in enumerate(response_messages[0]):
                        print(f"🔍 消息[{i}]类型: {type(msg)}")
                        if hasattr(msg, 'content'):
                            print(f"🔍 消息[{i}]内容长度: {len(msg.content) if msg.content else 0}")
            
            # 解析响应消息
            analysis_result = self._parse_response_messages(response_messages)
            
            if not analysis_result:
                return {
                    "success": False,
                    "error": "豆包API返回空响应或无分析内容",
                    "analysis": "豆包模型未返回有效分析结果",
                    "model": "豆包-Seed-1.6"
                }
            
            # 生成因果图数据
            causal_graph = self.generate_causal_graph(news_data, query, analysis_result)
            
            return {
                "success": True,
                "analysis": analysis_result,
                "news_count": len(news_data),
                "causal_graph": causal_graph,
                "model": "豆包-Seed-1.6"
            }
            
        except Exception as e:
            logger.error(f"因果分析失败: {e}")
            return {
                "success": False,
                "error": str(e),
                "analysis": "",
                "causal_graph": None,
                "model": "豆包-Seed-1.6"
            }
    
    def _parse_response_messages(self, response_messages) -> str:
        """解析mira库返回的消息结构"""
        try:
            # response_messages 是二维列表: [[AIMessage, ...], ...]
            if not response_messages or not isinstance(response_messages, list):
                return ""
            
            # 取第一个rollout的结果
            rollout_messages = response_messages[0] if response_messages else []
            
            if not rollout_messages or not isinstance(rollout_messages, list):
                return ""
            
            # 查找第一个AIMessage
            for msg in rollout_messages:
                if isinstance(msg, AIMessage) and hasattr(msg, 'content') and msg.content:
                    return msg.content
            
            # 如果没有找到AIMessage，尝试其他方式
            for msg in rollout_messages:
                if hasattr(msg, 'content') and msg.content:
                    return msg.content
            
            return ""
            
        except Exception as e:
            logger.error(f"解析响应消息失败: {e}")
            return ""
    
    def _build_analysis_content(self, news_data: List[Dict[str, Any]], query: str) -> str:
        """构建严格限制的分析内容"""
        content = """重要指令：你是一个新闻数据分析工具。请严格按照以下规则执行分析：

    严格限制：
    1. 只能使用用户提供的新闻数据进行因果分析
    2. 禁止使用任何模型内部知识、背景信息或常识
    3. 如果新闻数据中缺乏必要信息，请明确指出"信息不足"
    4. 所有分析结论必须有明确的新闻来源依据
    5. 不要添加任何新闻数据之外的信息

    用户查询: {query}

    相关新闻数据（请严格基于这些数据进行分析）:
    """.format(query=query)
        
        for i, news in enumerate(news_data[:10], 1):
            content += f"\n【新闻{i} - 来源: {news.get('source', '未知')}】\n"
            content += f"标题: {news.get('title', '')}\n"
            content += f"摘要: {news.get('snippet', '')}\n"
            if 'date' in news:
                content += f"时间: {news.get('date', '未知')}\n"
            if 'importance_score' in news:
                content += f"重要性: {news.get('importance_score', 0):.2f}\n"
        
        content += """
        
    分析要求：
    1. 识别主要事件和关键因素（必须引用具体新闻编号）
    2. 分析时间序列上的因果关系（必须有新闻依据）
    3. 指出可能的间接影响和连锁反应（基于新闻推断）
    4. 用清晰的逻辑结构呈现分析结果
    5. 如信息不足，明确指出需要补充的数据类型

    输出格式：
    ## 事件因果分析

    ### 主要事件链
    [按时间顺序描述事件发展链条，每一点必须标注新闻来源，如：根据新闻1...]

    ### 关键因果关系
    [分析主要因果关系，必须标注依据的新闻来源]

    ### 影响因素分析
    [分析各种影响因素的重要性，必须标注新闻来源]

    ### 数据局限性说明
    [明确指出分析中因新闻数据不足而存在的局限]

    ### 结论与推断
    [总结分析结果，区分事实与推断]
    """
        return content
    
    def generate_causal_graph(self, news_data: List[Dict[str, Any]], query: str, analysis_text: str) -> Dict[str, Any]:
        """生成因果图数据结构"""
        try:
            print("🔬 开始生成因果图...")
            
            # 提取关键实体和关系
            entities = self._extract_entities(news_data, analysis_text)
            relationships = self._extract_relationships(entities, analysis_text)
            
            # 构建节点
            nodes = []
            node_id = 0
            
            # 添加查询节点
            nodes.append({
                "id": node_id,
                "label": query,
                "type": "query",
                "size": 30,
                "color": "#FF6B6B",
                "importance": 1.0
            })
            node_id += 1
            
            # 添加新闻节点
            for i, news in enumerate(news_data[:8]):  # 限制显示8个主要新闻
                nodes.append({
                    "id": node_id,
                    "label": news.get('title', f'新闻{i+1}')[:20],
                    "type": "news",
                    "size": 15 + news.get('importance_score', 0.5) * 20,
                    "color": "#4ECDC4",
                    "importance": news.get('importance_score', 0.5),
                    "source": news.get('source', '未知'),
                    "summary": news.get('snippet', '')[:50] + '...' if len(news.get('snippet', '')) > 50 else news.get('snippet', '')
                })
                node_id += 1
            
            # 添加实体节点
            for i, entity in enumerate(entities[:5]):  # 限制显示5个关键实体
                nodes.append({
                    "id": node_id,
                    "label": entity,
                    "type": "entity",
                    "size": 12 + (len(entities) - i) * 2,
                    "color": "#FFD166",
                    "importance": 0.8 - (i * 0.1)
                })
                node_id += 1
            
            # 构建边
            edges = []
            
            # 查询节点连接到主要新闻节点
            for i in range(1, min(4, len(news_data))):
                edges.append({
                    "source": 0,  # 查询节点
                    "target": i,  # 新闻节点
                    "label": "涉及",
                    "strength": 0.8
                })
            
            # 新闻节点之间的关系
            for i in range(1, min(5, len(news_data))):
                for j in range(i + 1, min(6, len(news_data))):
                    if i != j and abs(i - j) <= 2:  # 只连接相邻的新闻
                        edges.append({
                            "source": i,
                            "target": j,
                            "label": "相关",
                            "strength": 0.6
                        })
            
            # 新闻节点到实体节点
            news_indices = [i for i, node in enumerate(nodes) if node["type"] == "news"]
            entity_indices = [i for i, node in enumerate(nodes) if node["type"] == "entity"]
            
            for news_idx in news_indices[:3]:
                for entity_idx in entity_indices[:2]:
                    edges.append({
                        "source": news_idx,
                        "target": entity_idx,
                        "label": "涉及",
                        "strength": 0.7
                    })
            
            # 构建因果图数据结构
            causal_graph = {
                "nodes": nodes,
                "edges": edges,
                "layout": "force",  # 力导向布局
                "node_count": len(nodes),
                "edge_count": len(edges),
                "analysis": self._summarize_graph_analysis(nodes, edges, analysis_text)
            }
            
            print(f"✅ 因果图生成完成: {len(nodes)}个节点, {len(edges)}条边")
            return causal_graph
            
        except Exception as e:
            print(f"❌ 因果图生成失败: {e}")
            return None
    
    def _extract_entities(self, news_data: List[Dict[str, Any]], analysis_text: str) -> List[str]:
        """从新闻和分析文本中提取关键实体"""
        entities = set()
        
        # 从新闻标题中提取可能的实体
        for news in news_data[:5]:
            title = news.get('title', '')
            # 简单提取，实际可以使用NLP库
            words = re.findall(r'[\u4e00-\u9fa5]{2,5}', title)
            for word in words:
                if len(word) > 1:
                    entities.add(word)
        
        # 从分析文本中提取
        sentences = re.split(r'[。！？]', analysis_text)
        for sentence in sentences[:10]:  # 只分析前10个句子
            words = re.findall(r'[\u4e00-\u9fa5]{2,5}', sentence)
            for word in words:
                if len(word) > 1 and word not in ['因为', '所以', '导致', '影响', '结果']:
                    entities.add(word)
        
        return list(entities)[:10]  # 返回前10个实体
    
    def _extract_relationships(self, entities: List[str], analysis_text: str) -> List[Tuple[str, str, str]]:
        """提取实体之间的关系"""
        relationships = []
        
        # 简单的关系提取，实际可以使用更复杂的NLP方法
        causal_keywords = ['因为', '所以', '导致', '引发', '造成', '影响', '促使', '推动']
        
        for i, entity1 in enumerate(entities):
            for j, entity2 in enumerate(entities):
                if i != j and entity1 in analysis_text and entity2 in analysis_text:
                    # 检查是否在同一句子中
                    sentences = re.split(r'[。！？]', analysis_text)
                    for sentence in sentences:
                        if entity1 in sentence and entity2 in sentence:
                            # 检查是否有因果关系关键词
                            for keyword in causal_keywords:
                                if keyword in sentence:
                                    relationships.append((entity1, entity2, keyword))
                                    break
                            break
        
        return relationships
    
    def _summarize_graph_analysis(self, nodes: List[Dict], edges: List[Dict], analysis_text: str) -> str:
        """生成因果图分析摘要"""
        news_count = len([n for n in nodes if n["type"] == "news"])
        entity_count = len([n for n in nodes if n["type"] == "entity"])
        edge_count = len(edges)
        
        summary = f"## 因果图分析摘要\n\n"
        summary += f"**图结构概览:**\n"
        summary += f"- 总节点数: {len(nodes)} 个\n"
        summary += f"- 新闻节点: {news_count} 个\n"
        summary += f"- 实体节点: {entity_count} 个\n"
        summary += f"- 总边数: {edge_count} 条\n\n"
        
        summary += f"**关键发现:**\n"
        
        # 分析节点重要性
        important_news = [n for n in nodes if n["type"] == "news" and n.get("importance", 0) > 0.7]
        if important_news:
            summary += f"- 高重要性新闻: {len(important_news)} 篇\n"
        
        # 分析连接密度
        if edge_count > 0 and len(nodes) > 1:
            density = edge_count / (len(nodes) * (len(nodes) - 1) / 2)
            summary += f"- 网络密度: {density:.2%}\n"
        
        summary += f"\n**图结构说明:**\n"
        summary += f"- 🔴 红色节点: 查询核心\n"
        summary += f"- 🟢 绿色节点: 新闻\n"
        summary += f"- 🟡 黄色节点: 关键实体\n"
        summary += f"- 节点大小表示重要性\n"
        summary += f"- 边粗细表示关系强度\n"
        
        return summary
    