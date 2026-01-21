"""
Reddit API client with PRAW, batch fetching, and rate limiting.
"""
import time
from collections import deque
from typing import List, Dict, Optional, Any
import praw
from praw.exceptions import PRAWException
from prawcore.exceptions import (
    NotFound, Forbidden, RequestException, ServerError, ResponseException
)
from core.config import Config
from core.models import RedditPost, RedditComment, AuthorData, EnrichmentStatus
from core.cache import RedditCache


class RedditRateLimiter:
    """Manages Reddit API rate limits."""

    def __init__(self, requests_per_minute: int = 60):
        """
        Initialize rate limiter.

        Args:
            requests_per_minute: Maximum requests per minute
        """
        self.rpm = requests_per_minute
        self.window = deque(maxlen=requests_per_minute)

    def wait_if_needed(self):
        """Block if we would exceed rate limit."""
        now = time.time()

        # Remove requests older than 60 seconds
        while self.window and self.window[0] < now - 60:
            self.window.popleft()

        if len(self.window) >= self.rpm:
            sleep_time = 60 - (now - self.window[0])
            if sleep_time > 0:
                time.sleep(sleep_time)

        self.window.append(time.time())


class RedditClient:
    """Reddit API client with optimization features."""

    def __init__(
        self,
        client_id: str,
        client_secret: str,
        user_agent: str,
        cache: Optional[RedditCache] = None,
        requests_per_minute: int = None
    ):
        """
        Initialize Reddit client.

        Args:
            client_id: Reddit app client ID
            client_secret: Reddit app client secret
            user_agent: User agent string
            cache: Cache instance (optional)
            requests_per_minute: Rate limit (optional)
        """
        self.reddit = praw.Reddit(
            client_id=client_id,
            client_secret=client_secret,
            user_agent=user_agent
        )
        self.cache = cache or RedditCache()
        self.rate_limiter = RedditRateLimiter(
            requests_per_minute or Config.REQUESTS_PER_MINUTE
        )
        self.batch_size = Config.BATCH_SIZE

    def test_connection(self) -> tuple[bool, Optional[str]]:
        """
        Test Reddit API connection.

        Returns:
            Tuple of (success, error_message)
        """
        try:
            self.reddit.user.me()
            return True, None
        except Exception as e:
            return False, str(e)

    def fetch_post(self, post_id: str, use_cache: bool = True) -> tuple[Optional[RedditPost], EnrichmentStatus, Optional[str]]:
        """
        Fetch a single post.

        Args:
            post_id: Reddit post ID
            use_cache: Whether to use cache

        Returns:
            Tuple of (post_data, status, error_message)
        """
        # Check cache first
        if use_cache and Config.ENABLE_CACHING:
            cached = self.cache.get_post(post_id)
            if cached:
                try:
                    return (
                        RedditPost(**cached),
                        EnrichmentStatus.SUCCESS,
                        None
                    )
                except Exception:
                    pass  # Cache corrupted, fetch fresh

        # Fetch from API
        self.rate_limiter.wait_if_needed()

        try:
            submission = self.reddit.submission(id=post_id)

            # Access attributes to trigger fetch
            _ = submission.title

            # Check if deleted
            if submission.author is None or str(submission.author) == '[deleted]':
                return None, EnrichmentStatus.DELETED_POST, "Post was deleted"

            # Extract data
            post_data = RedditPost(
                id=submission.id,
                title=submission.title,
                selftext=submission.selftext or "",
                score=submission.score,
                upvote_ratio=submission.upvote_ratio,
                num_comments=submission.num_comments,
                created_utc=submission.created_utc,
                author=str(submission.author),
                permalink=f"https://reddit.com{submission.permalink}",
                subreddit=str(submission.subreddit.display_name),
                subreddit_subscribers=submission.subreddit.subscribers or 0,
                url=submission.url,
                is_self=submission.is_self,
                link_flair_text=submission.link_flair_text,
                author_flair_text=submission.author_flair_text
            )

            # Cache the result
            if use_cache and Config.ENABLE_CACHING:
                self.cache.set_post(post_id, post_data.__dict__)

            return post_data, EnrichmentStatus.SUCCESS, None

        except NotFound:
            return None, EnrichmentStatus.DELETED_POST, "Post not found"
        except Forbidden:
            return None, EnrichmentStatus.PRIVATE_SUBREDDIT, "Subreddit is private or banned"
        except (RequestException, ServerError, ResponseException) as e:
            return None, EnrichmentStatus.ERROR, f"API error: {str(e)}"
        except Exception as e:
            return None, EnrichmentStatus.ERROR, f"Unexpected error: {str(e)}"

    def fetch_posts_batch(self, post_ids: List[str], use_cache: bool = True) -> Dict[str, tuple]:
        """
        Fetch multiple posts in batches.

        Args:
            post_ids: List of post IDs
            use_cache: Whether to use cache

        Returns:
            Dictionary mapping post_id to (post_data, status, error_message)
        """
        results = {}
        uncached_ids = []

        # Check cache first
        if use_cache and Config.ENABLE_CACHING:
            for post_id in post_ids:
                cached = self.cache.get_post(post_id)
                if cached:
                    try:
                        results[post_id] = (
                            RedditPost(**cached),
                            EnrichmentStatus.SUCCESS,
                            None
                        )
                    except Exception:
                        uncached_ids.append(post_id)
                else:
                    uncached_ids.append(post_id)
        else:
            uncached_ids = post_ids.copy()

        # Batch fetch uncached posts
        for i in range(0, len(uncached_ids), self.batch_size):
            batch = uncached_ids[i:i + self.batch_size]
            fullnames = [f"t3_{pid}" for pid in batch]

            self.rate_limiter.wait_if_needed()

            try:
                submissions = self.reddit.info(fullnames=fullnames)

                for submission in submissions:
                    try:
                        # Check if deleted
                        if submission.author is None or str(submission.author) == '[deleted]':
                            results[submission.id] = (
                                None,
                                EnrichmentStatus.DELETED_POST,
                                "Post was deleted"
                            )
                            continue

                        post_data = RedditPost(
                            id=submission.id,
                            title=submission.title,
                            selftext=submission.selftext or "",
                            score=submission.score,
                            upvote_ratio=submission.upvote_ratio,
                            num_comments=submission.num_comments,
                            created_utc=submission.created_utc,
                            author=str(submission.author),
                            permalink=f"https://reddit.com{submission.permalink}",
                            subreddit=str(submission.subreddit.display_name),
                            subreddit_subscribers=submission.subreddit.subscribers or 0,
                            url=submission.url,
                            is_self=submission.is_self,
                            link_flair_text=submission.link_flair_text,
                            author_flair_text=submission.author_flair_text
                        )

                        # Cache the result
                        if use_cache and Config.ENABLE_CACHING:
                            self.cache.set_post(submission.id, post_data.__dict__)

                        results[submission.id] = (
                            post_data,
                            EnrichmentStatus.SUCCESS,
                            None
                        )

                    except Exception as e:
                        results[submission.id] = (
                            None,
                            EnrichmentStatus.ERROR,
                            f"Error processing post: {str(e)}"
                        )

            except Exception as e:
                # Mark all posts in batch as errors
                for post_id in batch:
                    if post_id not in results:
                        results[post_id] = (
                            None,
                            EnrichmentStatus.ERROR,
                            f"Batch fetch error: {str(e)}"
                        )

        # Mark any remaining posts as not found
        for post_id in uncached_ids:
            if post_id not in results:
                results[post_id] = (
                    None,
                    EnrichmentStatus.DELETED_POST,
                    "Post not found"
                )

        return results

    def fetch_comment(self, comment_id: str, use_cache: bool = True) -> tuple[Optional[RedditComment], EnrichmentStatus, Optional[str]]:
        """
        Fetch a single comment.

        Args:
            comment_id: Reddit comment ID
            use_cache: Whether to use cache

        Returns:
            Tuple of (comment_data, status, error_message)
        """
        # Check cache first
        if use_cache and Config.ENABLE_CACHING:
            cached = self.cache.get_comment(comment_id)
            if cached:
                try:
                    return (
                        RedditComment(**cached),
                        EnrichmentStatus.SUCCESS,
                        None
                    )
                except Exception:
                    pass  # Cache corrupted, fetch fresh

        # Fetch from API
        self.rate_limiter.wait_if_needed()

        try:
            comment = self.reddit.comment(id=comment_id)

            # Access attributes to trigger fetch
            _ = comment.body

            # Check if deleted
            if comment.author is None or str(comment.author) == '[deleted]':
                return None, EnrichmentStatus.DELETED_COMMENT, "Comment was deleted"

            # Extract data
            comment_data = RedditComment(
                id=comment.id,
                body=comment.body,
                score=comment.score,
                created_utc=comment.created_utc,
                author=str(comment.author),
                permalink=f"https://reddit.com{comment.permalink}",
                parent_id=comment.parent_id,
                link_id=comment.link_id,
                subreddit=str(comment.subreddit.display_name)
            )

            # Cache the result
            if use_cache and Config.ENABLE_CACHING:
                self.cache.set_comment(comment_id, comment_data.__dict__)

            return comment_data, EnrichmentStatus.SUCCESS, None

        except NotFound:
            return None, EnrichmentStatus.DELETED_COMMENT, "Comment not found"
        except Forbidden:
            return None, EnrichmentStatus.PRIVATE_SUBREDDIT, "Subreddit is private or banned"
        except (RequestException, ServerError, ResponseException) as e:
            return None, EnrichmentStatus.ERROR, f"API error: {str(e)}"
        except Exception as e:
            return None, EnrichmentStatus.ERROR, f"Unexpected error: {str(e)}"

    def fetch_author_karma(self, username: str, use_cache: bool = True) -> Optional[AuthorData]:
        """
        Fetch author karma.

        Args:
            username: Reddit username
            use_cache: Whether to use cache

        Returns:
            AuthorData or None if error
        """
        # Check cache first
        if use_cache and Config.ENABLE_CACHING:
            cached = self.cache.get_author(username)
            if cached:
                try:
                    return AuthorData(**cached)
                except Exception:
                    pass

        # Fetch from API
        self.rate_limiter.wait_if_needed()

        try:
            redditor = self.reddit.redditor(username)

            # Access attributes to trigger fetch
            _ = redditor.link_karma

            author_data = AuthorData(
                username=username,
                link_karma=redditor.link_karma,
                comment_karma=redditor.comment_karma,
                created_utc=redditor.created_utc,
                is_suspended=False
            )

            # Cache the result
            if use_cache and Config.ENABLE_CACHING:
                self.cache.set_author(username, author_data.__dict__)

            return author_data

        except NotFound:
            # User is suspended or deleted
            return AuthorData(
                username=username,
                link_karma=0,
                comment_karma=0,
                created_utc=0,
                is_suspended=True
            )
        except Exception:
            return None
