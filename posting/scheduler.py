"""
Scheduling system for SNS Automation Toolkit
Handles scheduling and automatic posting of content.
"""

from datetime import datetime
from typing import Optional
import signal
import sys

try:
    from apscheduler.schedulers.background import BackgroundScheduler
    from apscheduler.triggers.date import DateTrigger
    from apscheduler.triggers.interval import IntervalTrigger
except ImportError:
    BackgroundScheduler = None
    DateTrigger = None
    IntervalTrigger = None

from config.config_manager import ConfigManager
from storage.db_manager import DatabaseManager
from posting.post_engine import PostEngine
from utils.logger import get_logger

logger = get_logger(__name__)


class PostScheduler:
    """Scheduler for automated posting."""

    def __init__(self, config: ConfigManager, db: DatabaseManager, engine: PostEngine):
        """
        Initialize PostScheduler.

        Args:
            config: ConfigManager instance
            db: DatabaseManager instance
            engine: PostEngine instance
        """
        if BackgroundScheduler is None:
            raise ImportError(
                "APScheduler is not installed. Install it with: pip install APScheduler"
            )

        self.config = config
        self.db = db
        self.engine = engine
        self.scheduler = BackgroundScheduler()
        self.scheduler.start()

        logger.info("PostScheduler initialized")

        # Setup graceful shutdown
        signal.signal(signal.SIGINT, self._shutdown_handler)
        signal.signal(signal.SIGTERM, self._shutdown_handler)

    def _shutdown_handler(self, signum, frame):
        """Handle shutdown signals gracefully."""
        logger.info("Shutting down scheduler...")
        self.shutdown()
        sys.exit(0)

    def schedule_post(
        self,
        post_id: int,
        scheduled_time: datetime,
        platform: Optional[str] = None
    ) -> bool:
        """
        Schedule a post for future posting.

        Args:
            post_id: Database post ID
            scheduled_time: When to post
            platform: Target platform (optional)

        Returns:
            True if scheduled successfully
        """
        try:
            # Update database
            if not self.db.schedule_post(post_id, scheduled_time):
                logger.error(f"Failed to schedule post {post_id} in database")
                return False

            # Add job to scheduler
            job_id = f"post_{post_id}"
            self.scheduler.add_job(
                func=self._execute_scheduled_post,
                trigger=DateTrigger(run_date=scheduled_time),
                args=[post_id, platform],
                id=job_id,
                replace_existing=True
            )

            logger.info(f"Scheduled post {post_id} for {scheduled_time}")
            return True

        except Exception as e:
            logger.error(f"Error scheduling post: {e}")
            return False

    def _execute_scheduled_post(self, post_id: int, platform: Optional[str] = None):
        """
        Execute a scheduled post.

        Args:
            post_id: Database post ID
            platform: Target platform
        """
        logger.info(f"Executing scheduled post: {post_id}")

        try:
            success = self.engine.post_from_db(post_id, platform)

            if success:
                logger.info(f"Scheduled post {post_id} executed successfully")
            else:
                logger.error(f"Scheduled post {post_id} failed")

        except Exception as e:
            logger.error(f"Error executing scheduled post {post_id}: {e}")
            self.db.update_post_status(post_id, 'failed', error_message=str(e))

    def start_auto_posting(
        self,
        interval_minutes: int = 60,
        platform: Optional[str] = None,
        max_posts_per_run: int = 1
    ) -> str:
        """
        Start automatic posting at regular intervals.

        Args:
            interval_minutes: Interval between posting runs in minutes
            platform: Target platform
            max_posts_per_run: Maximum posts to post per run

        Returns:
            Job ID
        """
        job_id = f"auto_post_{platform or 'all'}"

        self.scheduler.add_job(
            func=self._auto_post_job,
            trigger=IntervalTrigger(minutes=interval_minutes),
            args=[platform, max_posts_per_run],
            id=job_id,
            replace_existing=True
        )

        logger.info(
            f"Started auto-posting: every {interval_minutes} minutes, "
            f"platform={platform or 'all'}, max_posts={max_posts_per_run}"
        )

        return job_id

    def _auto_post_job(self, platform: Optional[str], max_posts: int):
        """
        Auto-posting job that runs at intervals.

        Args:
            platform: Target platform
            max_posts: Maximum posts to post
        """
        logger.info(f"Running auto-post job (platform={platform or 'all'})")

        try:
            result = self.engine.post_batch(
                status='scraped',
                platform=platform,
                limit=max_posts,
                delay=5
            )

            logger.info(
                f"Auto-post job complete: {result['success']} succeeded, "
                f"{result['failed']} failed"
            )

        except Exception as e:
            logger.error(f"Error in auto-post job: {e}")

    def process_scheduled_posts(self):
        """
        Manually process all due scheduled posts.
        This is useful for one-time execution without waiting for scheduler.
        """
        logger.info("Processing scheduled posts...")

        scheduled_posts = self.db.get_scheduled_posts(due_only=True)

        if not scheduled_posts:
            logger.info("No scheduled posts due")
            return

        for post in scheduled_posts:
            self._execute_scheduled_post(post['id'])

    def cancel_scheduled_post(self, post_id: int) -> bool:
        """
        Cancel a scheduled post.

        Args:
            post_id: Database post ID

        Returns:
            True if cancelled successfully
        """
        try:
            job_id = f"post_{post_id}"

            # Remove from scheduler
            if self.scheduler.get_job(job_id):
                self.scheduler.remove_job(job_id)

            # Update database status
            self.db.update_post_status(post_id, 'scraped')

            logger.info(f"Cancelled scheduled post: {post_id}")
            return True

        except Exception as e:
            logger.error(f"Error cancelling scheduled post: {e}")
            return False

    def stop_auto_posting(self, platform: Optional[str] = None) -> bool:
        """
        Stop automatic posting.

        Args:
            platform: Platform to stop (None for all)

        Returns:
            True if stopped successfully
        """
        try:
            job_id = f"auto_post_{platform or 'all'}"

            if self.scheduler.get_job(job_id):
                self.scheduler.remove_job(job_id)
                logger.info(f"Stopped auto-posting for {platform or 'all platforms'}")
                return True
            else:
                logger.warning(f"No auto-posting job found for {platform or 'all'}")
                return False

        except Exception as e:
            logger.error(f"Error stopping auto-posting: {e}")
            return False

    def get_scheduled_jobs(self) -> list:
        """
        Get list of all scheduled jobs.

        Returns:
            List of job information dictionaries
        """
        jobs = []
        for job in self.scheduler.get_jobs():
            jobs.append({
                'id': job.id,
                'next_run_time': job.next_run_time,
                'trigger': str(job.trigger)
            })
        return jobs

    def shutdown(self):
        """Shutdown the scheduler gracefully."""
        if self.scheduler.running:
            self.scheduler.shutdown(wait=True)
            logger.info("Scheduler shut down successfully")

    def run_forever(self):
        """
        Keep the scheduler running indefinitely.
        Useful for running as a daemon.
        """
        logger.info("Scheduler running... Press Ctrl+C to exit")
        try:
            # Keep the main thread alive
            while True:
                import time
                time.sleep(1)
        except (KeyboardInterrupt, SystemExit):
            self.shutdown()


def create_scheduler(
    config: ConfigManager,
    db: DatabaseManager,
    engine: PostEngine
) -> PostScheduler:
    """
    Factory function to create PostScheduler.

    Args:
        config: ConfigManager instance
        db: DatabaseManager instance
        engine: PostEngine instance

    Returns:
        PostScheduler instance
    """
    return PostScheduler(config, db, engine)


if __name__ == "__main__":
    print("Post Scheduler Module")
    print("Use this module to schedule posts for future posting")
