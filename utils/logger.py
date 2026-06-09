"""
Logger Module

Sets up Python's logging library for the Tri-Sector Antenna Coverage Optimizer.
Provides a configured logger instance for consistent logging across the application.
"""

import logging
import sys
from pathlib import Path


def setup_logger(name: str = "tri_sector_analyzer", log_level: int = logging.INFO) -> logging.Logger:
    """
    Set up and configure a logger for the application.

    Parameters
    ----------
    name : str
        Name of the logger (default: 'tri_sector_analyzer')
    log_level : int
        Logging level (default: logging.INFO)

    Returns
    -------
    logging.Logger
        Configured logger instance
    """
    logger = logging.getLogger(name)
    
    # Avoid adding handlers if logger is already configured
    if logger.hasHandlers():
        return logger
    
    logger.setLevel(log_level)
    
    # Create formatter
    formatter = logging.Formatter(
        fmt="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )
    
    # Console handler (stdout for info/debug, stderr for warnings/errors)
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(log_level)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    # Optional: File handler
    log_dir = Path("logs")
    log_dir.mkdir(exist_ok=True)
    file_handler = logging.FileHandler(log_dir / "tri_sector_analyzer.log")
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
    
    return logger


# Default logger instance for the application
logger = setup_logger()
