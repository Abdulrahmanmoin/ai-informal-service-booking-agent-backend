import logging
import sys
from pathlib import Path

# Automatically create a "logs" directory if it doesn't exist
Path("logs").mkdir(exist_ok=True)

def setup_logger(name: str = "hackathon_app"):
    logger = logging.getLogger(name)
    logger.setLevel(logging.INFO)

    # Prevent duplicate logs if this function is called multiple times
    if logger.hasHandlers():
        logger.handlers.clear()

    # 1. Console Handler (Outputs to your terminal)
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)

    # 2. File Handler (Saves to a file for debugging later)
    file_handler = logging.FileHandler("logs/app.log", mode="a")
    file_handler.setLevel(logging.INFO)

    # 3. Standardized Formatting
    # Includes logger name and process ID to distinguish between FastAPI and Celery logs
    formatter = logging.Formatter(
        "%(asctime)s - %(levelname)s - [%(name)s] - [%(process)d] - [%(filename)s:%(lineno)d] - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )
    
    console_handler.setFormatter(formatter)
    file_handler.setFormatter(formatter)

    # Attach handlers
    logger.addHandler(console_handler)
    logger.addHandler(file_handler)

    return logger

# Create a default logger instance to easily import anywhere
logger = setup_logger()
