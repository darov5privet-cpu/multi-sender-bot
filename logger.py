import logging
from datetime import datetime

def setup_logger():
    """Настройка логирования в файл и консоль"""
    logger = logging.getLogger("MultiSender")
    logger.setLevel(logging.INFO)
    
    # Формат логов
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # Консольный вывод
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    # Запись в файл
    file_handler = logging.FileHandler(f"logs_{datetime.now().strftime('%Y%m%d')}.log")
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
    
    return logger

logger = setup_logger()
