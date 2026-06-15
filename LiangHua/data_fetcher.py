# LiangHua/data_fetcher.py
import pandas as pd
import numpy as np
import akshare as ak
import tushare as ts
from datetime import datetime, timedelta
import os
from pathlib import Path
import sys
from loguru import logger

# 添加项目根路径到Python路径
project_root = Path(__file__).parent.parent.parent
sys.path.append(str(project_root))

class DataFetcher:
    """股票数据获取器，支持akshare和tushare双数据源"""
    
    def __init__(self, use_akshare=True):
        """
        初始化数据获取器
        
        Args:
            use_akshare: 是否使用akshare作为主要数据源
        """
        self.use_akshare = use_akshare
        self._init_tushare()
        
    def _init_tushare(self):
        """初始化tushare（备用数据源）"""
        try:
            # 从mira的.env获取tushare token
            from dotenv import load_dotenv
            env_path = project_root / "mira" / ".env"
            load_dotenv(env_path)
            
            tushare_token = os.getenv("TUSHARE_TOKEN")
            if tushare_token:
                ts.set_token(tushare_token)
                self.tushare_available = True
                logger.info("Tushare初始化成功")
            else:
                self.tushare_available = False
                logger.warning("未找到TUSHARE_TOKEN，tushare功能不可用")
        except Exception as e:
            self.tushare_available = False
            logger.warning(f"tushare初始化失败: {e}")
    
    def get_stock_data(self, symbol, start_date, end_date, adjust="qfq"):
        """
        获取股票历史数据
        
        Args:
            symbol: 股票代码（如"000001"）
            start_date: 开始日期（YYYY-MM-DD）
            end_date: 结束日期（YYYY-MM-DD）
            adjust: 复权类型（qfq-前复权, hfq-后复权, 空-不复权）
            
        Returns:
            pandas.DataFrame: 包含OHLCV等数据的DataFrame
        """
        logger.info(f"获取股票数据: {symbol} [{start_date} 到 {end_date}]")
        
        try:
            if self.use_akshare:
                data = self._get_akshare_data(symbol, start_date, end_date, adjust)
            else:
                data = self._get_tushare_data(symbol, start_date, end_date, adjust)
                
            if data is not None and not data.empty:
                data = self._preprocess_data(data, symbol)
                logger.success(f"成功获取 {symbol} 数据，共 {len(data)} 条记录")
                return data
            else:
                logger.error(f"获取 {symbol} 数据失败")
                return None
                
        except Exception as e:
            logger.error(f"获取股票数据时出错: {e}")
            # 尝试备用数据源
            if self.use_akshare and self.tushare_available:
                logger.info("尝试使用tushare作为备用数据源")
                data = self._get_tushare_data(symbol, start_date, end_date, adjust)
                if data is not None:
                    data = self._preprocess_data(data, symbol)
                    return data
            return None
    
    def _get_akshare_data(self, symbol, start_date, end_date, adjust):
        """使用akshare获取数据"""
        try:
            # 转换日期格式为YYYYMMDD
            start_str = start_date.replace("-", "")
            end_str = end_date.replace("-", "")
            
            logger.info(f"使用akshare获取数据: {symbol}, {start_str} 到 {end_str}, 复权: {adjust}")
            
            # 直接使用数字代码（根据test_akshare.py测试，这是正确的方式）
            # 不再添加市场前缀
            symbol_to_use = symbol
            
            # 获取股票数据
            stock_data = ak.stock_zh_a_hist(
                symbol=symbol_to_use,
                period="daily",
                start_date=start_str,
                end_date=end_str,
                adjust=adjust
            )
            
            if stock_data is not None and not stock_data.empty:
                logger.success(f"akshare成功获取 {symbol} 数据，形状: {stock_data.shape}")
                return stock_data
            else:
                logger.warning(f"akshare返回空数据")
                return None
            
        except Exception as e:
            logger.error(f"akshare获取数据失败: {e}")
            return None
    
    def _get_tushare_data(self, symbol, start_date, end_date, adjust):
        """使用tushare获取数据（备用）"""
        if not self.tushare_available:
            return None
            
        try:
            # 转换日期格式
            start_str = start_date.replace("-", "")
            end_str = end_date.replace("-", "")
            
            # 确保tushare pro接口已初始化
            if not hasattr(ts, 'pro_api'):
                ts.set_token(os.getenv("TUSHARE_TOKEN"))
                
            pro = ts.pro_api()
            
            # 转换股票代码格式
            if symbol.startswith('6'):
                ts_code = f"{symbol}.SH"
            else:
                ts_code = f"{symbol}.SZ"
                
            logger.info(f"使用tushare获取数据: {ts_code}, {start_str} 到 {end_str}")
                
            # 获取日线数据
            stock_data = pro.daily(
                ts_code=ts_code,
                start_date=start_str,
                end_date=end_str
            )
            
            if stock_data.empty:
                logger.warning("tushare返回空数据")
                return None
            
            # 获取复权因子
            if adjust != "":
                adj_factor = pro.adj_factor(
                    ts_code=ts_code,
                    start_date=start_str, 
                    end_date=end_str
                )
                if not adj_factor.empty:
                    # 合并复权因子
                    stock_data = stock_data.merge(adj_factor, on=['ts_code', 'trade_date'])
                    
                    # 计算复权价格
                    if adjust == "qfq":  # 前复权
                        stock_data['open'] = stock_data['open'] * stock_data['adj_factor'] / stock_data['adj_factor'].iloc[-1]
                        stock_data['high'] = stock_data['high'] * stock_data['adj_factor'] / stock_data['adj_factor'].iloc[-1]
                        stock_data['low'] = stock_data['low'] * stock_data['adj_factor'] / stock_data['adj_factor'].iloc[-1]
                        stock_data['close'] = stock_data['close'] * stock_data['adj_factor'] / stock_data['adj_factor'].iloc[-1]
            
            logger.success(f"tushare成功获取 {symbol} 数据，形状: {stock_data.shape}")
            return stock_data
            
        except Exception as e:
            logger.error(f"tushare获取数据失败: {e}")
            return None
    
    def _preprocess_data(self, data, symbol):
        """数据预处理"""
        try:
            # 统一列名映射
            column_mapping = {}
            for col in data.columns:
                col_lower = col.lower()
                if 'date' in col_lower or '日期' in col or 'trade_date' in col:
                    column_mapping[col] = 'date'
                elif 'open' in col_lower or '开盘' in col:
                    column_mapping[col] = 'open'
                elif 'close' in col_lower or '收盘' in col:
                    column_mapping[col] = 'close'
                elif 'high' in col_lower or '最高' in col:
                    column_mapping[col] = 'high'
                elif 'low' in col_lower or '最低' in col:
                    column_mapping[col] = 'low'
                elif 'volume' in col_lower or '成交量' in col or 'vol' in col_lower:
                    column_mapping[col] = 'volume'
            
            # 重命名列
            data = data.rename(columns=column_mapping)
            
            # 确保有必要的列
            required_cols = ['date', 'open', 'high', 'low', 'close', 'volume']
            missing_cols = [col for col in required_cols if col not in data.columns]
            if missing_cols:
                logger.error(f"缺少必要列: {missing_cols}")
                logger.info(f"可用列: {list(data.columns)}")
                return None
            
            # 转换日期格式
            data['date'] = pd.to_datetime(data['date'])
            
            # 设置日期索引并排序
            data = data.set_index('date').sort_index()
            
            # 添加股票代码
            data['symbol'] = symbol
            
            # 确保数值列是float类型
            numeric_cols = ['open', 'high', 'low', 'close', 'volume']
            for col in numeric_cols:
                data[col] = pd.to_numeric(data[col], errors='coerce')
            
            # 删除空值
            data = data.dropna()
            
            logger.success(f"数据预处理完成，最终形状: {data.shape}")
            return data
            
        except Exception as e:
            logger.error(f"数据预处理失败: {e}")
            return None
    
    def get_multiple_stocks(self, symbols, start_date, end_date, adjust="qfq"):
        """
        批量获取多只股票数据
        
        Args:
            symbols: 股票代码列表
            start_date: 开始日期
            end_date: 结束日期
            adjust: 复权类型
            
        Returns:
            dict: 股票代码到数据的映射
        """
        results = {}
        for symbol in symbols:
            data = self.get_stock_data(symbol, start_date, end_date, adjust)
            if data is not None:
                results[symbol] = data
            else:
                logger.warning(f"无法获取 {symbol} 的数据")
                
        return results