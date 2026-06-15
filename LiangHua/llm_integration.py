import asyncio
import json
import os
from typing import Dict, Any, List, Optional
from dotenv import load_dotenv
from loguru import logger
import sys
from pathlib import Path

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

try:
    from mira.mira.openrouter import OpenRouterLLM
    from mira.mira.types import SystemMessage, HumanMessage, AIMessage, LLMTool
    from mira.mira.args import OpenRouterArgs
    MIRA_AVAILABLE = True
except ImportError as e:
    logger.warning(f"Mira库导入失败: {e}")
    logger.warning("LLM功能将不可用")
    MIRA_AVAILABLE = False

class LLMAnalyzer:
    """LLM分析器，用于生成智能分析报告"""
    
    def __init__(self, model: str = "doubao/Doubao-Seed-1.6"):
        """
        初始化LLM分析器
        
        Args:
            model: 使用的LLM模型
        """
        self.model = model
        self.llm = None
        self.initialized = False
        
        if not MIRA_AVAILABLE:
            logger.error("Mira库不可用，LLM分析器无法初始化")
            return
        
        self._initialize_llm()
    
    def _initialize_llm(self):
        """初始化LLM"""
        try:
            # 从环境变量获取API配置
            import os
            
            # 根据模型选择配置
            if "doubao" in self.model.lower():
                api_key = os.getenv("ARK_API_KEY")
                base_url = os.getenv("ARK_BASE_URL")
                provider = "doubao"
            elif "openrouter" in self.model.lower():
                api_key = os.getenv("OPENROUTER_API_KEY")
                base_url = os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")
                provider = "openrouter"
            else:
                api_key = os.getenv("OPENAPI_KEY")
                base_url = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
                provider = "openai"
            
            if not api_key:
                logger.error(f"未找到{provider}的API密钥")
                return
            
            # 修复：使用正确的OpenRouterArgs参数，移除不存在的timeout参数
            llm_args = OpenRouterArgs(
                api_key=api_key,
                base_url=base_url,
                model=self.model,
                temperature=0.3,  # 较低温度以获得更确定性的分析
                max_completion_tokens=2000
            )


            # 修复：动态添加reasoning_effort属性以避免属性缺失错误
            if not hasattr(llm_args, 'reasoning_effort'):
                llm_args.reasoning_effort = False
            
            # 修复：动态添加stream属性以避免属性缺失错误
            if not hasattr(llm_args, 'stream'):
                llm_args.stream = False

            # 创建LLM实例 - 修复参数传递方式
            self.llm = OpenRouterLLM(args=llm_args)
            self.initialized = True
            logger.success(f"LLM分析器初始化成功: {self.model}")
            
        except Exception as e:
            logger.error(f"LLM分析器初始化失败: {e}")
            self.initialized = False
    
    async def analyze_backtest_results(self, backtest_results: Dict[str, Any], 
                                     stock_code: str, period: str) -> Dict[str, Any]:
        """
        使用LLM分析回测结果
        
        Args:
            backtest_results: 回测结果
            stock_code: 股票代码
            period: 分析周期
            
        Returns:
            Dict: 包含LLM分析的字典
        """
        if not self.initialized or not self.llm:
            logger.error("LLM分析器未正确初始化")
            return {"error": "LLM分析器未初始化"}
        
        try:
            # 准备分析数据
            analysis_data = self._prepare_analysis_data(backtest_results, stock_code, period)
            
            # 构建系统提示
            system_prompt = self._create_system_prompt()
            
            # 构建用户消息
            user_message = self._create_user_message(analysis_data)
            
            # 调用LLM - 修复调用方式
            messages = [
                SystemMessage(content=system_prompt),
                HumanMessage(content=user_message)
            ]
            
            logger.info("正在使用LLM分析回测结果...")
            
            # 使用安全的LLM调用方法
            response = await self._safe_llm_call(messages)
            
            if "error" in response:
                return response
            
            # 解析响应
            analysis_result = self._parse_llm_response(response, analysis_data)
            
            logger.success("LLM分析完成")
            return analysis_result
            
        except Exception as e:
            logger.error(f"LLM分析失败: {e}")
            return {"error": f"分析失败: {str(e)}"}
    
    async def _safe_llm_call(self, messages):
        """安全的LLM调用方法"""
        try:
            # 方法1: 尝试使用forward方法
            if hasattr(self.llm, 'forward'):
                response = await self.llm.forward(messages)
                return response
            
            # 方法2: 尝试使用generate方法
            elif hasattr(self.llm, 'generate'):
                response = await self.llm.generate(messages)
                return response
            
            # 方法3: 尝试使用call方法
            elif hasattr(self.llm, 'call'):
                response = await self.llm.call(messages)
                return response
            
            # 方法4: 尝试直接调用
            elif callable(self.llm):
                response = await self.llm(messages)
                return response
            
            else:
                logger.error("LLM对象没有可用的调用方法")
                return {"error": "LLM调用方法不可用"}
                
        except Exception as e:
            logger.error(f"LLM调用失败: {e}")
            return {"error": f"调用失败: {str(e)}"}
    
    def _prepare_analysis_data(self, backtest_results: Dict[str, Any], 
                             stock_code: str, period: str) -> Dict[str, Any]:
        """准备分析数据"""
        metrics = backtest_results.get('performance_metrics', {})
        detailed_report = backtest_results.get('detailed_report', {})
        
        analysis_data = {
            'stock_info': {
                'code': stock_code,
                'period': period
            },
            'key_metrics': {
                '总收益率': f"{metrics.get('total_return_pct', 0):.2f}%",
                '年化收益率': f"{metrics.get('annual_return_pct', 0):.2f}%",
                '最大回撤': f"{metrics.get('max_drawdown_pct', 0):.2f}%",
                '夏普比率': f"{metrics.get('sharpe_ratio', 0):.2f}",
                '胜率': f"{metrics.get('win_rate_pct', 0):.2f}%",
                '交易次数': metrics.get('total_trades', 0)
            },
            'trading_stats': {
                '盈利交易数': metrics.get('winning_trades', 0),
                '亏损交易数': metrics.get('losing_trades', 0),
                '平均持仓天数': f"{metrics.get('holding_period_days', 0):.1f}天" if metrics.get('holding_period_days') else "N/A"
            }
        }
        
        return analysis_data
    
    def _create_system_prompt(self) -> str:
        """创建系统提示"""
        return """你是一个专业的量化分析师。请根据提供的回测结果数据，生成专业、客观的量化策略分析报告。

你的分析应该包括以下部分：
1. 策略表现概览
2. 风险收益分析
3. 交易行为分析
4. 改进建议
5. 总体评价

请确保：
- 使用专业术语但解释清晰
- 基于数据给出具体建议
- 指出策略的优点和不足
- 提供可操作的建议

请用中文回复，保持专业性和客观性。"""
    
    def _create_user_message(self, analysis_data: Dict[str, Any]) -> str:
        """创建用户消息"""
        stock_info = analysis_data['stock_info']
        key_metrics = analysis_data['key_metrics']
        trading_stats = analysis_data['trading_stats']
        
        user_message = f"""
请分析以下股票量化策略的回测结果：

股票代码：{stock_info['code']}
分析周期：{stock_info['period']}

关键性能指标：
- 总收益率：{key_metrics['总收益率']}
- 年化收益率：{key_metrics['年化收益率']}
- 最大回撤：{key_metrics['最大回撤']}
- 夏普比率：{key_metrics['夏普比率']}
- 胜率：{key_metrics['胜率']}
- 交易次数：{key_metrics['交易次数']}

交易统计：
- 盈利交易数：{trading_stats['盈利交易数']}
- 亏损交易数：{trading_stats['亏损交易数']}
- 平均持仓天数：{trading_stats['平均持仓天数']}

请基于以上数据提供专业的量化分析报告。
"""
        return user_message
    
    def _parse_llm_response(self, response: Any, analysis_data: Dict[str, Any]) -> Dict[str, Any]:
        """解析LLM响应"""
        try:
            # 提取AI回复内容
            ai_response = self._extract_ai_content(response)
            
            # 结构化分析结果
            analysis_result = {
                'stock_info': analysis_data['stock_info'],
                'key_metrics': analysis_data['key_metrics'],
                'trading_stats': analysis_data['trading_stats'],
                'ai_analysis': ai_response,
                'analysis_timestamp': self._get_current_timestamp(),
                'model_used': self.model
            }
            
            return analysis_result
            
        except Exception as e:
            logger.error(f"解析LLM响应失败: {e}")
            return {
                'error': f"解析失败: {str(e)}",
                'raw_response': str(response)
            }
    
    def _extract_ai_content(self, response: Any) -> str:
        """提取AI回复内容"""
        try:
            if hasattr(response, '__iter__'):
                # 处理消息列表
                content_parts = []
                for msg_group in response:
                    for msg in msg_group:
                        if hasattr(msg, 'content') and msg.content:
                            content_parts.append(str(msg.content))
                
                if content_parts:
                    return "\n".join(content_parts)
            
            # 直接返回字符串表示
            return str(response)
            
        except Exception as e:
            logger.warning(f"提取AI内容失败: {e}")
            return "无法解析AI回复内容"
    
    def _get_current_timestamp(self) -> str:
        """获取当前时间戳"""
        from datetime import datetime
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    async def generate_comprehensive_report(self, backtest_results: Dict[str, Any], 
                                         stock_code: str, period: str,
                                         strategy_name: str = "移动平均线策略") -> Dict[str, Any]:
        """
        生成综合报告（包含详细分析和建议）
        
        Args:
            backtest_results: 回测结果
            stock_code: 股票代码
            period: 分析周期
            strategy_name: 策略名称
            
        Returns:
            Dict: 综合报告
        """
        if not self.initialized:
            return {"error": "LLM分析器未初始化"}
        
        try:
            # 基础分析
            basic_analysis = await self.analyze_backtest_results(backtest_results, stock_code, period)
            
            if "error" in basic_analysis:
                return basic_analysis
            
            # 生成详细建议
            detailed_advice = await self._generate_detailed_advice(backtest_results, stock_code, strategy_name)
            
            # 组合报告
            comprehensive_report = {
                **basic_analysis,
                'detailed_advice': detailed_advice,
                'strategy_evaluation': self._evaluate_strategy_performance(backtest_results),
                'risk_assessment': self._assess_risk_level(backtest_results),
                'improvement_suggestions': self._generate_improvement_suggestions(backtest_results)
            }
            
            return comprehensive_report
            
        except Exception as e:
            logger.error(f"生成综合报告失败: {e}")
            return {"error": f"报告生成失败: {str(e)}"}
    
    async def _generate_detailed_advice(self, backtest_results: Dict[str, Any], 
                                     stock_code: str, strategy_name: str) -> Dict[str, Any]:
        """生成详细投资建议"""
        if not self.initialized:
            return {}
        
        try:
            metrics = backtest_results.get('performance_metrics', {})
            
            advice_prompt = f"""
基于以下策略表现，请提供具体的投资建议：

策略名称：{strategy_name}
股票代码：{stock_code}
年化收益率：{metrics.get('annual_return_pct', 0):.2f}%
最大回撤：{metrics.get('max_drawdown_pct', 0):.2f}%
夏普比率：{metrics.get('sharpe_ratio', 0):.2f}
胜率：{metrics.get('win_rate_pct', 0):.2f}%

请从以下角度提供建议：
1. 该策略是否适合当前市场环境
2. 风险控制建议
3. 参数优化方向
4. 仓位管理建议
5. 是否推荐实际使用

请用专业但易懂的语言回答。
"""
            
            messages = [
                SystemMessage(content="你是一名专业的量化投资顾问，擅长提供具体的投资建议和风险提示。"),
                HumanMessage(content=advice_prompt)
            ]
            
            response = await self._safe_llm_call(messages)
            
            if "error" in response:
                return {"error": response["error"]}
            
            advice_text = self._extract_ai_content(response)
            
            return {
                'advice_text': advice_text,
                'recommendation_level': self._calculate_recommendation_level(metrics),
                'risk_level': self._assess_risk_level(backtest_results),
                'suitability': self._assess_strategy_suitability(metrics)
            }
            
        except Exception as e:
            logger.error(f"生成投资建议失败: {e}")
            return {"error": str(e)}
    
    def _evaluate_strategy_performance(self, backtest_results: Dict[str, Any]) -> Dict[str, Any]:
        """评估策略表现"""
        metrics = backtest_results.get('performance_metrics', {})
        
        annual_return = metrics.get('annual_return_pct', 0)
        max_drawdown = metrics.get('max_drawdown_pct', 0)
        sharpe_ratio = metrics.get('sharpe_ratio', 0)
        win_rate = metrics.get('win_rate_pct', 0)
        
        # 表现评分（0-100分）
        performance_score = 0
        
        # 收益率评分（40%权重）
        return_score = min(annual_return / 20 * 40, 40) if annual_return > 0 else 0
        performance_score += max(return_score, 0)
        
        # 风险调整收益评分（30%权重）
        risk_adjusted_score = 0
        if sharpe_ratio > 0:
            risk_adjusted_score = min(sharpe_ratio / 2 * 30, 30)
        performance_score += risk_adjusted_score
        
        # 风险控制评分（20%权重）
        risk_control_score = max(0, 20 - (max_drawdown / 10))
        performance_score += risk_control_score
        
        # 稳定性评分（10%权重）
        stability_score = min(win_rate / 70 * 10, 10) if win_rate > 0 else 0
        performance_score += stability_score
        
        # 表现等级
        if performance_score >= 80:
            performance_grade = "优秀"
        elif performance_score >= 60:
            performance_grade = "良好"
        elif performance_score >= 40:
            performance_grade = "一般"
        else:
            performance_grade = "较差"
        
        return {
            'performance_score': round(performance_score, 1),
            'performance_grade': performance_grade,
            'return_rating': self._get_rating(annual_return, [5, 10, 15, 20]),
            'risk_rating': self._get_rating(max_drawdown, [10, 20, 30, 40], reverse=True),
            'stability_rating': self._get_rating(win_rate, [40, 50, 60, 70])
        }
    
    def _get_rating(self, value: float, thresholds: List[float], reverse: bool = False) -> str:
        """根据阈值获取评级"""
        ratings = ["D", "C", "B", "A", "S"]
        
        if reverse:
            value = -value
            thresholds = [-t for t in thresholds]
        
        for i, threshold in enumerate(thresholds):
            if value < threshold:
                return ratings[i]
        
        return ratings[-1]
    
    def _assess_risk_level(self, backtest_results: Dict[str, Any]) -> Dict[str, Any]:
        """评估风险水平"""
        metrics = backtest_results.get('performance_metrics', {})
        
        max_drawdown = metrics.get('max_drawdown_pct', 0)
        
        # 风险等级
        if max_drawdown <= 10:
            risk_level = "低风险"
        elif max_drawdown <= 20:
            risk_level = "中风险"
        elif max_drawdown <= 30:
            risk_level = "高风险"
        else:
            risk_level = "极高风险"
        
        return {
            'risk_level': risk_level,
            'max_drawdown_risk': self._assess_single_risk(max_drawdown, [10, 20, 30]),
            'overall_risk_score': min(max_drawdown / 10, 10)
        }
    
    def _assess_single_risk(self, value: float, thresholds: List[float]) -> str:
        """评估单一风险指标"""
        if value <= thresholds[0]:
            return "低"
        elif value <= thresholds[1]:
            return "中"
        elif value <= thresholds[2]:
            return "高"
        else:
            return "极高"
    
    def _calculate_recommendation_level(self, metrics: Dict[str, Any]) -> str:
        """计算推荐等级"""
        annual_return = metrics.get('annual_return_pct', 0)
        sharpe_ratio = metrics.get('sharpe_ratio', 0)
        max_drawdown = metrics.get('max_drawdown_pct', 0)
        win_rate = metrics.get('win_rate_pct', 0)
        
        # 简单评分逻辑
        score = 0
        
        if annual_return > 10:
            score += 2
        elif annual_return > 5:
            score += 1
            
        if sharpe_ratio > 1:
            score += 2
        elif sharpe_ratio > 0.5:
            score += 1
            
        if max_drawdown < 15:
            score += 2
        elif max_drawdown < 25:
            score += 1
            
        if win_rate > 60:
            score += 1
            
        if score >= 6:
            return "强烈推荐"
        elif score >= 4:
            return "推荐"
        elif score >= 2:
            return "谨慎推荐"
        else:
            return "不推荐"
    
    def _assess_strategy_suitability(self, metrics: Dict[str, Any]) -> Dict[str, Any]:
        """评估策略适用性"""
        annual_return = metrics.get('annual_return_pct', 0)
        max_drawdown = metrics.get('max_drawdown_pct', 0)
        
        suitability = {
            'conservative_investors': "不适合",
            'moderate_investors': "可能适合",
            'aggressive_investors': "适合",
            'recommended_horizon': "短期",
            'market_conditions': "震荡市"
        }
        
        # 根据风险收益特征调整适用性
        if max_drawdown <= 10 and annual_return >= 8:
            suitability['conservative_investors'] = "适合"
            suitability['moderate_investors'] = "适合"
            suitability['recommended_horizon'] = "中长期"
            suitability['market_conditions'] = "多种市场"
        elif max_drawdown <= 20 and annual_return >= 12:
            suitability['moderate_investors'] = "适合"
            suitability['aggressive_investors'] = "适合"
            suitability['recommended_horizon'] = "中期"
            suitability['market_conditions'] = "牛市/震荡市"
        elif max_drawdown <= 30 and annual_return >= 15:
            suitability['aggressive_investors'] = "适合"
            suitability['recommended_horizon'] = "短期"
            suitability['market_conditions'] = "牛市"
        
        return suitability
    
    def _generate_improvement_suggestions(self, backtest_results: Dict[str, Any]) -> List[str]:
        """生成改进建议"""
        metrics = backtest_results.get('performance_metrics', {})
        suggestions = []
        
        annual_return = metrics.get('annual_return_pct', 0)
        max_drawdown = metrics.get('max_drawdown_pct', 0)
        sharpe_ratio = metrics.get('sharpe_ratio', 0)
        win_rate = metrics.get('win_rate_pct', 0)
        
        # 基于弱项生成改进建议
        if annual_return < 5:
            suggestions.append("考虑优化策略参数以提高收益率")
            
        if max_drawdown > 20:
            suggestions.append("建议加入止损机制控制回撤")
            
        if sharpe_ratio < 0.5:
            suggestions.append("优化风险调整收益，考虑降低波动率")
            
        if win_rate < 50:
            suggestions.append("提高信号质量，减少错误交易")
            
        if len(suggestions) == 0:
            suggestions.append("策略表现良好，建议保持当前参数继续观察")
        
        return suggestions
    
    async def close(self):
        """关闭LLM连接"""
        if hasattr(self.llm, 'shutdown'):
            await self.llm.shutdown()
        logger.info("LLM分析器已关闭")

# 创建适当的分析器实例
def create_llm_analyzer(model: str = "doubao/ep-20251225031057-pjhtx"):
    model = os.getenv("ARK_MODEL", model)
    print(f"使用的LLM模型: {model}")
    """创建LLM分析器实例"""
    if MIRA_AVAILABLE:
        return LLMAnalyzer(model)
    else:
        print("⚠️ 警告: 创建LLM分析器实例失败")