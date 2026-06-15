import pandas as pd
import numpy as np
from abc import ABC, abstractmethod
from loguru import logger
from typing import Dict, Any, List, Optional

class BaseStrategy(ABC):
    """交易策略基类"""
    
    def __init__(self, name: str):
        self.name = name
        self.signals = None
        self.parameters = {}
    
    @abstractmethod
    def generate_signals(self, data: pd.DataFrame) -> pd.DataFrame:
        """生成交易信号"""
        pass
    
    def set_parameters(self, **kwargs):
        """设置策略参数"""
        self.parameters.update(kwargs)
        logger.info(f"设置策略参数: {kwargs}")
    
    def get_strategy_info(self) -> Dict[str, Any]:
        """获取策略信息"""
        return {
            "name": self.name,
            "parameters": self.parameters,
            "description": self.__doc__ or "No description available"
        }

class MovingAverageCrossStrategy(BaseStrategy):
    """移动平均线交叉策略"""
    
    def __init__(self, short_window: int = 5, long_window: int = 20):
        super().__init__("Moving Average Cross Strategy")
        self.short_window = short_window
        self.long_window = long_window
        self.set_parameters(short_window=short_window, long_window=long_window)
    
    def generate_signals(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        生成移动平均线交叉信号
        
        Args:
            data: 包含价格数据的DataFrame
            
        Returns:
            pandas.DataFrame: 添加了信号的数据
        """
        if data is None or data.empty:
            logger.error("数据为空，无法生成信号")
            return data
        
        df = data.copy()
        
        # 计算移动平均线
        df[f'MA_{self.short_window}'] = df['close'].rolling(window=self.short_window, min_periods=1).mean()
        df[f'MA_{self.long_window}'] = df['close'].rolling(window=self.long_window, min_periods=1).mean()
        
        # 生成信号
        df['signal'] = 0
        
        # 短期均线上穿长期均线：买入信号 (1)
        df.loc[(df[f'MA_{self.short_window}'].shift(1) <= df[f'MA_{self.long_window}'].shift(1)) & 
               (df[f'MA_{self.short_window}'] > df[f'MA_{self.long_window}']), 'signal'] = 1
        
        # 短期均线下穿长期均线：卖出信号 (-1)
        df.loc[(df[f'MA_{self.short_window}'].shift(1) >= df[f'MA_{self.long_window}'].shift(1)) & 
               (df[f'MA_{self.short_window}'] < df[f'MA_{self.long_window}']), 'signal'] = -1
        
        # 记录信号变化点
        df['signal_change'] = df['signal'].diff().fillna(0)
        
        logger.info(f"生成移动平均线交叉信号: 短期{self.short_window}日, 长期{self.long_window}日")
        logger.info(f"买入信号数: {len(df[df['signal'] == 1])}")
        logger.info(f"卖出信号数: {len(df[df['signal'] == -1])}")
        
        return df

class MACDStrategy(BaseStrategy):
    """MACD指标策略"""
    
    def __init__(self, fast_period: int = 12, slow_period: int = 26, signal_period: int = 9):
        super().__init__("MACD Strategy")
        self.fast_period = fast_period
        self.slow_period = slow_period
        self.signal_period = signal_period
        self.set_parameters(fast_period=fast_period, slow_period=slow_period, signal_period=signal_period)
    
    def generate_signals(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        生成MACD交易信号
        
        Args:
            data: 包含价格数据的DataFrame
            
        Returns:
            pandas.DataFrame: 添加了MACD信号的数据
        """
        if data is None or data.empty:
            logger.error("数据为空，无法生成MACD信号")
            return data
        
        df = data.copy()
        
        # 计算MACD
        exp1 = df['close'].ewm(span=self.fast_period, adjust=False).mean()
        exp2 = df['close'].ewm(span=self.slow_period, adjust=False).mean()
        macd = exp1 - exp2
        signal_line = macd.ewm(span=self.signal_period, adjust=False).mean()
        histogram = macd - signal_line
        
        df['MACD'] = macd
        df['MACD_signal'] = signal_line
        df['MACD_histogram'] = histogram
        
        # 生成信号
        df['signal'] = 0
        
        # MACD线上穿信号线：买入信号
        df.loc[(macd.shift(1) <= signal_line.shift(1)) & 
               (macd > signal_line), 'signal'] = 1
        
        # MACD线下穿信号线：卖出信号
        df.loc[(macd.shift(1) >= signal_line.shift(1)) & 
               (macd < signal_line), 'signal'] = -1
        
        # 零轴交叉信号
        df['zero_cross'] = 0
        df.loc[(macd.shift(1) <= 0) & (macd > 0), 'zero_cross'] = 1  # 上穿零轴
        df.loc[(macd.shift(1) >= 0) & (macd < 0), 'zero_cross'] = -1  # 下穿零轴
        
        logger.info(f"生成MACD信号: 快线{self.fast_period}日, 慢线{self.slow_period}日, 信号{self.signal_period}日")
        
        return df

class RSIStrategy(BaseStrategy):
    """RSI指标策略"""
    
    def __init__(self, period: int = 14, overbought: float = 70, oversold: float = 30):
        super().__init__("RSI Strategy")
        self.period = period
        self.overbought = overbought
        self.oversold = oversold
        self.set_parameters(period=period, overbought=overbought, oversold=oversold)
    
    def generate_signals(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        生成RSI交易信号
        
        Args:
            data: 包含价格数据的DataFrame
            
        Returns:
            pandas.DataFrame: 添加了RSI信号的数据
        """
        if data is None or data.empty:
            logger.error("数据为空，无法生成RSI信号")
            return data
        
        df = data.copy()
        
        # 计算RSI
        delta = df['close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=self.period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=self.period).mean()
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        
        df['RSI'] = rsi
        
        # 生成信号
        df['signal'] = 0
        
        # RSI低于超卖线：买入信号
        df.loc[rsi < self.oversold, 'signal'] = 1
        
        # RSI高于超买线：卖出信号
        df.loc[rsi > self.overbought, 'signal'] = -1
        
        # RSI背离信号（简化版）
        df['rsi_high'] = rsi.rolling(window=5).max()
        df['price_high'] = df['close'].rolling(window=5).max()
        
        logger.info(f"生成RSI信号: 周期{self.period}日, 超买{self.overbought}, 超卖{self.oversold}")
        
        return df

class CompositeStrategy(BaseStrategy):
    """复合策略(多种指标组合)"""
    
    def __init__(self, strategies: List[BaseStrategy] = None, weights: Optional[List[float]] = None):
        super().__init__("Composite Strategy")
        
        # 如果没有提供策略列表，使用默认的多种策略组合
        if strategies is None:
            strategies = [
                MovingAverageCrossStrategy(5, 20),
                MACDStrategy(12, 26, 9),
                RSIStrategy(14, 70, 30)
            ]
        
        self.strategies = strategies
        self.weights = weights if weights else [1.0/len(strategies)] * len(strategies)
        
        if len(self.strategies) != len(self.weights):
            raise ValueError("策略数量和权重数量必须一致")
        
        self.set_parameters(
            strategy_names=[s.name for s in strategies],
            weights=self.weights
        )
    
    def generate_signals(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        生成复合策略信号
        Args:
            data: 包含价格数据的DataFrame
        Returns:
            pandas.DataFrame: 添加了复合信号的数据
        """
        if data is None or data.empty:
            logger.error("数据为空，无法生成复合策略信号")
            return data
        
        df = data.copy()
        
        # 应用各个策略
        strategy_signals = []
        strategy_dfs = []  # 保存每个策略的完整数据，用于调试
        
        for i, strategy in enumerate(self.strategies):
            try:
                strategy_df = strategy.generate_signals(df)
                signal_col = f'signal_{strategy.name.replace(" ", "_").lower()}'
                df[signal_col] = strategy_df['signal']
                strategy_signals.append(strategy_df['signal'])
                strategy_dfs.append(strategy_df)
                
                logger.info(f"策略 {strategy.name} 信号统计: "
                          f"买入 {len(strategy_df[strategy_df['signal'] == 1])}, "
                          f"卖出 {len(strategy_df[strategy_df['signal'] == -1])}")
            except Exception as e:
                logger.error(f"策略 {strategy.name} 执行失败: {e}")
                # 如果某个策略失败，使用零信号
                strategy_signals.append(pd.Series(0, index=df.index))
        
        # 计算加权信号
        if len(strategy_signals) > 0:
            weighted_signals = np.zeros(len(df))
            for i, signal in enumerate(strategy_signals):
                weighted_signals += signal * self.weights[i]
            
            df['composite_signal'] = weighted_signals
            
            # 生成最终信号(动态阈值过滤)
            # 使用信号强度的分位数作为阈值
            signal_threshold = df['composite_signal'].abs().quantile(0.7)  # 取前30%的信号强度
            
            df['signal'] = 0
            df.loc[df['composite_signal'] > signal_threshold, 'signal'] = 1
            df.loc[df['composite_signal'] < -signal_threshold, 'signal'] = -1
            
            # 添加信号强度信息
            df['signal_strength'] = df['composite_signal'].abs()
            
            logger.info(f"复合策略信号生成完成: "
                       f"买入信号 {len(df[df['signal'] == 1])}, "
                       f"卖出信号 {len(df[df['signal'] == -1])}, "
                       f"信号阈值 {signal_threshold:.3f}")
        else:
            logger.warning("没有可用的策略信号")
            df['signal'] = 0
            df['composite_signal'] = 0
            df['signal_strength'] = 0
        
        return df

class EnhancedCompositeStrategy(BaseStrategy):
    """增强版复合策略(带投票机制)"""
    
    def __init__(self, strategies: List[BaseStrategy] = None, 
                 voting_threshold: float = 0.5,
                 use_weighted_voting: bool = True):
        super().__init__("Enhanced Composite Strategy")
        
        if strategies is None:
            strategies = [
                MovingAverageCrossStrategy(5, 20),
                MACDStrategy(12, 26, 9),
                RSIStrategy(14, 70, 30)
            ]
        
        self.strategies = strategies
        self.voting_threshold = voting_threshold
        self.use_weighted_voting = use_weighted_voting
        
        # 为每个策略分配权重(可以根据历史表现动态调整)
        self.weights = [1.0/len(strategies)] * len(strategies)
        
        self.set_parameters(
            strategy_names=[s.name for s in strategies],
            voting_threshold=voting_threshold,
            use_weighted_voting=use_weighted_voting
        )
    
    def generate_signals(self, data: pd.DataFrame) -> pd.DataFrame:
        """生成增强版复合策略信号(投票机制)"""
        if data is None or data.empty:
            logger.error("数据为空，无法生成复合策略信号")
            return data
        
        df = data.copy()
        
        # 收集各策略信号
        strategy_votes = []
        strategy_details = {}
        
        for i, strategy in enumerate(self.strategies):
            try:
                strategy_df = strategy.generate_signals(df)
                signal_col = f'signal_{strategy.name.replace(" ", "_").lower()}'
                df[signal_col] = strategy_df['signal']
                
                # 记录每个策略的投票
                votes = strategy_df['signal'].copy()
                strategy_votes.append(votes)
                strategy_details[strategy.name] = {
                    'signals': votes,
                    'weight': self.weights[i]
                }
                
            except Exception as e:
                logger.error(f"策略 {strategy.name} 执行失败: {e}")
                # 失败策略投弃权票(0)
                strategy_votes.append(pd.Series(0, index=df.index))
        
        if strategy_votes:
            # 计算投票结果
            df['vote_buy'] = 0
            df['vote_sell'] = 0
            df['vote_total'] = 0
            
            for i, votes in enumerate(strategy_votes):
                weight = self.weights[i] if self.use_weighted_voting else 1.0
                df['vote_buy'] += ((votes == 1) * weight)
                df['vote_sell'] += ((votes == -1) * weight)
                df['vote_total'] += weight
            
            # 计算投票比例
            df['buy_ratio'] = df['vote_buy'] / df['vote_total']
            df['sell_ratio'] = df['vote_sell'] / df['vote_total']
            
            # 基于投票结果生成最终信号
            df['signal'] = 0
            df.loc[df['buy_ratio'] > self.voting_threshold, 'signal'] = 1
            df.loc[df['sell_ratio'] > self.voting_threshold, 'signal'] = -1
            
            # 记录投票详情
            df['consensus_strength'] = df[['buy_ratio', 'sell_ratio']].max(axis=1)
            
            logger.info(f"增强复合策略完成: "
                        f"买入共识 {len(df[df['signal'] == 1])}, "
                        f"卖出共识 {len(df[df['signal'] == -1])}")
        else:
            logger.warning("没有可用的策略投票")
            df['signal'] = 0
            df['consensus_strength'] = 0
        
        return df

class StrategyFactory:
    """策略工厂类"""
    
    @staticmethod
    def create_strategy(strategy_type: str, **kwargs) -> BaseStrategy:
        """
        创建策略实例
        Args:
            strategy_type: 策略类型('ma_cross', 'macd', 'rsi', 'composite', 'enhanced_composite')
            **kwargs: 策略参数
        Returns:
            BaseStrategy: 策略实例
        """
        if strategy_type == 'ma_cross':
            return MovingAverageCrossStrategy(**kwargs)
        elif strategy_type == 'macd':
            return MACDStrategy(**kwargs)
        elif strategy_type == 'rsi':
            return RSIStrategy(**kwargs)
        elif strategy_type == 'composite':
            strategies = kwargs.get('strategies', [])
            weights = kwargs.get('weights', None)
            return CompositeStrategy(strategies, weights)
        elif strategy_type == 'enhanced_composite':
            strategies = kwargs.get('strategies', [])
            voting_threshold = kwargs.get('voting_threshold', 0.5)
            use_weighted_voting = kwargs.get('use_weighted_voting', True)
            return EnhancedCompositeStrategy(strategies, voting_threshold, use_weighted_voting)
        else:
            raise ValueError(f"未知的策略类型: {strategy_type}")
    
    @staticmethod
    def get_available_strategies() -> Dict[str, str]:
        """获取可用的策略列表"""
        return {
            'ma_cross': '移动平均线交叉策略',
            'macd': 'MACD指标策略', 
            'rsi': 'RSI指标策略',
            'composite': '复合策略(加权组合)',
            'enhanced_composite': '增强复合策略(投票机制)'
        }
    
    @staticmethod
    def get_default_composite_strategies() -> List[BaseStrategy]:
        """获取默认的复合策略组合"""
        return [
            MovingAverageCrossStrategy(short_window=5, long_window=20),
            MACDStrategy(fast_period=12, slow_period=26, signal_period=9),
            RSIStrategy(period=14, overbought=70, oversold=30)
        ]
