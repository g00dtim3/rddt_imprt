"""
Data models for Reddit enrichment.
"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, Dict, Any
from enum import Enum


class EnrichmentStatus(Enum):
    """Status of enrichment for a row."""
    SUCCESS = "success"
    DELETED_POST = "deleted_post"
    DELETED_COMMENT = "deleted_comment"
    PRIVATE_SUBREDDIT = "private_subreddit"
    BANNED_SUBREDDIT = "banned_subreddit"
    SUSPENDED_AUTHOR = "suspended_author"
    INVALID_URL = "invalid_url"
    ERROR = "error"
    PENDING = "pending"


class RedditContentType(Enum):
    """Type of Reddit content."""
    POST = "post"
    COMMENT = "comment"


@dataclass
class RedditURL:
    """Parsed Reddit URL."""
    url: str
    subreddit: Optional[str] = None
    post_id: Optional[str] = None
    comment_id: Optional[str] = None
    is_comment: bool = False
    is_valid: bool = True
    error_message: Optional[str] = None

    @property
    def content_type(self) -> RedditContentType:
        """Get the content type."""
        return RedditContentType.COMMENT if self.is_comment else RedditContentType.POST


@dataclass
class RedditPost:
    """Reddit post data."""
    id: str
    title: str
    selftext: str
    score: int
    upvote_ratio: float
    num_comments: int
    created_utc: float
    author: str
    permalink: str
    subreddit: str
    subreddit_subscribers: int
    url: str
    is_self: bool
    link_flair_text: Optional[str] = None
    author_flair_text: Optional[str] = None

    @property
    def created_date(self) -> datetime:
        """Convert Unix timestamp to datetime."""
        return datetime.fromtimestamp(self.created_utc)


@dataclass
class RedditComment:
    """Reddit comment data."""
    id: str
    body: str
    score: int
    created_utc: float
    author: str
    permalink: str
    parent_id: str
    link_id: str  # The post ID this comment belongs to
    subreddit: str

    @property
    def created_date(self) -> datetime:
        """Convert Unix timestamp to datetime."""
        return datetime.fromtimestamp(self.created_utc)


@dataclass
class AuthorData:
    """Reddit author/user data."""
    username: str
    link_karma: int
    comment_karma: int
    created_utc: float
    is_suspended: bool = False

    @property
    def total_karma(self) -> int:
        """Total karma (link + comment)."""
        return self.link_karma + self.comment_karma


@dataclass
class EnrichedRow:
    """Enriched row with Reddit data."""
    row_index: int
    original_url: str
    status: EnrichmentStatus
    error_message: Optional[str] = None

    # Reddit data
    post_data: Optional[RedditPost] = None
    comment_data: Optional[RedditComment] = None
    author_data: Optional[AuthorData] = None

    # Metadata
    enrichment_timestamp: datetime = field(default_factory=datetime.now)
    cache_hit: bool = False

    @property
    def is_success(self) -> bool:
        """Check if enrichment was successful."""
        return self.status == EnrichmentStatus.SUCCESS


@dataclass
class ProcessingStats:
    """Statistics for processing run."""
    total_rows: int = 0
    processed_rows: int = 0
    successful: int = 0
    deleted_posts: int = 0
    deleted_comments: int = 0
    private_subreddits: int = 0
    banned_subreddits: int = 0
    invalid_urls: int = 0
    errors: int = 0
    cache_hits: int = 0
    api_calls: int = 0
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None

    @property
    def success_rate(self) -> float:
        """Calculate success rate."""
        if self.processed_rows == 0:
            return 0.0
        return (self.successful / self.processed_rows) * 100

    @property
    def cache_hit_rate(self) -> float:
        """Calculate cache hit rate."""
        if self.processed_rows == 0:
            return 0.0
        return (self.cache_hits / self.processed_rows) * 100

    @property
    def elapsed_time(self) -> Optional[float]:
        """Calculate elapsed time in seconds."""
        if self.start_time is None:
            return None
        end = self.end_time or datetime.now()
        return (end - self.start_time).total_seconds()


@dataclass
class FileAnalysis:
    """Analysis of uploaded file."""
    total_rows: int
    reddit_urls_found: int
    unique_posts: int
    unique_comments: int
    invalid_urls: int
    url_column: str
    sample_urls: list[str] = field(default_factory=list)
    estimated_time_min: int = 0
    estimated_time_max: int = 0

    @property
    def has_reddit_urls(self) -> bool:
        """Check if file contains Reddit URLs."""
        return self.reddit_urls_found > 0
