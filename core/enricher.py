"""
Main enrichment orchestrator.
"""
from datetime import datetime
from typing import List, Callable, Optional, Dict
from collections import defaultdict
from core.models import (
    EnrichedRow, ProcessingStats, EnrichmentStatus, RedditURL
)
from core.reddit_client import RedditClient
from core.url_parser import RedditURLParser
from core.brandwatch_io import BrandwatchFileHandler
from core.config import Config


class RedditEnricher:
    """Main enrichment orchestrator."""

    def __init__(
        self,
        reddit_client: RedditClient,
        file_handler: BrandwatchFileHandler,
        fetch_author_karma: bool = True,
        use_cache: bool = True
    ):
        """
        Initialize enricher.

        Args:
            reddit_client: Reddit API client
            file_handler: File handler
            fetch_author_karma: Whether to fetch author karma
            use_cache: Whether to use caching
        """
        self.reddit_client = reddit_client
        self.file_handler = file_handler
        self.fetch_author_karma = fetch_author_karma
        self.use_cache = use_cache
        self.stats = ProcessingStats()

    def enrich(
        self,
        progress_callback: Optional[Callable[[int, int, ProcessingStats], None]] = None
    ) -> List[EnrichedRow]:
        """
        Enrich all rows in the file.

        Args:
            progress_callback: Optional callback for progress updates
                               Called with (current, total, stats)

        Returns:
            List of enriched rows
        """
        self.stats = ProcessingStats(start_time=datetime.now())

        # Extract URLs from file
        urls = self.file_handler.extract_urls()
        self.stats.total_rows = len(urls)

        if not urls:
            return []

        # Parse all URLs
        parsed_urls: Dict[int, RedditURL] = {}
        for idx, url in urls:
            parsed = RedditURLParser.parse(url)
            parsed_urls[idx] = parsed

        # Group by post ID for optimization
        post_to_rows = defaultdict(list)
        comment_to_rows = defaultdict(list)

        for idx, parsed in parsed_urls.items():
            if not parsed.is_valid:
                self.stats.invalid_urls += 1
                continue

            if parsed.is_comment:
                comment_to_rows[parsed.comment_id].append(idx)
                post_to_rows[parsed.post_id].append(idx)  # Also need parent post
            else:
                post_to_rows[parsed.post_id].append(idx)

        # Fetch posts in batches
        unique_post_ids = list(post_to_rows.keys())
        post_results = {}

        if unique_post_ids:
            post_results = self.reddit_client.fetch_posts_batch(
                unique_post_ids,
                use_cache=self.use_cache
            )
            self.stats.api_calls += (len(unique_post_ids) // Config.BATCH_SIZE) + 1

            # Update cache hit stats
            for post_id, (post_data, status, error) in post_results.items():
                if status == EnrichmentStatus.SUCCESS and self.use_cache:
                    # Check if it was from cache
                    cached = self.reddit_client.cache.get_post(post_id)
                    if cached:
                        self.stats.cache_hits += 1

        # Process each row
        enriched_rows = []

        for idx, parsed in parsed_urls.items():
            self.stats.processed_rows += 1

            if not parsed.is_valid:
                enriched_row = EnrichedRow(
                    row_index=idx,
                    original_url=parsed.url,
                    status=EnrichmentStatus.INVALID_URL,
                    error_message=parsed.error_message
                )
                enriched_rows.append(enriched_row)
                continue

            try:
                if parsed.is_comment:
                    # Fetch comment
                    comment_data, comment_status, comment_error = self.reddit_client.fetch_comment(
                        parsed.comment_id,
                        use_cache=self.use_cache
                    )
                    self.stats.api_calls += 1

                    # Check cache hit for comment
                    if comment_status == EnrichmentStatus.SUCCESS and self.use_cache:
                        cached = self.reddit_client.cache.get_comment(parsed.comment_id)
                        if cached:
                            cache_hit = True
                        else:
                            cache_hit = False
                    else:
                        cache_hit = False

                    # Get parent post
                    post_data, post_status, post_error = None, None, None
                    if parsed.post_id in post_results:
                        post_data, post_status, post_error = post_results[parsed.post_id]

                    # Determine overall status
                    if comment_status != EnrichmentStatus.SUCCESS:
                        status = comment_status
                        error_message = comment_error
                    elif post_status != EnrichmentStatus.SUCCESS:
                        status = post_status
                        error_message = post_error
                    else:
                        status = EnrichmentStatus.SUCCESS
                        error_message = None

                    # Fetch author karma if enabled
                    author_data = None
                    if (
                        self.fetch_author_karma and
                        status == EnrichmentStatus.SUCCESS and
                        comment_data
                    ):
                        author_data = self.reddit_client.fetch_author_karma(
                            comment_data.author,
                            use_cache=self.use_cache
                        )
                        if author_data:
                            self.stats.api_calls += 1

                    enriched_row = EnrichedRow(
                        row_index=idx,
                        original_url=parsed.url,
                        status=status,
                        error_message=error_message,
                        post_data=post_data,
                        comment_data=comment_data,
                        author_data=author_data,
                        cache_hit=cache_hit
                    )

                else:
                    # Post only
                    post_data, post_status, post_error = post_results.get(
                        parsed.post_id,
                        (None, EnrichmentStatus.ERROR, "Post not found")
                    )

                    # Check cache hit for post
                    cache_hit = False
                    if post_status == EnrichmentStatus.SUCCESS and self.use_cache:
                        cached = self.reddit_client.cache.get_post(parsed.post_id)
                        if cached:
                            cache_hit = True

                    # Fetch author karma if enabled
                    author_data = None
                    if (
                        self.fetch_author_karma and
                        post_status == EnrichmentStatus.SUCCESS and
                        post_data
                    ):
                        author_data = self.reddit_client.fetch_author_karma(
                            post_data.author,
                            use_cache=self.use_cache
                        )
                        if author_data:
                            self.stats.api_calls += 1

                    enriched_row = EnrichedRow(
                        row_index=idx,
                        original_url=parsed.url,
                        status=post_status,
                        error_message=post_error,
                        post_data=post_data,
                        author_data=author_data,
                        cache_hit=cache_hit
                    )

                # Update statistics
                if enriched_row.status == EnrichmentStatus.SUCCESS:
                    self.stats.successful += 1
                elif enriched_row.status == EnrichmentStatus.DELETED_POST:
                    self.stats.deleted_posts += 1
                elif enriched_row.status == EnrichmentStatus.DELETED_COMMENT:
                    self.stats.deleted_comments += 1
                elif enriched_row.status == EnrichmentStatus.PRIVATE_SUBREDDIT:
                    self.stats.private_subreddits += 1
                elif enriched_row.status == EnrichmentStatus.BANNED_SUBREDDIT:
                    self.stats.banned_subreddits += 1
                else:
                    self.stats.errors += 1

                enriched_rows.append(enriched_row)

            except Exception as e:
                # Handle unexpected errors
                enriched_row = EnrichedRow(
                    row_index=idx,
                    original_url=parsed.url,
                    status=EnrichmentStatus.ERROR,
                    error_message=f"Unexpected error: {str(e)}"
                )
                enriched_rows.append(enriched_row)
                self.stats.errors += 1

            # Call progress callback
            if progress_callback and self.stats.processed_rows % 10 == 0:
                progress_callback(
                    self.stats.processed_rows,
                    self.stats.total_rows,
                    self.stats
                )

        # Final progress callback
        if progress_callback:
            progress_callback(
                self.stats.processed_rows,
                self.stats.total_rows,
                self.stats
            )

        self.stats.end_time = datetime.now()
        return enriched_rows
