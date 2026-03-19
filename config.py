import os
from dotenv import load_dotenv
from pathlib import Path

load_dotenv()

class Config:
    """配置管理类"""
    BASE_DIR = Path(__file__).parent
    LOGS_DIR = BASE_DIR / "logs"
    LOGS_DIR.mkdir(exist_ok=True)

    # 数据目录
    DATA_DIR = BASE_DIR / "data"
    DATA_DIR.mkdir(exist_ok=True)

    # 浏览器状态保存路径
    BROWSER_STATE_PATH = DATA_DIR / "browser_state"

    # AI配置
    ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")

    # 用户配置
    USERNAME = os.getenv("USERNAME")
    PASSWORD = os.getenv("PASSWORD")

    # 浏览器配置
    BROWSER_TYPE = os.getenv("BROWSER_TYPE", "chromium")
    HEADLESS = os.getenv("HEADLESS", "false").lower() == "true"
    PAGE_TIMEOUT = int(os.getenv("PAGE_TIMEOUT", "30000"))

    # 发布配置
    POST_LANGUAGE = os.getenv("POST_LANGUAGE", "zh-CN")

    # 定时配置
    SCHEDULE_TIME = os.getenv("SCHEDULE_TIME", "09:00")  # 默认早上9点发布

config = Config()
