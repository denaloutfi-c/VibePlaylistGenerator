import logging
import sys
from logging.handlers import RotatingFileHandler
from datetime import datetime
import os

def setup_logger(name: str = "vibe", log_level: int = logging.INFO) -> logging.Logger:
    """
    logger with console and file handlers.
    """
    logger = logging.getLogger(name)
    
   
    if logger.handlers:
        return logger

    logger.setLevel(log_level)

   
    log_dir = "logs"
    if not os.path.exists(log_dir):
        os.makedirs(log_dir)

   
    formatter = logging.Formatter(
        '[%(asctime)s] %(levelname)s [%(name)s.%(funcName)s:%(lineno)d] %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )

    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    
    log_file = os.path.join(log_dir, f"{name}_{datetime.now().strftime('%Y%m%d')}.log")
    file_handler = RotatingFileHandler(log_file, maxBytes=10*1024*1024, backupCount=5, encoding='utf-8')
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    return logger


logger = setup_logger()
