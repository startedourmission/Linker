"""
Base scraper class for SNS Automation Toolkit
Provides common interface for all platform scrapers.
"""

from abc import ABC, abstractmethod
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
import time

from utils.logger import get_logger

logger = get_logger(__name__)


class BaseScraper(ABC):
    """Abstract base class for social media scrapers."""

    def __init__(self, config: Dict[str, Any]):
        """
        Initialize scraper with configuration.

        Args:
            config: Platform-specific configuration dictionary
        """
        self.config = config
        self.platform = self._get_platform_name()
        self.rate_limit_delay = 1.0  # Default delay between requests (seconds)
        logger.info(f"Initialized {self.platform} scraper")

    @abstractmethod
    def _get_platform_name(self) -> str:
        """
        Get the platform name.

        Returns:
            Platform name string
        """
        pass

    @abstractmethod
    def authenticate(self) -> bool:
        """
        Authenticate with the platform API.

        Returns:
            True if authentication successful

        Raises:
            Exception: If authentication fails
        """
        pass

    @abstractmethod
    def search_by_keyword(
        self,
        keyword: str,
        count: int = 10,
        since_date: Optional[datetime] = None,
        until_date: Optional[datetime] = None
    ) -> List[Dict[str, Any]]:
        """
        Search posts by keyword.

        Args:
            keyword: Search keyword
            count: Number of posts to retrieve
            since_date: Start date for search
            until_date: End date for search

        Returns:
            List of post dictionaries
        """
        pass

    @abstractmethod
    def get_user_posts(
        self,
        username: str,
        count: int = 10,
        since_date: Optional[datetime] = None
    ) -> List[Dict[str, Any]]:
        """
        Get posts from a specific user.

        Args:
            username: Username/handle
            count: Number of posts to retrieve
            since_date: Start date for posts

        Returns:
            List of post dictionaries
        """
        pass

    def scrape_by_url(self, url: str) -> Optional[Dict[str, Any]]:
        """
        Scrape a specific post by URL.

        Args:
            url: Post URL

        Returns:
            Post dictionary or None if failed

        Note:
            This is an optional method that can be overridden by subclasses
        """
        logger.warning(f"{self.platform} does not support URL scraping")
        return None

    def _apply_rate_limit(self) -> None:
        """Apply rate limiting delay."""
        if self.rate_limit_delay > 0:
            logger.debug(f"Applying rate limit delay: {self.rate_limit_delay}s")
            time.sleep(self.rate_limit_delay)

    def _normalize_post(self, raw_post: Any) -> Dict[str, Any]:
        """
        Normalize raw post data into standard format.

        Args:
            raw_post: Raw post data from platform

        Returns:
            Normalized post dictionary with standard fields
        """
        # This should be overridden by each scraper to handle platform-specific formats
        return {
            'platform': self.platform,
            'post_id': None,
            'author': None,
            'content': '',
            'url': None,
            'likes': 0,
            'retweets': 0,
            'replies': 0,
            'created_at': None,
            'metadata': None
        }

    def _calculate_date_range(
        self,
        days: Optional[int] = None,
        since_date: Optional[datetime] = None,
        until_date: Optional[datetime] = None
    ) -> tuple:
        """
        Calculate date range for search.

        Args:
            days: Number of days to look back
            since_date: Start date
            until_date: End date

        Returns:
            Tuple of (since_date, until_date)
        """
        now = datetime.now()

        if days:
            since_date = now - timedelta(days=days)
            until_date = now
        elif since_date and not until_date:
            until_date = now
        elif until_date and not since_date:
            since_date = now - timedelta(days=7)  # Default to 7 days

        return since_date, until_date

    def scrape(
        self,
        keyword: Optional[str] = None,
        username: Optional[str] = None,
        url: Optional[str] = None,
        count: int = 10,
        days: Optional[int] = None,
        min_likes: int = 0
    ) -> List[Dict[str, Any]]:
        """
        Main scraping method that handles different scraping modes.

        Args:
            keyword: Search keyword
            username: Username to scrape from
            url: Specific post URL
            count: Number of posts to retrieve
            days: Number of days to look back
            min_likes: Minimum number of likes

        Returns:
            List of scraped posts

        Raises:
            ValueError: If invalid parameters provided
        """
        # Validate input
        if not any([keyword, username, url]):
            raise ValueError("Must provide at least one of: keyword, username, or url")

        # Authenticate first
        if not self.authenticate():
            raise RuntimeError(f"Failed to authenticate with {self.platform}")

        posts = []

        try:
            # Scrape by URL
            if url:
                post = self.scrape_by_url(url)
                if post:
                    posts.append(post)

            # Scrape by username
            elif username:
                since_date = None
                if days:
                    since_date = datetime.now() - timedelta(days=days)
                posts = self.get_user_posts(username, count, since_date)

            # Scrape by keyword
            elif keyword:
                since_date, until_date = None, None
                if days:
                    since_date, until_date = self._calculate_date_range(days=days)

                posts = self.search_by_keyword(
                    keyword=keyword,
                    count=count,
                    since_date=since_date,
                    until_date=until_date
                )

            # Filter by minimum likes
            if min_likes > 0:
                posts = [p for p in posts if p.get('likes', 0) >= min_likes]

            logger.info(f"Scraped {len(posts)} posts from {self.platform}")
            return posts

        except Exception as e:
            logger.error(f"Error scraping from {self.platform}: {e}")
            raise

    def validate_config(self) -> bool:
        """
        Validate that required configuration is present.

        Returns:
            True if configuration is valid

        Raises:
            ValueError: If configuration is invalid
        """
        if not self.config:
            raise ValueError(f"No configuration provided for {self.platform}")
        return True
