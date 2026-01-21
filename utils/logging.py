"""
Logging utilities for Reddit enrichment.
"""
import logging
from pathlib import Path
from datetime import datetime
from core.config import Config


def setup_logger(name: str = "reddit_enricher") -> logging.Logger:
    """
    Set up logger for the application.

    Args:
        name: Logger name

    Returns:
        Configured logger
    """
    logger = logging.getLogger(name)
    logger.setLevel(logging.INFO)

    # Create logs directory if it doesn't exist
    log_dir = Config.DATA_DIR / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)

    # File handler
    log_file = log_dir / f"enricher_{datetime.now().strftime('%Y%m%d')}.log"
    file_handler = logging.FileHandler(log_file)
    file_handler.setLevel(logging.INFO)

    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)

    # Formatter
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    file_handler.setFormatter(formatter)
    console_handler.setFormatter(formatter)

    # Add handlers if not already added
    if not logger.handlers:
        logger.addHandler(file_handler)
        logger.addHandler(console_handler)

    return logger


class ActivityLogger:
    """Logger for tracking enrichment activities."""

    def __init__(self, max_entries: int = 100):
        """
        Initialize activity logger.

        Args:
            max_entries: Maximum number of entries to keep in memory
        """
        self.max_entries = max_entries
        self.entries = []

    def log(self, message: str, level: str = "info"):
        """
        Log an activity.

        Args:
            message: Log message
            level: Log level (info, warning, error, success)
        """
        entry = {
            'timestamp': datetime.now(),
            'message': message,
            'level': level
        }

        self.entries.append(entry)

        # Keep only the most recent entries
        if len(self.entries) > self.max_entries:
            self.entries = self.entries[-self.max_entries:]

    def get_recent(self, count: int = 10) -> list:
        """
        Get recent log entries.

        Args:
            count: Number of entries to return

        Returns:
            List of recent log entries
        """
        return self.entries[-count:]

    def clear(self):
        """Clear all log entries."""
        self.entries = []
