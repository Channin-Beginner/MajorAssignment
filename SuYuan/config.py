# SuYuan/config.py
import os
from pathlib import Path
from dotenv import load_dotenv
from loguru import logger

# 加载环境变量
load_dotenv()

class Config:
    """系统配置文件 - 修复版本"""
    
    # 项目路径配置
    BASE_DIR = Path(__file__).parent.parent
    DATA_DIR = BASE_DIR / "data"
    CACHE_DIR = BASE_DIR / "cache"
    
    # 创建必要的目录
    DATA_DIR.mkdir(exist_ok=True)
    CACHE_DIR.mkdir(exist_ok=True)
    
    # API配置
    @classmethod
    def get_api_key(cls, key_name: str) -> str:
        """安全获取API密钥"""
        value = os.getenv(key_name)
        if not value:
            logger.warning(f"环境变量 {key_name} 未设置")
        return value or ""
    
    # 豆包模型配置
    @property
    def ARK_API_KEY(self):
        return self.get_api_key("ARK_API_KEY")
    
    @property
    def ARK_BASE_URL(self):
        return os.getenv("ARK_BASE_URL", "https://ark.cn-beijing.volces.com/api/v3")
    
    @property
    def ARK_MODEL(self):
        return os.getenv("ARK_MODEL", "doubao-seed-1-6-flash-250715")
    
    # 搜索配置
    @property
    def SERPER_API_KEY(self):
        return self.get_api_key("SERPER_API_KEY")
    
    @property
    def SERPER_BASE_URL(self):
        # 确保URL格式正确
        base_url = os.getenv("SERPER_BASE_URL", "https://google.serper.dev")
        if not base_url.startswith(('http://', 'https://')):
            base_url = f"https://{base_url}"
        return base_url.rstrip('/')
    
    # 模型配置
    DEFAULT_MODEL = "豆包-Seed-1.6"
    BACKUP_MODELS = []  # 暂时不设置备用模型
    
    # 搜索配置
    MAX_SEARCH_RESULTS = 15
    MAX_RECURSION_DEPTH = 3
    SEARCH_TIMEOUT = 30
    
    # 前端配置
    PAGE_TITLE = "新闻溯源与因果分析系统（豆包模型）"
    PAGE_ICON = "🔍"
    DEFAULT_QUERY = "蔡徐坤为什么被叫做鸡哥"
    
    # 显示配置
    MAX_NEWS_DISPLAY = 10
    NEWS_DISPLAY_COLUMNS = ["标题", "来源", "重要性", "摘要"]
    

    @staticmethod
    def get_ark_api_key():
        return os.getenv("ARK_API_KEY")
    
    @staticmethod
    def get_ark_base_url():
        return os.getenv("ARK_BASE_URL")
    
    @staticmethod
    def get_ark_model():
        """获取豆包模型名称"""
        return os.getenv("ARK_MODEL")
    
    @classmethod
    def get_ark_config(cls):
        """获取完整的豆包配置"""
        return {
            "api_key": cls.get_ark_api_key(),
            "base_url": cls.get_ark_base_url(),
            "model": cls.get_ark_model()
        }
    
    @classmethod
    def validate_config(cls) -> bool:
        """验证配置完整性 - 宽松版本"""
        missing_vars = []
        
        # 只验证必要的API密钥
        if not os.getenv("SERPER_API_KEY"):
            missing_vars.append("SERPER_API_KEY")
        
        if missing_vars:
            print(f"⚠️ 警告: 缺少环境变量: {', '.join(missing_vars)}")
            # 这里不抛出异常，让应用可以启动
            return False
        
        # 打印配置状态
        print("🔧 配置状态:")
        print(f"  - SERPER_API_KEY: {'✅ 已设置' if os.getenv('SERPER_API_KEY') else '❌ 未设置'}")
        print(f"  - ARK_API_KEY: {'✅ 已设置' if os.getenv('ARK_API_KEY') else '❌ 未设置'}")
        print(f"  - 豆包模型: {os.getenv('ARK_MODEL', 'doubao-seed-1-6-flash-250715')}")
        
        return True