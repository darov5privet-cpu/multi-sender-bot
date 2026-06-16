import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    # Telegram
    TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
    TELEGRAM_CHANNEL_ID = os.getenv("TELEGRAM_CHANNEL_ID")
    
    # VK
    VK_TOKEN = os.getenv("VK_TOKEN")
    VK_GROUP_ID = os.getenv("VK_GROUP_ID")
    
    # MAX
    MAX_TOKEN = os.getenv("MAX_TOKEN")
    MAX_CHANNEL_ID = os.getenv("MAX_CHANNEL_ID")
    
    # Дополнительно: список разрешенных пользователей (через запятую)
    ALLOWED_USERS = os.getenv("ALLOWED_USERS", "")
    
    @staticmethod
    def validate():
        required = [
            "TELEGRAM_TOKEN", "TELEGRAM_CHANNEL_ID",
            "VK_TOKEN", "VK_GROUP_ID",
            "MAX_TOKEN", "MAX_CHANNEL_ID"
        ]
        missing = [var for var in required if not getattr(Config, var)]
        if missing:
            raise ValueError(f"❌ Отсутствуют переменные: {', '.join(missing)}")
        print("✅ Все переменные окружения загружены")
