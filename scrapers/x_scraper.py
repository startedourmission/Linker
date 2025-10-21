"""
X (Twitter) scraper implementation using Tweepy
"""

import json
from datetime import datetime
from typing import List, Dict, Any, Optional

try:
    import tweepy
except ImportError:
    tweepy = None

from scrapers.base_scraper import BaseScraper
from utils.logger import get_logger

logger = get_logger(__name__)


class XScraper(BaseScraper):
    """Scraper for X (Twitter) platform using Tweepy."""

    def __init__(self, config: Dict[str, Any]):
        """
        Initialize X scraper.

        Args:
            config: X/Twitter API configuration
        """
        super().__init__(config)
        self.client = None
        self.api = None
        self.rate_limit_delay = 2.0  # X API rate limits are strict

    def _get_platform_name(self) -> str:
        """Get platform name."""
        return "x_twitter"

    def authenticate(self) -> bool:
        """
        Authenticate with X API using Tweepy.

        Returns:
            True if authentication successful

        Raises:
            Exception: If authentication fails
        """
        if tweepy is None:
            raise ImportError(
                "Tweepy is not installed. Install it with: pip install tweepy"
            )

        try:
            # Validate required credentials
            bearer_token = self.config.get('bearer_token')
            api_key = self.config.get('api_key')
            api_secret = self.config.get('api_secret')
            access_token = self.config.get('access_token')
            access_token_secret = self.config.get('access_token_secret')

            # Initialize Client (for API v2)
            if bearer_token:
                self.client = tweepy.Client(
                    bearer_token=bearer_token,
                    consumer_key=api_key,
                    consumer_secret=api_secret,
                    access_token=access_token,
                    access_token_secret=access_token_secret,
                    wait_on_rate_limit=True
                )
                logger.info("X API v2 authentication successful")

            # Initialize API (for API v1.1 - fallback)
            if api_key and api_secret:
                auth = tweepy.OAuth1UserHandler(
                    api_key, api_secret,
                    access_token, access_token_secret
                )
                self.api = tweepy.API(auth, wait_on_rate_limit=True)
                logger.info("X API v1.1 authentication successful")

            return self.client is not None or self.api is not None

        except Exception as e:
            logger.error(f"X authentication failed: {e}")
            raise

    def search_by_keyword(
        self,
        keyword: str,
        count: int = 10,
        since_date: Optional[datetime] = None,
        until_date: Optional[datetime] = None
    ) -> List[Dict[str, Any]]:
        """
        Search tweets by keyword using API v2.

        Args:
            keyword: Search keyword/query
            count: Maximum number of tweets to retrieve
            since_date: Start date for search
            until_date: End date for search

        Returns:
            List of normalized tweet dictionaries
        """
        if not self.client:
            raise RuntimeError("X Client not authenticated")

        try:
            # Build query
            query = keyword

            # Add date filters to query if provided
            if since_date:
                query += f" since:{since_date.strftime('%Y-%m-%d')}"
            if until_date:
                query += f" until:{until_date.strftime('%Y-%m-%d')}"

            # Search tweets
            logger.info(f"Searching X with query: {query}")

            response = self.client.search_recent_tweets(
                query=query,
                max_results=min(count, 100),  # API limit is 100
                tweet_fields=['created_at', 'public_metrics', 'author_id', 'conversation_id'],
                expansions=['author_id'],
                user_fields=['username', 'name']
            )

            self._apply_rate_limit()

            # Normalize tweets
            tweets = []
            if response.data:
                # Create user lookup dictionary
                users = {}
                if response.includes and 'users' in response.includes:
                    users = {user.id: user for user in response.includes['users']}

                for tweet in response.data:
                    author = users.get(tweet.author_id)
                    normalized = self._normalize_tweet(tweet, author)
                    tweets.append(normalized)

            logger.info(f"Retrieved {len(tweets)} tweets")
            return tweets

        except tweepy.errors.TweepyException as e:
            logger.error(f"Error searching X: {e}")
            raise

    def get_user_posts(
        self,
        username: str,
        count: int = 10,
        since_date: Optional[datetime] = None
    ) -> List[Dict[str, Any]]:
        """
        Get tweets from a specific user.

        Args:
            username: Twitter username (without @)
            count: Number of tweets to retrieve
            since_date: Start date for tweets

        Returns:
            List of normalized tweet dictionaries
        """
        if not self.client:
            raise RuntimeError("X Client not authenticated")

        try:
            # Remove @ if present
            username = username.lstrip('@')

            # Get user ID
            user = self.client.get_user(username=username)
            if not user.data:
                raise ValueError(f"User not found: {username}")

            user_id = user.data.id
            logger.info(f"Fetching tweets from user: @{username} (ID: {user_id})")

            # Get user tweets
            response = self.client.get_users_tweets(
                id=user_id,
                max_results=min(count, 100),
                tweet_fields=['created_at', 'public_metrics', 'conversation_id'],
                exclude=['retweets', 'replies']  # Optional: exclude retweets and replies
            )

            self._apply_rate_limit()

            # Normalize tweets
            tweets = []
            if response.data:
                for tweet in response.data:
                    normalized = self._normalize_tweet(tweet, user.data)
                    tweets.append(normalized)

            logger.info(f"Retrieved {len(tweets)} tweets from @{username}")
            return tweets

        except tweepy.errors.TweepyException as e:
            logger.error(f"Error getting user tweets: {e}")
            raise

    def _normalize_tweet(self, tweet: Any, author: Any = None) -> Dict[str, Any]:
        """
        Normalize tweet data into standard format.

        Args:
            tweet: Tweepy tweet object
            author: Tweepy user object

        Returns:
            Normalized post dictionary
        """
        metrics = tweet.public_metrics if hasattr(tweet, 'public_metrics') else {}

        return {
            'platform': self.platform,
            'post_id': str(tweet.id),
            'author': f"@{author.username}" if author else None,
            'content': tweet.text,
            'url': f"https://twitter.com/{author.username}/status/{tweet.id}" if author else None,
            'likes': metrics.get('like_count', 0),
            'retweets': metrics.get('retweet_count', 0),
            'replies': metrics.get('reply_count', 0),
            'created_at': tweet.created_at.isoformat() if hasattr(tweet, 'created_at') else None,
            'metadata': json.dumps({
                'quote_count': metrics.get('quote_count', 0),
                'impression_count': metrics.get('impression_count', 0),
                'conversation_id': str(tweet.conversation_id) if hasattr(tweet, 'conversation_id') else None
            })
        }

    def scrape_by_url(self, url: str) -> Optional[Dict[str, Any]]:
        """
        Scrape a specific tweet by URL.

        Args:
            url: Tweet URL (e.g., https://twitter.com/user/status/1234567890)

        Returns:
            Normalized tweet dictionary or None
        """
        if not self.client:
            raise RuntimeError("X Client not authenticated")

        try:
            # Extract tweet ID from URL
            parts = url.rstrip('/').split('/')
            tweet_id = parts[-1]

            logger.info(f"Fetching tweet ID: {tweet_id}")

            # Get tweet
            response = self.client.get_tweet(
                id=tweet_id,
                tweet_fields=['created_at', 'public_metrics', 'author_id', 'conversation_id'],
                expansions=['author_id'],
                user_fields=['username', 'name']
            )

            self._apply_rate_limit()

            if not response.data:
                logger.warning(f"Tweet not found: {tweet_id}")
                return None

            # Get author info
            author = None
            if response.includes and 'users' in response.includes:
                author = response.includes['users'][0]

            return self._normalize_tweet(response.data, author)

        except tweepy.errors.TweepyException as e:
            logger.error(f"Error fetching tweet: {e}")
            return None

    def validate_config(self) -> bool:
        """
        Validate X configuration.

        Returns:
            True if configuration is valid

        Raises:
            ValueError: If configuration is missing required fields
        """
        super().validate_config()

        # Check for at least bearer token OR full OAuth credentials
        has_bearer = bool(self.config.get('bearer_token'))
        has_oauth = all([
            self.config.get('api_key'),
            self.config.get('api_secret'),
            self.config.get('access_token'),
            self.config.get('access_token_secret')
        ])

        if not (has_bearer or has_oauth):
            raise ValueError(
                "X configuration requires either 'bearer_token' "
                "or full OAuth credentials (api_key, api_secret, access_token, access_token_secret)"
            )

        return True


def create_scraper(config: Dict[str, Any]) -> XScraper:
    """
    Factory function to create X scraper.

    Args:
        config: X configuration

    Returns:
        XScraper instance
    """
    scraper = XScraper(config)
    scraper.validate_config()
    return scraper


if __name__ == "__main__":
    # Example usage
    print("X (Twitter) Scraper Module")
    print("This module requires valid X API credentials in config.json")
