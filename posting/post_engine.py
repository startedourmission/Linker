"""
Posting Engine for SNS Automation Toolkit
Handles posting content to various social media platforms.
"""

import time
from typing import Dict, Any, Optional, List
import tweepy
import requests

from config.config_manager import ConfigManager
from storage.db_manager import DatabaseManager
from utils.logger import get_logger
from utils.validators import validate_post_content, validate_platform

logger = get_logger(__name__)


class PostEngine:
    """Engine for posting content to social media platforms."""

    def __init__(self, config: ConfigManager, db: DatabaseManager):
        """
        Initialize PostEngine.

        Args:
            config: ConfigManager instance
            db: DatabaseManager instance
        """
        self.config = config
        self.db = db
        self.clients = {}
        logger.info("PostEngine initialized")

    def _get_x_client(self) -> tweepy.Client:
        """
        Get or create X (Twitter) API client.

        Returns:
            Tweepy Client instance
        """
        if 'x_twitter' not in self.clients:
            x_config = self.config.get_platform_config('x_twitter')

            self.clients['x_twitter'] = tweepy.Client(
                bearer_token=x_config.get('bearer_token'),
                consumer_key=x_config.get('api_key'),
                consumer_secret=x_config.get('api_secret'),
                access_token=x_config.get('access_token'),
                access_token_secret=x_config.get('access_token_secret'),
                wait_on_rate_limit=True
            )

        return self.clients['x_twitter']

    def post_to_x(self, content: str) -> Dict[str, Any]:
        """
        Post content to X (Twitter).

        Args:
            content: Tweet content

        Returns:
            Dictionary with post result

        Raises:
            Exception: If posting fails
        """
        try:
            validate_post_content(content, 'x_twitter')

            client = self._get_x_client()
            response = client.create_tweet(text=content)

            if response.data:
                tweet_id = response.data['id']
                logger.info(f"Successfully posted to X: Tweet ID {tweet_id}")

                return {
                    'success': True,
                    'platform': 'x_twitter',
                    'post_id': str(tweet_id),
                    'url': f"https://twitter.com/i/web/status/{tweet_id}"
                }
            else:
                raise Exception("No response data from X API")

        except tweepy.errors.TweepyException as e:
            logger.error(f"Error posting to X: {e}")
            raise Exception(f"X posting failed: {e}")

    def post_to_linkedin(self, content: str) -> Dict[str, Any]:
        """
        Post content to LinkedIn.

        Args:
            content: Post content

        Returns:
            Dictionary with post result

        Raises:
            Exception: If posting fails
        """
        try:
            validate_post_content(content, 'linkedin')

            linkedin_config = self.config.get_platform_config('linkedin')
            access_token = linkedin_config.get('access_token')

            if not access_token:
                raise ValueError("LinkedIn access token not configured")

            # Get user URN
            headers = {
                'Authorization': f'Bearer {access_token}',
                'Content-Type': 'application/json',
                'X-Restli-Protocol-Version': '2.0.0'
            }

            # Get user info
            user_response = requests.get(
                "https://api.linkedin.com/v2/me",
                headers=headers,
                timeout=10
            )

            if user_response.status_code != 200:
                raise Exception(f"Failed to get LinkedIn user info: {user_response.status_code}")

            user_id = user_response.json().get('id')
            author_urn = f"urn:li:person:{user_id}"

            # Create post
            post_data = {
                "author": author_urn,
                "lifecycleState": "PUBLISHED",
                "specificContent": {
                    "com.linkedin.ugc.ShareContent": {
                        "shareCommentary": {
                            "text": content
                        },
                        "shareMediaCategory": "NONE"
                    }
                },
                "visibility": {
                    "com.linkedin.ugc.MemberNetworkVisibility": "PUBLIC"
                }
            }

            response = requests.post(
                "https://api.linkedin.com/v2/ugcPosts",
                headers=headers,
                json=post_data,
                timeout=10
            )

            if response.status_code == 201:
                post_id = response.json().get('id', '')
                logger.info(f"Successfully posted to LinkedIn: Post ID {post_id}")

                return {
                    'success': True,
                    'platform': 'linkedin',
                    'post_id': post_id,
                    'url': None  # LinkedIn doesn't return direct URL
                }
            else:
                raise Exception(f"LinkedIn API error: {response.status_code} - {response.text}")

        except Exception as e:
            logger.error(f"Error posting to LinkedIn: {e}")
            raise Exception(f"LinkedIn posting failed: {e}")

    def post_to_facebook(self, content: str) -> Dict[str, Any]:
        """
        Post content to Facebook.

        Args:
            content: Post content

        Returns:
            Dictionary with post result

        Raises:
            Exception: If posting fails
        """
        try:
            validate_post_content(content, 'facebook')

            fb_config = self.config.get_platform_config('facebook')
            access_token = fb_config.get('access_token')
            page_id = fb_config.get('page_id')

            if not access_token or not page_id:
                raise ValueError("Facebook access token and page_id required")

            # Post to page
            params = {
                'message': content,
                'access_token': access_token
            }

            response = requests.post(
                f"https://graph.facebook.com/v18.0/{page_id}/feed",
                params=params,
                timeout=10
            )

            if response.status_code == 200:
                post_id = response.json().get('id', '')
                logger.info(f"Successfully posted to Facebook: Post ID {post_id}")

                return {
                    'success': True,
                    'platform': 'facebook',
                    'post_id': post_id,
                    'url': f"https://facebook.com/{post_id}"
                }
            else:
                raise Exception(f"Facebook API error: {response.status_code} - {response.text}")

        except Exception as e:
            logger.error(f"Error posting to Facebook: {e}")
            raise Exception(f"Facebook posting failed: {e}")

    def post_to_threads(self, content: str) -> Dict[str, Any]:
        """
        Post content to Threads.

        Args:
            content: Post content

        Returns:
            Dictionary with post result

        Raises:
            NotImplementedError: Threads posting not yet implemented
        """
        raise NotImplementedError("Threads posting not yet implemented - awaiting official API")

    def post(self, platform: str, content: str) -> Dict[str, Any]:
        """
        Post content to specified platform.

        Args:
            platform: Platform name
            content: Post content

        Returns:
            Dictionary with post result

        Raises:
            Exception: If posting fails
        """
        platform = validate_platform(platform)

        posting_methods = {
            'x_twitter': self.post_to_x,
            'linkedin': self.post_to_linkedin,
            'facebook': self.post_to_facebook,
            'threads': self.post_to_threads
        }

        if platform not in posting_methods:
            raise ValueError(f"Unsupported platform: {platform}")

        logger.info(f"Posting to {platform}...")
        return posting_methods[platform](content)

    def post_from_db(
        self,
        post_id: int,
        platform: Optional[str] = None
    ) -> bool:
        """
        Post content from database.

        Args:
            post_id: Database post ID
            platform: Target platform (if different from scraped platform)

        Returns:
            True if posted successfully
        """
        # Get post from database
        post = self.db.get_post_by_id(post_id)
        if not post:
            logger.error(f"Post {post_id} not found in database")
            return False

        # Use specified platform or original platform
        target_platform = platform or post['platform']

        try:
            # Post content
            result = self.post(target_platform, post['content'])

            # Update database
            self.db.update_post_status(post_id, 'posted')
            logger.info(f"Post {post_id} successfully posted to {target_platform}")

            return True

        except Exception as e:
            # Update database with error
            self.db.update_post_status(post_id, 'failed', error_message=str(e))
            logger.error(f"Failed to post {post_id}: {e}")
            return False

    def post_batch(
        self,
        status: str = 'scraped',
        platform: Optional[str] = None,
        limit: int = 10,
        delay: int = 5
    ) -> Dict[str, int]:
        """
        Post multiple posts from database.

        Args:
            status: Status of posts to post (default: 'scraped')
            platform: Target platform
            limit: Maximum number of posts to post
            delay: Delay between posts in seconds

        Returns:
            Dictionary with success and failure counts
        """
        posts = self.db.get_posts_by_status(status, platform, limit)

        success_count = 0
        failure_count = 0

        for post in posts:
            try:
                if self.post_from_db(post['id'], platform):
                    success_count += 1
                else:
                    failure_count += 1

                # Delay between posts to avoid rate limits
                if delay > 0:
                    time.sleep(delay)

            except Exception as e:
                logger.error(f"Error posting {post['id']}: {e}")
                failure_count += 1

        logger.info(f"Batch posting complete: {success_count} succeeded, {failure_count} failed")

        return {
            'success': success_count,
            'failed': failure_count,
            'total': len(posts)
        }


def create_engine(config: ConfigManager, db: DatabaseManager) -> PostEngine:
    """
    Factory function to create PostEngine.

    Args:
        config: ConfigManager instance
        db: DatabaseManager instance

    Returns:
        PostEngine instance
    """
    return PostEngine(config, db)


if __name__ == "__main__":
    print("Post Engine Module")
    print("Use this module to post content to social media platforms")
