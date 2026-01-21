"""
Reddit URL parsing utilities.
"""
import re
from typing import Optional
from urllib.parse import urlparse
from core.models import RedditURL


class RedditURLParser:
    """Parser for Reddit URLs."""

    # Regex patterns for Reddit URLs
    POST_PATTERN = re.compile(
        r'reddit\.com/r/([^/]+)/comments/([^/]+)(?:/([^/]+))?/?$'
    )
    COMMENT_PATTERN = re.compile(
        r'reddit\.com/r/([^/]+)/comments/([^/]+)/[^/]+/([^/]+)/?$'
    )

    @classmethod
    def parse(cls, url: str) -> RedditURL:
        """
        Parse a Reddit URL and extract components.

        Args:
            url: Reddit URL to parse

        Returns:
            RedditURL object with parsed components
        """
        if not url or not isinstance(url, str):
            return RedditURL(
                url=url or "",
                is_valid=False,
                error_message="Invalid or empty URL"
            )

        # Normalize URL
        url = url.strip()
        if not url.startswith(('http://', 'https://')):
            url = 'https://' + url

        try:
            parsed = urlparse(url)
            if 'reddit.com' not in parsed.netloc:
                return RedditURL(
                    url=url,
                    is_valid=False,
                    error_message="Not a Reddit URL"
                )

            path = parsed.path
            if parsed.query:
                # Remove query parameters for matching
                full_path = path
            else:
                full_path = path

            # Try to match comment pattern first (more specific)
            comment_match = cls.COMMENT_PATTERN.search(full_path)
            if comment_match:
                subreddit, post_id, comment_id = comment_match.groups()
                return RedditURL(
                    url=url,
                    subreddit=subreddit,
                    post_id=post_id,
                    comment_id=comment_id,
                    is_comment=True,
                    is_valid=True
                )

            # Try to match post pattern
            post_match = cls.POST_PATTERN.search(full_path)
            if post_match:
                subreddit, post_id, _ = post_match.groups()
                return RedditURL(
                    url=url,
                    subreddit=subreddit,
                    post_id=post_id,
                    is_comment=False,
                    is_valid=True
                )

            return RedditURL(
                url=url,
                is_valid=False,
                error_message="URL format not recognized"
            )

        except Exception as e:
            return RedditURL(
                url=url,
                is_valid=False,
                error_message=f"Parse error: {str(e)}"
            )

    @classmethod
    def extract_post_id(cls, url: str) -> Optional[str]:
        """Extract post ID from URL."""
        parsed = cls.parse(url)
        return parsed.post_id if parsed.is_valid else None

    @classmethod
    def extract_comment_id(cls, url: str) -> Optional[str]:
        """Extract comment ID from URL."""
        parsed = cls.parse(url)
        return parsed.comment_id if parsed.is_valid and parsed.is_comment else None

    @classmethod
    def is_reddit_url(cls, url: str) -> bool:
        """Check if URL is a valid Reddit URL."""
        return cls.parse(url).is_valid


def parse_reddit_url(url: str) -> RedditURL:
    """
    Convenience function to parse a Reddit URL.

    Args:
        url: Reddit URL to parse

    Returns:
        RedditURL object with parsed components
    """
    return RedditURLParser.parse(url)
