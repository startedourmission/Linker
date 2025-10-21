"""
Facebook scraper implementation
Uses Facebook Graph API for content retrieval.
"""

import json
from datetime import datetime
from typing import List, Dict, Any, Optional
import requests

from scrapers.base_scraper import BaseScraper
from utils.logger import get_logger

logger = get_logger(__name__)


class FacebookScraper(BaseScraper):
    """Scraper for Facebook platform using Graph API."""

    BASE_URL = "https://graph.facebook.com/v18.0"

    def __init__(self, config: Dict[str, Any]):
        """
        Initialize Facebook scraper.

        Args:
            config: Facebook API configuration
        """
        super().__init__(config)
        self.access_token = None
        self.page_id = None
        self.rate_limit_delay = 1.0

    def _get_platform_name(self) -> str:
        """Get platform name."""
        return "facebook"

    def authenticate(self) -> bool:
        """
        Authenticate with Facebook Graph API.

        Returns:
            True if authentication successful
        """
        try:
            self.access_token = self.config.get('access_token')
            self.page_id = self.config.get('page_id')

            if not self.access_token:
                raise ValueError("Facebook access token not configured")

            # Test authentication
            response = requests.get(
                f"{self.BASE_URL}/me",
                params={'access_token': self.access_token},
                timeout=10
            )

            if response.status_code == 200:
                logger.info("Facebook authentication successful")
                return True
            else:
                logger.error(f"Facebook authentication failed: {response.status_code}")
                return False

        except Exception as e:
            logger.error(f"Facebook authentication error: {e}")
            raise

    def search_by_keyword(
        self,
        keyword: str,
        count: int = 10,
        since_date: Optional[datetime] = None,
        until_date: Optional[datetime] = None
    ) -> List[Dict[str, Any]]:
        """
        Search Facebook posts by keyword.

        Args:
            keyword: Search keyword
            count: Number of posts to retrieve
            since_date: Start date
            until_date: End date

        Returns:
            List of normalized post dictionaries

        Note:
            Facebook's public search is limited. This searches within
            accessible pages/groups.
        """
        logger.warning("Facebook keyword search has API limitations")

        try:
            # Search within a specific page if page_id is provided
            if not self.page_id:
                logger.error("Facebook page_id required for search")
                return []

            # Get page posts and filter by keyword
            params = {
                'access_token': self.access_token,
                'limit': min(count, 100)
            }

            response = requests.get(
                f"{self.BASE_URL}/{self.page_id}/posts",
                params=params,
                timeout=10
            )

            self._apply_rate_limit()

            if response.status_code != 200:
                logger.error(f"Facebook API error: {response.status_code}")
                return []

            data = response.json()
            posts = []

            if 'data' in data:
                for post in data['data']:
                    # Filter by keyword
                    message = post.get('message', '')
                    if keyword.lower() in message.lower():
                        normalized = self._normalize_facebook_post(post)
                        posts.append(normalized)

                        if len(posts) >= count:
                            break

            logger.info(f"Retrieved {len(posts)} Facebook posts")
            return posts

        except Exception as e:
            logger.error(f"Error searching Facebook: {e}")
            return []

    def get_user_posts(
        self,
        username: str,
        count: int = 10,
        since_date: Optional[datetime] = None
    ) -> List[Dict[str, Any]]:
        """
        Get posts from a specific Facebook page.

        Args:
            username: Facebook page ID or username
            count: Number of posts to retrieve
            since_date: Start date

        Returns:
            List of normalized post dictionaries
        """
        try:
            params = {
                'access_token': self.access_token,
                'fields': 'id,message,created_time,likes.summary(true),comments.summary(true),shares',
                'limit': min(count, 100)
            }

            # Add since parameter if provided
            if since_date:
                params['since'] = int(since_date.timestamp())

            response = requests.get(
                f"{self.BASE_URL}/{username}/posts",
                params=params,
                timeout=10
            )

            self._apply_rate_limit()

            if response.status_code != 200:
                logger.error(f"Facebook API error: {response.status_code}")
                return []

            data = response.json()
            posts = []

            if 'data' in data:
                for post in data['data'][:count]:
                    normalized = self._normalize_facebook_post(post)
                    posts.append(normalized)

            logger.info(f"Retrieved {len(posts)} posts from Facebook page")
            return posts

        except Exception as e:
            logger.error(f"Error getting Facebook page posts: {e}")
            return []

    def _normalize_facebook_post(self, post: Dict[str, Any]) -> Dict[str, Any]:
        """
        Normalize Facebook post data.

        Args:
            post: Raw Facebook post data

        Returns:
            Normalized post dictionary
        """
        post_id = post.get('id', '')
        message = post.get('message', '')

        # Extract metrics
        likes_count = 0
        if 'likes' in post and 'summary' in post['likes']:
            likes_count = post['likes']['summary'].get('total_count', 0)

        comments_count = 0
        if 'comments' in post and 'summary' in post['comments']:
            comments_count = post['comments']['summary'].get('total_count', 0)

        shares_count = 0
        if 'shares' in post:
            shares_count = post['shares'].get('count', 0)

        return {
            'platform': self.platform,
            'post_id': post_id,
            'author': None,  # Would need additional API call to get page info
            'content': message,
            'url': f"https://facebook.com/{post_id}",
            'likes': likes_count,
            'retweets': shares_count,
            'replies': comments_count,
            'created_at': post.get('created_time'),
            'metadata': json.dumps({
                'type': post.get('type'),
                'status_type': post.get('status_type')
            })
        }

    def scrape_by_url(self, url: str) -> Optional[Dict[str, Any]]:
        """
        Scrape a specific Facebook post by URL.

        Args:
            url: Facebook post URL

        Returns:
            Normalized post dictionary or None
        """
        try:
            # Extract post ID from URL
            # Facebook URLs can be complex, this is a simple extraction
            post_id = url.split('/')[-1].split('?')[0]

            params = {
                'access_token': self.access_token,
                'fields': 'id,message,created_time,likes.summary(true),comments.summary(true),shares'
            }

            response = requests.get(
                f"{self.BASE_URL}/{post_id}",
                params=params,
                timeout=10
            )

            self._apply_rate_limit()

            if response.status_code != 200:
                logger.error(f"Facebook API error: {response.status_code}")
                return None

            post = response.json()
            return self._normalize_facebook_post(post)

        except Exception as e:
            logger.error(f"Error fetching Facebook post: {e}")
            return None

    def validate_config(self) -> bool:
        """
        Validate Facebook configuration.

        Returns:
            True if configuration is valid
        """
        super().validate_config()

        if not self.config.get('access_token'):
            raise ValueError("Facebook access_token is required")

        return True


def create_scraper(config: Dict[str, Any]) -> FacebookScraper:
    """
    Factory function to create Facebook scraper.

    Args:
        config: Facebook configuration

    Returns:
        FacebookScraper instance
    """
    scraper = FacebookScraper(config)
    scraper.validate_config()
    return scraper


if __name__ == "__main__":
    print("Facebook Scraper Module")
    print("Requires valid Facebook Graph API access token")
