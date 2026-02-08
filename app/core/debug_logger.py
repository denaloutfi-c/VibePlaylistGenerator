import json
import os
from datetime import datetime
from app.core.logger import logger

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DEBUG_DIR = os.path.join(PROJECT_ROOT, "debug")

def save_debug_log(name, data):
    if not os.path.exists(DEBUG_DIR):
        os.makedirs(DEBUG_DIR)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{name}_{timestamp}.json"
    filepath = os.path.join(DEBUG_DIR, filename)
    
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)
    
    logger.info(f"Debug log saved: {filepath}")
    return filepath
