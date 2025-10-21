"""
Database Manager for SNS Automation Toolkit
Handles SQLite database operations for storing posts and their states.
"""

import sqlite3
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional, Any
from contextlib import contextmanager

from utils.logger import get_logger

logger = get_logger(__name__)


class DatabaseManager:
    """Manages SQLite database for storing scraped posts and scheduling information."""

    def __init__(self, db_path: str = "posts.db"):
        """
        Initialize DatabaseManager.

        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = db_path
        self._create_tables()
        logger.info(f"Database initialized at: {db_path}")

    @contextmanager
    def _get_connection(self):
        """Context manager for database connections."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row  # Enable column access by name
        try:
            yield conn
            conn.commit()
        except Exception as e:
            conn.rollback()
            logger.error(f"Database error: {e}")
            raise
        finally:
            conn.close()

    def _create_tables(self) -> None:
        """Create database tables if they don't exist."""
        with self._get_connection() as conn:
            cursor = conn.cursor()

            # Posts table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS posts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    platform TEXT NOT NULL,
                    post_id TEXT,
                    author TEXT,
                    content TEXT NOT NULL,
                    url TEXT,
                    likes INTEGER DEFAULT 0,
                    retweets INTEGER DEFAULT 0,
                    replies INTEGER DEFAULT 0,
                    scraped_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    status TEXT DEFAULT 'scraped',
                    scheduled_at TIMESTAMP,
                    posted_at TIMESTAMP,
                    error_message TEXT,
                    metadata TEXT,
                    UNIQUE(platform, post_id)
                )
            """)

            # Create indexes for better query performance
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_status
                ON posts(status)
            """)

            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_platform
                ON posts(platform)
            """)

            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_scheduled_at
                ON posts(scheduled_at)
            """)

            logger.debug("Database tables created successfully")

    def add_post(
        self,
        platform: str,
        content: str,
        post_id: Optional[str] = None,
        author: Optional[str] = None,
        url: Optional[str] = None,
        likes: int = 0,
        retweets: int = 0,
        replies: int = 0,
        metadata: Optional[str] = None
    ) -> int:
        """
        Add a new post to the database.

        Args:
            platform: Social media platform
            content: Post content
            post_id: Original post ID from platform
            author: Post author username
            url: URL to original post
            likes: Number of likes
            retweets: Number of retweets/shares
            replies: Number of replies
            metadata: Additional metadata as JSON string

        Returns:
            Database ID of inserted post

        Raises:
            sqlite3.IntegrityError: If post already exists
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO posts (
                    platform, post_id, author, content, url,
                    likes, retweets, replies, metadata
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (platform, post_id, author, content, url, likes, retweets, replies, metadata))

            post_db_id = cursor.lastrowid
            logger.info(f"Post added to database: ID={post_db_id}, Platform={platform}")
            return post_db_id

    def get_posts_by_status(
        self,
        status: str,
        platform: Optional[str] = None,
        limit: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        Get posts by status.

        Args:
            status: Post status (scraped, scheduled, posted, failed)
            platform: Optional platform filter
            limit: Maximum number of posts to return

        Returns:
            List of post dictionaries
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()

            query = "SELECT * FROM posts WHERE status = ?"
            params = [status]

            if platform:
                query += " AND platform = ?"
                params.append(platform)

            query += " ORDER BY scraped_at DESC"

            if limit:
                query += " LIMIT ?"
                params.append(limit)

            cursor.execute(query, params)
            rows = cursor.fetchall()

            return [dict(row) for row in rows]

    def get_post_by_id(self, post_id: int) -> Optional[Dict[str, Any]]:
        """
        Get a post by its database ID.

        Args:
            post_id: Database ID

        Returns:
            Post dictionary or None if not found
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM posts WHERE id = ?", (post_id,))
            row = cursor.fetchone()

            return dict(row) if row else None

    def update_post_status(
        self,
        post_id: int,
        status: str,
        error_message: Optional[str] = None
    ) -> bool:
        """
        Update post status.

        Args:
            post_id: Database ID
            status: New status
            error_message: Optional error message for failed posts

        Returns:
            True if updated successfully
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()

            if status == 'posted':
                cursor.execute("""
                    UPDATE posts
                    SET status = ?, posted_at = CURRENT_TIMESTAMP, error_message = ?
                    WHERE id = ?
                """, (status, error_message, post_id))
            else:
                cursor.execute("""
                    UPDATE posts
                    SET status = ?, error_message = ?
                    WHERE id = ?
                """, (status, error_message, post_id))

            success = cursor.rowcount > 0
            if success:
                logger.info(f"Post {post_id} status updated to: {status}")
            else:
                logger.warning(f"Post {post_id} not found for status update")

            return success

    def schedule_post(self, post_id: int, scheduled_at: datetime) -> bool:
        """
        Schedule a post for future posting.

        Args:
            post_id: Database ID
            scheduled_at: Datetime to post

        Returns:
            True if scheduled successfully
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE posts
                SET status = 'scheduled', scheduled_at = ?
                WHERE id = ?
            """, (scheduled_at.isoformat(), post_id))

            success = cursor.rowcount > 0
            if success:
                logger.info(f"Post {post_id} scheduled for: {scheduled_at}")
            return success

    def get_scheduled_posts(self, due_only: bool = False) -> List[Dict[str, Any]]:
        """
        Get scheduled posts.

        Args:
            due_only: If True, only return posts that are due now

        Returns:
            List of scheduled post dictionaries
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()

            if due_only:
                cursor.execute("""
                    SELECT * FROM posts
                    WHERE status = 'scheduled'
                    AND scheduled_at <= CURRENT_TIMESTAMP
                    ORDER BY scheduled_at ASC
                """)
            else:
                cursor.execute("""
                    SELECT * FROM posts
                    WHERE status = 'scheduled'
                    ORDER BY scheduled_at ASC
                """)

            rows = cursor.fetchall()
            return [dict(row) for row in rows]

    def delete_post(self, post_id: int) -> bool:
        """
        Delete a post from the database.

        Args:
            post_id: Database ID

        Returns:
            True if deleted successfully
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM posts WHERE id = ?", (post_id,))

            success = cursor.rowcount > 0
            if success:
                logger.info(f"Post {post_id} deleted")
            else:
                logger.warning(f"Post {post_id} not found for deletion")

            return success

    def get_all_posts(
        self,
        platform: Optional[str] = None,
        limit: Optional[int] = None,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        """
        Get all posts with optional filtering.

        Args:
            platform: Optional platform filter
            limit: Maximum number of posts
            offset: Number of posts to skip

        Returns:
            List of post dictionaries
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()

            query = "SELECT * FROM posts"
            params = []

            if platform:
                query += " WHERE platform = ?"
                params.append(platform)

            query += " ORDER BY scraped_at DESC"

            if limit:
                query += " LIMIT ? OFFSET ?"
                params.extend([limit, offset])

            cursor.execute(query, params)
            rows = cursor.fetchall()

            return [dict(row) for row in rows]

    def get_statistics(self) -> Dict[str, Any]:
        """
        Get database statistics.

        Returns:
            Dictionary with statistics
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()

            # Total posts
            cursor.execute("SELECT COUNT(*) FROM posts")
            total_posts = cursor.fetchone()[0]

            # Posts by status
            cursor.execute("""
                SELECT status, COUNT(*) as count
                FROM posts
                GROUP BY status
            """)
            status_counts = {row['status']: row['count'] for row in cursor.fetchall()}

            # Posts by platform
            cursor.execute("""
                SELECT platform, COUNT(*) as count
                FROM posts
                GROUP BY platform
            """)
            platform_counts = {row['platform']: row['count'] for row in cursor.fetchall()}

            return {
                'total_posts': total_posts,
                'by_status': status_counts,
                'by_platform': platform_counts
            }

    def clear_old_posts(self, days: int = 30, status: str = 'posted') -> int:
        """
        Clear old posts from the database.

        Args:
            days: Delete posts older than this many days
            status: Only delete posts with this status

        Returns:
            Number of deleted posts
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                DELETE FROM posts
                WHERE status = ?
                AND posted_at < datetime('now', '-' || ? || ' days')
            """, (status, days))

            deleted_count = cursor.rowcount
            logger.info(f"Deleted {deleted_count} old posts (>{days} days, status={status})")
            return deleted_count


def get_db(db_path: str = "posts.db") -> DatabaseManager:
    """
    Convenience function to get a DatabaseManager instance.

    Args:
        db_path: Path to database file

    Returns:
        DatabaseManager instance
    """
    return DatabaseManager(db_path)


if __name__ == "__main__":
    # Test the database manager
    db = DatabaseManager("test_posts.db")

    # Add a test post
    post_id = db.add_post(
        platform="x_twitter",
        content="This is a test post",
        author="test_user",
        likes=10
    )
    print(f"Added post with ID: {post_id}")

    # Get statistics
    stats = db.get_statistics()
    print(f"Database statistics: {stats}")

    # Clean up test database
    import os
    os.remove("test_posts.db")
    print("Test completed successfully")
