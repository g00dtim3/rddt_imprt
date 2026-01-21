"""
Configuration management for Reddit enrichment tool.
"""
import os
from pathlib import Path
from typing import Optional
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


class Config:
    """Application configuration."""

    # Application paths
    BASE_DIR = Path(__file__).parent.parent
    DATA_DIR = Path.home() / ".reddit_enricher"
    CACHE_DIR = DATA_DIR / "cache"
    JOBS_DIR = DATA_DIR / "jobs"

    # Cache settings
    CACHE_DB_PATH = DATA_DIR / "cache.db"
    CACHE_TTL = int(os.getenv("ENRICHER_CACHE_TTL", 86400))  # 24 hours default

    # Reddit API settings
    REDDIT_CLIENT_ID = os.getenv("REDDIT_CLIENT_ID", "")
    REDDIT_CLIENT_SECRET = os.getenv("REDDIT_CLIENT_SECRET", "")
    REDDIT_USER_AGENT = os.getenv("REDDIT_USER_AGENT", "RedditEnricher/1.0")

    # Rate limiting
    REQUESTS_PER_MINUTE = int(os.getenv("REQUESTS_PER_MINUTE", 60))
    BATCH_SIZE = int(os.getenv("ENRICHER_BATCH_SIZE", 100))

    # Processing settings
    CHECKPOINT_INTERVAL = int(os.getenv("ENRICHER_CHECKPOINT_INTERVAL", 100))
    MAX_RETRIES = int(os.getenv("MAX_RETRIES", 3))
    RETRY_DELAY = float(os.getenv("RETRY_DELAY", 2.0))  # seconds

    # Brandwatch file settings
    BRANDWATCH_METADATA_ROWS = 9  # Number of metadata rows before header
    BRANDWATCH_HEADER_ROW = 10    # Row index for headers (1-indexed)
    BRANDWATCH_DATA_START_ROW = 11  # First data row (1-indexed)

    # File upload limits
    MAX_UPLOAD_SIZE_MB = 500

    # Feature flags
    ENABLE_AUTHOR_KARMA = True
    ENABLE_SUBREDDIT_SUBSCRIBERS = True
    ENABLE_CACHING = True

    @classmethod
    def ensure_directories(cls):
        """Ensure all required directories exist."""
        cls.DATA_DIR.mkdir(parents=True, exist_ok=True)
        cls.CACHE_DIR.mkdir(parents=True, exist_ok=True)
        cls.JOBS_DIR.mkdir(parents=True, exist_ok=True)

    @classmethod
    def has_reddit_credentials(cls) -> bool:
        """Check if Reddit API credentials are configured."""
        return bool(cls.REDDIT_CLIENT_ID and cls.REDDIT_CLIENT_SECRET)

    @classmethod
    def set_reddit_credentials(cls, client_id: str, client_secret: str, user_agent: str):
        """Set Reddit API credentials."""
        cls.REDDIT_CLIENT_ID = client_id
        cls.REDDIT_CLIENT_SECRET = client_secret
        cls.REDDIT_USER_AGENT = user_agent

    @classmethod
    def get_job_dir(cls, job_id: str) -> Path:
        """Get directory for a specific job."""
        job_dir = cls.JOBS_DIR / job_id
        job_dir.mkdir(parents=True, exist_ok=True)
        return job_dir


# Initialize directories on import
Config.ensure_directories()
