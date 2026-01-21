"""
Brandwatch export file I/O handling.
"""
import pandas as pd
from pathlib import Path
from typing import Optional, List, Dict, Any, Tuple
import re
from core.config import Config
from core.models import FileAnalysis, EnrichedRow, EnrichmentStatus
from core.url_parser import RedditURLParser


class BrandwatchFileHandler:
    """Handler for Brandwatch export files."""

    # Common column names that might contain URLs
    URL_COLUMN_CANDIDATES = ['Snippet', 'Full Text', 'URL', 'Link', 'Message']

    def __init__(self, file_path: Path):
        """
        Initialize file handler.

        Args:
            file_path: Path to Brandwatch export file
        """
        self.file_path = file_path
        self.df = None
        self.metadata_rows = None
        self.url_column = None

    def load_file(self) -> bool:
        """
        Load the Brandwatch export file.

        Returns:
            True if successful, False otherwise
        """
        try:
            file_ext = self.file_path.suffix.lower()

            if file_ext in ['.xlsx', '.xls']:
                # Read Excel file, skipping metadata rows
                self.df = pd.read_excel(
                    self.file_path,
                    header=Config.BRANDWATCH_HEADER_ROW - 1,  # 0-indexed
                    engine='openpyxl' if file_ext == '.xlsx' else None
                )
            elif file_ext == '.csv':
                # Read CSV file
                self.df = pd.read_csv(self.file_path)
            else:
                return False

            # Remove any completely empty columns
            self.df = self.df.dropna(axis=1, how='all')

            return True

        except Exception as e:
            print(f"Error loading file: {e}")
            return False

    def detect_url_column(self) -> Optional[str]:
        """
        Detect which column contains Reddit URLs.

        Returns:
            Column name or None if not found
        """
        if self.df is None:
            return None

        # Check candidate columns first
        for col_name in self.URL_COLUMN_CANDIDATES:
            if col_name in self.df.columns:
                # Sample some rows to check for Reddit URLs
                sample = self.df[col_name].dropna().head(10)
                reddit_count = sum(
                    1 for val in sample
                    if isinstance(val, str) and 'reddit.com' in val.lower()
                )
                if reddit_count > 0:
                    self.url_column = col_name
                    return col_name

        # If not found, search all columns
        for col_name in self.df.columns:
            sample = self.df[col_name].dropna().head(10)
            reddit_count = sum(
                1 for val in sample
                if isinstance(val, str) and 'reddit.com' in val.lower()
            )
            if reddit_count > 0:
                self.url_column = col_name
                return col_name

        return None

    def extract_urls(self, column_name: Optional[str] = None) -> List[Tuple[int, str]]:
        """
        Extract Reddit URLs from the specified column.

        Args:
            column_name: Column to extract from (or auto-detect)

        Returns:
            List of (row_index, url) tuples
        """
        if self.df is None:
            return []

        col = column_name or self.url_column
        if col is None or col not in self.df.columns:
            return []

        urls = []
        for idx, row in self.df.iterrows():
            value = row[col]
            if pd.notna(value) and isinstance(value, str):
                # Extract Reddit URL from text
                reddit_urls = re.findall(
                    r'https?://(?:www\.)?reddit\.com/r/[^\s]+',
                    value
                )
                if reddit_urls:
                    urls.append((idx, reddit_urls[0]))

        return urls

    def analyze_file(self) -> Optional[FileAnalysis]:
        """
        Analyze the file to gather statistics.

        Returns:
            FileAnalysis object or None if error
        """
        if self.df is None:
            if not self.load_file():
                return None

        url_column = self.detect_url_column()
        if not url_column:
            return FileAnalysis(
                total_rows=len(self.df),
                reddit_urls_found=0,
                unique_posts=0,
                unique_comments=0,
                invalid_urls=0,
                url_column=""
            )

        urls = self.extract_urls(url_column)

        # Parse URLs to count posts vs comments
        unique_posts = set()
        unique_comments = set()
        invalid_count = 0
        sample_urls = []

        for idx, url in urls[:100]:  # Sample first 100
            parsed = RedditURLParser.parse(url)
            if parsed.is_valid:
                if parsed.is_comment:
                    unique_comments.add(parsed.comment_id)
                    unique_posts.add(parsed.post_id)  # Comments belong to posts
                else:
                    unique_posts.add(parsed.post_id)

                if len(sample_urls) < 5:
                    sample_urls.append(url)
            else:
                invalid_count += 1

        # Parse all URLs for accurate counts
        all_posts = set()
        all_comments = set()
        for idx, url in urls:
            parsed = RedditURLParser.parse(url)
            if parsed.is_valid:
                if parsed.is_comment:
                    all_comments.add(parsed.comment_id)
                    all_posts.add(parsed.post_id)
                else:
                    all_posts.add(parsed.post_id)

        # Estimate processing time
        unique_post_count = len(all_posts)
        total_api_calls = (unique_post_count // Config.BATCH_SIZE) + len(all_comments)
        estimated_minutes = (total_api_calls * 60) / Config.REQUESTS_PER_MINUTE

        return FileAnalysis(
            total_rows=len(self.df),
            reddit_urls_found=len(urls),
            unique_posts=len(all_posts),
            unique_comments=len(all_comments),
            invalid_urls=invalid_count,
            url_column=url_column,
            sample_urls=sample_urls,
            estimated_time_min=int(estimated_minutes * 0.8),  # Optimistic
            estimated_time_max=int(estimated_minutes * 1.5)   # Conservative
        )

    def enrich_dataframe(self, enriched_rows: List[EnrichedRow]) -> pd.DataFrame:
        """
        Enrich the dataframe with Reddit data.

        Args:
            enriched_rows: List of enriched row data

        Returns:
            Enriched dataframe
        """
        if self.df is None:
            return pd.DataFrame()

        # Create a copy to avoid modifying original
        enriched_df = self.df.copy()

        # Create enrichment columns map
        enrichment_map = {row.row_index: row for row in enriched_rows}

        # Add new columns for enrichment metadata
        enriched_df['_Enrichment_Status'] = ''
        enriched_df['_Enrichment_Error'] = ''
        enriched_df['_Enrichment_Timestamp'] = ''
        enriched_df['_Reddit_Post_Type'] = ''
        enriched_df['_Is_Comment'] = False
        enriched_df['_Cache_Hit'] = False

        for idx, row in enriched_df.iterrows():
            if idx not in enrichment_map:
                continue

            enriched_row = enrichment_map[idx]

            # Set metadata
            enriched_df.at[idx, '_Enrichment_Status'] = enriched_row.status.value
            enriched_df.at[idx, '_Enrichment_Error'] = enriched_row.error_message or ''
            enriched_df.at[idx, '_Enrichment_Timestamp'] = enriched_row.enrichment_timestamp
            enriched_df.at[idx, '_Cache_Hit'] = enriched_row.cache_hit

            # If successful, populate data columns
            if enriched_row.status == EnrichmentStatus.SUCCESS:
                if enriched_row.comment_data:
                    # Comment data
                    comment = enriched_row.comment_data
                    enriched_df.at[idx, '_Is_Comment'] = True
                    enriched_df.at[idx, 'Full Text'] = comment.body
                    enriched_df.at[idx, 'Date'] = comment.created_date
                    enriched_df.at[idx, 'Author'] = comment.author
                    enriched_df.at[idx, 'Reddit Score'] = comment.score
                    enriched_df.at[idx, 'Subreddit'] = comment.subreddit
                    enriched_df.at[idx, 'Thread Entry Type'] = 'comment'

                    # Get post data for thread info
                    if enriched_row.post_data:
                        post = enriched_row.post_data
                        enriched_df.at[idx, 'Thread Author'] = post.author
                        enriched_df.at[idx, 'Thread Created Date'] = post.created_date
                        enriched_df.at[idx, 'Thread Id'] = post.id
                        enriched_df.at[idx, 'Thread URL'] = post.permalink
                        enriched_df.at[idx, 'Title'] = post.title
                        enriched_df.at[idx, 'Reddit Comments'] = post.num_comments
                        enriched_df.at[idx, 'Reddit Score Upvote Ratio'] = post.upvote_ratio
                        enriched_df.at[idx, 'Subreddit Subscribers'] = post.subreddit_subscribers

                elif enriched_row.post_data:
                    # Post data
                    post = enriched_row.post_data
                    enriched_df.at[idx, '_Is_Comment'] = False
                    enriched_df.at[idx, '_Reddit_Post_Type'] = 'self' if post.is_self else 'link'
                    enriched_df.at[idx, 'Title'] = post.title
                    enriched_df.at[idx, 'Full Text'] = post.selftext
                    enriched_df.at[idx, 'Date'] = post.created_date
                    enriched_df.at[idx, 'Author'] = post.author
                    enriched_df.at[idx, 'Reddit Score'] = post.score
                    enriched_df.at[idx, 'Reddit Score Upvote Ratio'] = post.upvote_ratio
                    enriched_df.at[idx, 'Reddit Comments'] = post.num_comments
                    enriched_df.at[idx, 'Subreddit'] = post.subreddit
                    enriched_df.at[idx, 'Subreddit Subscribers'] = post.subreddit_subscribers
                    enriched_df.at[idx, 'Thread Author'] = post.author
                    enriched_df.at[idx, 'Thread Created Date'] = post.created_date
                    enriched_df.at[idx, 'Thread Entry Type'] = 'post'
                    enriched_df.at[idx, 'Thread Id'] = post.id
                    enriched_df.at[idx, 'Thread URL'] = post.permalink

                # Author karma
                if enriched_row.author_data:
                    author = enriched_row.author_data
                    enriched_df.at[idx, 'Reddit Author Karma'] = author.total_karma

        return enriched_df

    def save_enriched_file(self, enriched_df: pd.DataFrame, output_path: Path):
        """
        Save enriched dataframe to file.

        Args:
            enriched_df: Enriched dataframe
            output_path: Output file path
        """
        if output_path.suffix.lower() in ['.xlsx', '.xls']:
            enriched_df.to_excel(output_path, index=False, engine='openpyxl')
        elif output_path.suffix.lower() == '.csv':
            enriched_df.to_csv(output_path, index=False)

    def save_error_report(self, enriched_rows: List[EnrichedRow], output_path: Path):
        """
        Save error report.

        Args:
            enriched_rows: List of enriched rows
            output_path: Output file path
        """
        errors = []
        for row in enriched_rows:
            if row.status != EnrichmentStatus.SUCCESS:
                errors.append({
                    'Row Index': row.row_index,
                    'URL': row.original_url,
                    'Status': row.status.value,
                    'Error Message': row.error_message or '',
                    'Timestamp': row.enrichment_timestamp
                })

        if errors:
            error_df = pd.DataFrame(errors)
            error_df.to_csv(output_path, index=False)
