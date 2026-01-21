"""
SQLite-based caching layer for Reddit data.
"""
import sqlite3
import json
import time
from typing import Optional, Dict, Any
from datetime import datetime
from pathlib import Path
from core.config import Config


class RedditCache:
    """SQLite-based cache for Reddit API responses."""

    def __init__(self, db_path: Optional[Path] = None, ttl: int = None):
        """
        Initialize cache.

        Args:
            db_path: Path to SQLite database file
            ttl: Time-to-live for cache entries in seconds
        """
        self.db_path = db_path or Config.CACHE_DB_PATH
        self.ttl = ttl or Config.CACHE_TTL
        self._init_db()

    def _init_db(self):
        """Initialize database schema."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Create tables
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS posts (
                post_id TEXT PRIMARY KEY,
                data_json TEXT NOT NULL,
                fetched_at INTEGER NOT NULL
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS comments (
                comment_id TEXT PRIMARY KEY,
                data_json TEXT NOT NULL,
                fetched_at INTEGER NOT NULL
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS subreddits (
                name TEXT PRIMARY KEY,
                data_json TEXT NOT NULL,
                fetched_at INTEGER NOT NULL
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS authors (
                username TEXT PRIMARY KEY,
                data_json TEXT NOT NULL,
                fetched_at INTEGER NOT NULL
            )
        ''')

        # Create indexes
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_posts_fetched ON posts(fetched_at)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_comments_fetched ON comments(fetched_at)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_subreddits_fetched ON subreddits(fetched_at)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_authors_fetched ON authors(fetched_at)')

        conn.commit()
        conn.close()

    def _is_expired(self, fetched_at: int) -> bool:
        """Check if cache entry is expired."""
        return (time.time() - fetched_at) > self.ttl

    def get_post(self, post_id: str) -> Optional[Dict[str, Any]]:
        """Get post from cache."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute(
            'SELECT data_json, fetched_at FROM posts WHERE post_id = ?',
            (post_id,)
        )
        result = cursor.fetchone()
        conn.close()

        if result:
            data_json, fetched_at = result
            if not self._is_expired(fetched_at):
                return json.loads(data_json)

        return None

    def set_post(self, post_id: str, data: Dict[str, Any]):
        """Store post in cache."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute(
            'INSERT OR REPLACE INTO posts (post_id, data_json, fetched_at) VALUES (?, ?, ?)',
            (post_id, json.dumps(data), int(time.time()))
        )

        conn.commit()
        conn.close()

    def get_comment(self, comment_id: str) -> Optional[Dict[str, Any]]:
        """Get comment from cache."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute(
            'SELECT data_json, fetched_at FROM comments WHERE comment_id = ?',
            (comment_id,)
        )
        result = cursor.fetchone()
        conn.close()

        if result:
            data_json, fetched_at = result
            if not self._is_expired(fetched_at):
                return json.loads(data_json)

        return None

    def set_comment(self, comment_id: str, data: Dict[str, Any]):
        """Store comment in cache."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute(
            'INSERT OR REPLACE INTO comments (comment_id, data_json, fetched_at) VALUES (?, ?, ?)',
            (comment_id, json.dumps(data), int(time.time()))
        )

        conn.commit()
        conn.close()

    def get_subreddit(self, name: str) -> Optional[Dict[str, Any]]:
        """Get subreddit from cache."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute(
            'SELECT data_json, fetched_at FROM subreddits WHERE name = ?',
            (name,)
        )
        result = cursor.fetchone()
        conn.close()

        if result:
            data_json, fetched_at = result
            if not self._is_expired(fetched_at):
                return json.loads(data_json)

        return None

    def set_subreddit(self, name: str, data: Dict[str, Any]):
        """Store subreddit in cache."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute(
            'INSERT OR REPLACE INTO subreddits (name, data_json, fetched_at) VALUES (?, ?, ?)',
            (name, json.dumps(data), int(time.time()))
        )

        conn.commit()
        conn.close()

    def get_author(self, username: str) -> Optional[Dict[str, Any]]:
        """Get author from cache."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute(
            'SELECT data_json, fetched_at FROM authors WHERE username = ?',
            (username,)
        )
        result = cursor.fetchone()
        conn.close()

        if result:
            data_json, fetched_at = result
            if not self._is_expired(fetched_at):
                return json.loads(data_json)

        return None

    def set_author(self, username: str, data: Dict[str, Any]):
        """Store author in cache."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute(
            'INSERT OR REPLACE INTO authors (username, data_json, fetched_at) VALUES (?, ?, ?)',
            (username, json.dumps(data), int(time.time()))
        )

        conn.commit()
        conn.close()

    def clear_expired(self):
        """Remove expired entries from cache."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cutoff = int(time.time()) - self.ttl

        cursor.execute('DELETE FROM posts WHERE fetched_at < ?', (cutoff,))
        cursor.execute('DELETE FROM comments WHERE fetched_at < ?', (cutoff,))
        cursor.execute('DELETE FROM subreddits WHERE fetched_at < ?', (cutoff,))
        cursor.execute('DELETE FROM authors WHERE fetched_at < ?', (cutoff,))

        conn.commit()
        conn.close()

    def clear_all(self):
        """Clear all cache entries."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('DELETE FROM posts')
        cursor.execute('DELETE FROM comments')
        cursor.execute('DELETE FROM subreddits')
        cursor.execute('DELETE FROM authors')

        conn.commit()
        conn.close()

    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('SELECT COUNT(*) FROM posts')
        posts_count = cursor.fetchone()[0]

        cursor.execute('SELECT COUNT(*) FROM comments')
        comments_count = cursor.fetchone()[0]

        cursor.execute('SELECT COUNT(*) FROM subreddits')
        subreddits_count = cursor.fetchone()[0]

        cursor.execute('SELECT COUNT(*) FROM authors')
        authors_count = cursor.fetchone()[0]

        # Calculate database size
        cursor.execute("SELECT page_count * page_size FROM pragma_page_count(), pragma_page_size()")
        db_size = cursor.fetchone()[0]

        conn.close()

        return {
            'posts': posts_count,
            'comments': comments_count,
            'subreddits': subreddits_count,
            'authors': authors_count,
            'total_entries': posts_count + comments_count + subreddits_count + authors_count,
            'db_size_bytes': db_size,
            'db_size_mb': db_size / (1024 * 1024)
        }
