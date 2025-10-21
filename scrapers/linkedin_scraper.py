"""
LinkedIn scraper implementation
Uses LinkedIn API for content retrieval.
"""

import json
from datetime import datetime
from typing import List, Dict, Any, Optional
import requests

from scrapers.base_scraper import BaseScraper
from utils.logger import get_logger

logger = get_logger(__name__)


class LinkedInScraper(BaseScraper):
    """Scraper for LinkedIn platform using LinkedIn API."""

    BASE_URL = "https://api.linkedin.com/v2"

    def __init__(self, config: Dict[str, Any]):
        """
        Initialize LinkedIn scraper.

        Args:
            config: LinkedIn API configuration
        """
        super().__init__(config)
        self.access_token = None
        self.headers = {}
        self.rate_limit_delay = 1.5

    def _get_platform_name(self) -> str:
        """Get platform name."""
        return "linkedin"

    def authenticate(self) -> bool:
        """
        Authenticate with LinkedIn API.

        Returns:
            True if authentication successful
        """
        try:
            self.access_token = self.config.get('access_token')
            if not self.access_token:
                raise ValueError("LinkedIn access token not configured")

            self.headers = {
                'Authorization': f'Bearer {self.access_token}',
                'Content-Type': 'application/json',
                'X-Restli-Protocol-Version': '2.0.0'
            }

            # Test authentication by getting user profile
            response = requests.get(
                f"{self.BASE_URL}/me",
                headers=self.headers,
                timeout=10
            )

            if response.status_code == 200:
                logger.info("LinkedIn authentication successful")
                return True
            else:
                logger.error(f"LinkedIn authentication failed: {response.status_code}")
                return False

        except Exception as e:
            logger.error(f"LinkedIn authentication error: {e}")
            raise

    def search_by_keyword(
        self,
        keyword: str,
        count: int = 10,
        since_date: Optional[datetime] = None,
        until_date: Optional[datetime] = None
    ) -> List[Dict[str, Any]]:
        """
        Search LinkedIn posts by keyword.

        Args:
            keyword: Search keyword
            count: Number of posts to retrieve
            since_date: Start date
            until_date: End date

        Returns:
            List of normalized post dictionaries

        Note:
            LinkedIn's search API has limitations and may require
            additional permissions.
        """
        logger.warning("LinkedIn keyword search has API limitations")

        try:
            # LinkedIn's UGC (User Generated Content) API
            # Note: Full search functionality may require LinkedIn Marketing Developer Platform access
            params = {
                'q': 'search',
                'keywords': keyword,
                'count': min(count, 50)  # LinkedIn API limit
            }

            response = requests.get(
                f"{self.BASE_URL}/ugcPosts",
                headers=self.headers,
                params=params,
                timeout=10
            )

            self._apply_rate_limit()

            if response.status_code != 200:
                logger.error(f"LinkedIn API error: {response.status_code} - {response.text}")
                return []

            data = response.json()
            posts = []

            if 'elements' in data:
                for element in data['elements'][:count]:
                    normalized = self._normalize_linkedin_post(element)
                    posts.append(normalized)

            logger.info(f"Retrieved {len(posts)} LinkedIn posts")
            return posts

        except Exception as e:
            logger.error(f"Error searching LinkedIn: {e}")
            return []

    def get_user_posts(
        self,
        username: str,
        count: int = 10,
        since_date: Optional[datetime] = None
    ) -> List[Dict[str, Any]]:
        """
        Get posts from a specific LinkedIn user.

        Args:
            username: LinkedIn user ID or URN
            count: Number of posts to retrieve
            since_date: Start date

        Returns:
            List of normalized post dictionaries
        """
        try:
            # Get user's posts via UGC API
            params = {
                'q': 'authors',
                'authors': f'urn:li:person:{username}',
                'count': min(count, 50)
            }

            response = requests.get(
                f"{self.BASE_URL}/ugcPosts",
                headers=self.headers,
                params=params,
                timeout=10
            )

            self._apply_rate_limit()

            if response.status_code != 200:
                logger.error(f"LinkedIn API error: {response.status_code}")
                return []

            data = response.json()
            posts = []

            if 'elements' in data:
                for element in data['elements'][:count]:
                    normalized = self._normalize_linkedin_post(element)
                    posts.append(normalized)

            logger.info(f"Retrieved {len(posts)} posts from LinkedIn user")
            return posts

        except Exception as e:
            logger.error(f"Error getting LinkedIn user posts: {e}")
            return []

    def _normalize_linkedin_post(self, post: Dict[str, Any]) -> Dict[str, Any]:
        """
        Normalize LinkedIn post data.

        Args:
            post: Raw LinkedIn post data

        Returns:
            Normalized post dictionary
        """
        # Extract content
        content = ""
        if 'specificContent' in post:
            share_content = post['specificContent'].get('com.linkedin.ugc.ShareContent', {})
            if 'shareCommentary' in share_content:
                content = share_content['shareCommentary'].get('text', '')

        # Extract metrics
        metrics = post.get('socialDetail', {}).get('totalSocialActivityCounts', {})

        return {
            'platform': self.platform,
            'post_id': post.get('id', ''),
            'author': post.get('author', ''),
            'content': content,
            'url': None,  # LinkedIn post URLs require additional processing
            'likes': metrics.get('numLikes', 0),
            'retweets': metrics.get('numShares', 0),
            'replies': metrics.get('numComments', 0),
            'created_at': post.get('created', {}).get('time'),
            'metadata': json.dumps({
                'visibility': post.get('visibility', {}).get('com.linkedin.ugc.MemberNetworkVisibility'),
                'lifecycleState': post.get('lifecycleState')
            })
        }

    def validate_config(self) -> bool:
        """
        Validate LinkedIn configuration.

        Returns:
            True if configuration is valid
        """
        super().validate_config()

        if not self.config.get('access_token'):
            raise ValueError("LinkedIn access_token is required")

        return True


def create_scraper(config: Dict[str, Any]) -> LinkedInScraper:
    """
    Factory function to create LinkedIn scraper.

    Args:
        config: LinkedIn configuration

    Returns:
        LinkedInScraper instance
    """
    scraper = LinkedInScraper(config)
    scraper.validate_config()
    return scraper


if __name__ == "__main__":
    print("LinkedIn Scraper Module")
    print("Requires valid LinkedIn API access token")
