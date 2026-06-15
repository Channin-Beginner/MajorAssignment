import pandas as pd
import numpy as np
import talib
from loguru import logger

class QuantitativeAnalyzer:
    """量化分析器，计算技术指标和统计特征"""
    
    def __init__(self):
        self.indicators = {}
    
    def calculate_technical_indicators(self, data):
        """
        计算技术指标
        
        Args:
            data: 包含OHLCV数据的DataFrame
            
        Returns:
            pandas.DataFrame: 添加了技术指标的数据
        """
        if data is None or data.empty:
            logger.error("数据为空，无法计算技术指标")
            return data
        
        df = data.copy()
        
        try:
            # 价格数据 - 修复：确保数据类型是float64
            close_prices = self._ensure_float64(df['close'].values)
            high_prices = self._ensure_float64(df['high'].values)
            low_prices = self._ensure_float64(df['low'].values)
            volume = self._ensure_float64(df['volume'].values)
            
            # 移动平均线
            df['MA5'] = talib.SMA(close_prices, timeperiod=5)
            df['MA10'] = talib.SMA(close_prices, timeperiod=10)
            df['MA20'] = talib.SMA(close_prices, timeperiod=20)
            df['MA30'] = talib.SMA(close_prices, timeperiod=30)
            df['MA60'] = talib.SMA(close_prices, timeperiod=60)
            
            # 指数移动平均线
            df['EMA12'] = talib.EMA(close_prices, timeperiod=12)
            df['EMA26'] = talib.EMA(close_prices, timeperiod=26)
            
            # MACD
            df['MACD'], df['MACD_signal'], df['MACD_hist'] = talib.MACD(close_prices)
            
            # RSI
            df['RSI6'] = talib.RSI(close_prices, timeperiod=6)
            df['RSI12'] = talib.RSI(close_prices, timeperiod=12)
            df['RSI24'] = talib.RSI(close_prices, timeperiod=24)
            
            # 布林带
            df['BB_upper'], df['BB_middle'], df['BB_lower'] = talib.BBANDS(
                close_prices, timeperiod=20, nbdevup=2, nbdevdn=2, matype=0
            )
            
            # 随机指标
            df['K'], df['D'] = talib.STOCH(high_prices, low_prices, close_prices)
            
            # 平均真实范围
            df['ATR'] = talib.ATR(high_prices, low_prices, close_prices, timeperiod=14)
            
            # 成交量指标
            df['Volume_MA5'] = talib.SMA(volume, timeperiod=5)
            df['Volume_MA10'] = talib.SMA(volume, timeperiod=10)
            
            # 价格变化率
            df['ROC'] = talib.ROC(close_prices, timeperiod=10)
            
            # 威廉指标
            df['WILLR'] = talib.WILLR(high_prices, low_prices, close_prices, timeperiod=14)
            
            # CCI
            df['CCI'] = talib.CCI(high_prices, low_prices, close_prices, timeperiod=14)
            
            logger.success(f"计算了 {len([col for col in df.columns if col not in data.columns])} 个技术指标")
            
        except Exception as e:
            logger.error(f"计算技术指标时出错: {e}")
        
        return df
    
    def _ensure_float64(self, data):
        """确保数据是float64类型"""
        if data.dtype != np.float64:
            return data.astype(np.float64)
        return data
    
    def calculate_returns(self, data, periods=[1, 5, 10, 20]):
        """
        计算收益率
        
        Args:
            data: 包含价格数据的DataFrame
            periods: 收益率计算周期列表
            
        Returns:
            pandas.DataFrame: 添加了收益率的数据
        """
        if data is None or data.empty:
            return data
            
        df = data.copy()
        
        for period in periods:
            df[f'return_{period}d'] = df['close'].pct_change(period)
            df[f'log_return_{period}d'] = np.log(df['close'] / df['close'].shift(period))
        
        # 波动率计算
        df['volatility_5d'] = df['return_1d'].rolling(window=5).std() * np.sqrt(252)
        df['volatility_20d'] = df['return_1d'].rolling(window=20).std() * np.sqrt(252)
        
        return df
    
    def generate_signals(self, data):
        """
        生成交易信号（基于移动平均线交叉）
        
        Args:
            data: 包含技术指标的数据
            
        Returns:
            pandas.DataFrame: 添加了交易信号的数据
        """
        if data is None or data.empty:
            return data
            
        df = data.copy()
        
        # 移动平均线交叉信号
        df['MA_signal'] = 0
        # 5日线上穿20日线：买入信号（1）
        df.loc[(df['MA5'].shift(1) <= df['MA20'].shift(1)) & 
               (df['MA5'] > df['MA20']), 'MA_signal'] = 1
        # 5日线下穿20日线：卖出信号（-1）
        df.loc[(df['MA5'].shift(1) >= df['MA20'].shift(1)) & 
               (df['MA5'] < df['MA20']), 'MA_signal'] = -1
        
        # MACD信号
        df['MACD_signal'] = 0
        df.loc[(df['MACD'].shift(1) <= df['MACD_signal'].shift(1)) & 
               (df['MACD'] > df['MACD_signal']), 'MACD_signal'] = 1
        df.loc[(df['MACD'].shift(1) >= df['MACD_signal'].shift(1)) & 
               (df['MACD'] < df['MACD_signal']), 'MACD_signal'] = -1
        
        # RSI超买超卖信号
        df['RSI_signal'] = 0
        df.loc[df['RSI12'] < 30, 'RSI_signal'] = 1  # 超卖，买入
        df.loc[df['RSI12'] > 70, 'RSI_signal'] = -1  # 超买，卖出
        
        # 综合信号（简单加权）
        df['composite_signal'] = (
            df['MA_signal'] * 0.4 + 
            df['MACD_signal'] * 0.3 + 
            df['RSI_signal'] * 0.3
        )
        
        # 生成最终交易信号（阈值过滤）
        df['final_signal'] = 0
        df.loc[df['composite_signal'] > 0.3, 'final_signal'] = 1
        df.loc[df['composite_signal'] < -0.3, 'final_signal'] = -1
        
        return df
    
    def get_statistical_summary(self, data):
        """
        获取统计摘要
        
        Args:
            data: 包含价格和指标的数据
            
        Returns:
            dict: 统计摘要信息
        """
        if data is None or data.empty:
            return {}
        
        summary = {
            'price_summary': {
                'start_price': data['close'].iloc[0],
                'end_price': data['close'].iloc[-1],
                'price_change': data['close'].iloc[-1] - data['close'].iloc[0],
                'price_change_pct': (data['close'].iloc[-1] - data['close'].iloc[0]) / data['close'].iloc[0] * 100,
                'max_price': data['high'].max(),
                'min_price': data['low'].min(),
                'avg_price': data['close'].mean()
            },
            'volume_summary': {
                'avg_volume': data['volume'].mean(),
                'max_volume': data['volume'].max(),
                'min_volume': data['volume'].min()
            },
            'return_summary': {
                'total_return': data['close'].iloc[-1] / data['close'].iloc[0] - 1,
                'volatility': data['return_1d'].std() * np.sqrt(252) if 'return_1d' in data.columns else 0,
                'sharpe_ratio': None  # 将在回测中计算
            }
        }
        
        # 计算夏普比率（如果有收益率数据）
        if 'return_1d' in data.columns:
            excess_returns = data['return_1d'].dropna() - 0.03/252  # 假设无风险利率3%
            if len(excess_returns) > 0:
                summary['return_summary']['sharpe_ratio'] = excess_returns.mean() / excess_returns.std() * np.sqrt(252)
        
        return summary