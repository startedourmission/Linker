"""
Logging utility for SNS Automation Toolkit
Provides centralized logging configuration.
"""

import logging
import sys
from pathlib import Path
from typing import Optional


class Logger:
    """Centralized logger for the application."""

    _instance = None
    _initialized = False

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if not self._initialized:
            self._setup_logging()
            Logger._initialized = True

    def _setup_logging(
        self,
        log_file: Optional[str] = "sns_toolkit.log",
        level: int = logging.INFO
    ) -> None:
        """
        Setup logging configuration.

        Args:
            log_file: Path to log file
            level: Logging level
        """
        # Create formatter
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )

        # Setup root logger
        root_logger = logging.getLogger()
        root_logger.setLevel(level)

        # Remove existing handlers
        root_logger.handlers = []

        # Console handler
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(level)
        console_handler.setFormatter(formatter)
        root_logger.addHandler(console_handler)

        # File handler
        if log_file:
            try:
                file_handler = logging.FileHandler(log_file, encoding='utf-8')
                file_handler.setLevel(level)
                file_handler.setFormatter(formatter)
                root_logger.addHandler(file_handler)
            except Exception as e:
                root_logger.warning(f"Could not create log file: {e}")

    @staticmethod
    def get_logger(name: str) -> logging.Logger:
        """
        Get a logger instance.

        Args:
            name: Logger name (typically __name__ of the module)

        Returns:
            Logger instance
        """
        return logging.getLogger(name)


def get_logger(name: str) -> logging.Logger:
    """
    Convenience function to get a logger.

    Args:
        name: Logger name

    Returns:
        Logger instance
    """
    Logger()  # Ensure logger is initialized
    return logging.getLogger(name)


if __name__ == "__main__":
    # Test logger
    logger = get_logger(__name__)
    logger.info("Logger initialized successfully")
    logger.debug("Debug message")
    logger.warning("Warning message")
    logger.error("Error message")
