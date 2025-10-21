#!/usr/bin/env python
"""
Main CLI interface for SNS Automation Toolkit
"""

import argparse
import sys
from datetime import datetime
from typing import Optional

from config.config_manager import ConfigManager
from storage.db_manager import DatabaseManager
from posting.post_engine import PostEngine
from posting.scheduler import PostScheduler
from utils.logger import get_logger
from utils.validators import (
    validate_platform,
    validate_keyword,
    validate_count,
    validate_days,
    validate_datetime,
    validate_username
)

logger = get_logger(__name__)


def create_scraper(platform: str, config: ConfigManager):
    """
    Create a scraper for the specified platform.

    Args:
        platform: Platform name
        config: ConfigManager instance

    Returns:
        Scraper instance
    """
    platform = validate_platform(platform)
    platform_config = config.get_platform_config(platform)

    if platform == 'x_twitter':
        from scrapers.x_scraper import create_scraper
    elif platform == 'threads':
        from scrapers.threads_scraper import create_scraper
    elif platform == 'linkedin':
        from scrapers.linkedin_scraper import create_scraper
    elif platform == 'facebook':
        from scrapers.facebook_scraper import create_scraper
    else:
        raise ValueError(f"Unsupported platform: {platform}")

    return create_scraper(platform_config)


def command_scrape(args, config: ConfigManager, db: DatabaseManager):
    """Handle scrape command."""
    try:
        # Validate inputs
        platform = validate_platform(args.platform)

        if args.keyword:
            validate_keyword(args.keyword)
        if args.count:
            validate_count(args.count)
        if args.days:
            validate_days(args.days)
        if args.account:
            args.account = validate_username(args.account)

        # Check if platform is configured
        if not config.is_platform_configured(platform):
            logger.error(f"{platform} is not configured. Please update config.json")
            return

        # Create scraper
        logger.info(f"Initializing {platform} scraper...")
        scraper = create_scraper(platform, config)

        # Scrape
        posts = scraper.scrape(
            keyword=args.keyword,
            username=args.account,
            url=args.url,
            count=args.count,
            days=args.days,
            min_likes=args.min_likes
        )

        # Save to database
        saved_count = 0
        for post in posts:
            try:
                db.add_post(
                    platform=post['platform'],
                    content=post['content'],
                    post_id=post.get('post_id'),
                    author=post.get('author'),
                    url=post.get('url'),
                    likes=post.get('likes', 0),
                    retweets=post.get('retweets', 0),
                    replies=post.get('replies', 0),
                    metadata=post.get('metadata')
                )
                saved_count += 1
            except Exception as e:
                logger.warning(f"Duplicate or error saving post: {e}")

        logger.info(f"Scraping complete! Saved {saved_count} new posts to database")
        print(f"\nSuccessfully scraped and saved {saved_count} posts!")

    except Exception as e:
        logger.error(f"Scraping failed: {e}")
        print(f"Error: {e}")
        sys.exit(1)


def command_post(args, config: ConfigManager, db: DatabaseManager):
    """Handle post command."""
    try:
        platform = validate_platform(args.platform) if args.platform else None

        engine = PostEngine(config, db)

        if args.id:
            # Post specific post by ID
            success = engine.post_from_db(args.id, platform)
            if success:
                print(f"Successfully posted content (ID: {args.id})")
            else:
                print(f"Failed to post content (ID: {args.id})")
                sys.exit(1)
        else:
            # Post batch
            result = engine.post_batch(
                status='scraped',
                platform=platform,
                limit=args.count,
                delay=args.delay
            )

            print(f"\nPosting complete!")
            print(f"  Successful: {result['success']}")
            print(f"  Failed: {result['failed']}")
            print(f"  Total: {result['total']}")

    except Exception as e:
        logger.error(f"Posting failed: {e}")
        print(f"Error: {e}")
        sys.exit(1)


def command_schedule(args, config: ConfigManager, db: DatabaseManager):
    """Handle schedule command."""
    try:
        if not args.id:
            print("Error: Post ID required for scheduling")
            sys.exit(1)

        if not args.datetime:
            print("Error: Datetime required for scheduling")
            sys.exit(1)

        # Validate datetime
        scheduled_time = validate_datetime(args.datetime)

        # Create engine and scheduler
        engine = PostEngine(config, db)
        scheduler = PostScheduler(config, db, engine)

        # Schedule post
        platform = validate_platform(args.platform) if args.platform else None
        success = scheduler.schedule_post(args.id, scheduled_time, platform)

        if success:
            print(f"Post {args.id} scheduled for {scheduled_time}")
            print("Run 'python main.py daemon' to start the scheduler daemon")
        else:
            print(f"Failed to schedule post {args.id}")
            sys.exit(1)

    except Exception as e:
        logger.error(f"Scheduling failed: {e}")
        print(f"Error: {e}")
        sys.exit(1)


def command_list(args, config: ConfigManager, db: DatabaseManager):
    """Handle list command."""
    try:
        if args.status:
            posts = db.get_posts_by_status(args.status, args.platform, args.limit)
            print(f"\nPosts with status '{args.status}':")
        else:
            posts = db.get_all_posts(args.platform, args.limit)
            print(f"\nAll posts:")

        if not posts:
            print("No posts found")
            return

        print(f"{'ID':<6} {'Platform':<12} {'Author':<20} {'Content':<50} {'Status':<10}")
        print("-" * 100)

        for post in posts:
            content = post['content'][:47] + "..." if len(post['content']) > 50 else post['content']
            author = post['author'] or "N/A"
            print(f"{post['id']:<6} {post['platform']:<12} {author:<20} {content:<50} {post['status']:<10}")

        print(f"\nTotal: {len(posts)} posts")

    except Exception as e:
        logger.error(f"Listing failed: {e}")
        print(f"Error: {e}")
        sys.exit(1)


def command_delete(args, config: ConfigManager, db: DatabaseManager):
    """Handle delete command."""
    try:
        if not args.id:
            print("Error: Post ID required")
            sys.exit(1)

        success = db.delete_post(args.id)

        if success:
            print(f"Post {args.id} deleted successfully")
        else:
            print(f"Post {args.id} not found")
            sys.exit(1)

    except Exception as e:
        logger.error(f"Deletion failed: {e}")
        print(f"Error: {e}")
        sys.exit(1)


def command_stats(args, config: ConfigManager, db: DatabaseManager):
    """Handle stats command."""
    try:
        stats = db.get_statistics()

        print("\n=== Database Statistics ===")
        print(f"Total posts: {stats['total_posts']}")

        print("\nBy status:")
        for status, count in stats['by_status'].items():
            print(f"  {status}: {count}")

        print("\nBy platform:")
        for platform, count in stats['by_platform'].items():
            print(f"  {platform}: {count}")

    except Exception as e:
        logger.error(f"Stats failed: {e}")
        print(f"Error: {e}")
        sys.exit(1)


def command_daemon(args, config: ConfigManager, db: DatabaseManager):
    """Handle daemon command."""
    try:
        print("Starting scheduler daemon...")
        print("This will process scheduled posts automatically")
        print("Press Ctrl+C to stop\n")

        engine = PostEngine(config, db)
        scheduler = PostScheduler(config, db, engine)

        # Process any due scheduled posts immediately
        scheduler.process_scheduled_posts()

        # Run forever
        scheduler.run_forever()

    except KeyboardInterrupt:
        print("\nShutting down daemon...")
    except Exception as e:
        logger.error(f"Daemon failed: {e}")
        print(f"Error: {e}")
        sys.exit(1)


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="SNS Automation Toolkit - Scrape and post to social media",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )

    subparsers = parser.add_subparsers(dest='command', help='Commands')

    # Scrape command
    scrape_parser = subparsers.add_parser('scrape', help='Scrape content from social media')
    scrape_parser.add_argument('--platform', required=True, help='Platform (x, threads, linkedin, facebook)')
    scrape_parser.add_argument('--keyword', help='Search keyword')
    scrape_parser.add_argument('--account', help='Account username to scrape from')
    scrape_parser.add_argument('--url', help='Specific post URL to scrape')
    scrape_parser.add_argument('--count', type=int, default=10, help='Number of posts to scrape (default: 10)')
    scrape_parser.add_argument('--days', type=int, help='Look back N days')
    scrape_parser.add_argument('--min-likes', type=int, default=0, help='Minimum likes (default: 0)')

    # Post command
    post_parser = subparsers.add_parser('post', help='Post content to social media')
    post_parser.add_argument('--platform', help='Target platform (default: use original platform)')
    post_parser.add_argument('--id', type=int, help='Specific post ID to post')
    post_parser.add_argument('--count', type=int, default=1, help='Number of posts to post (default: 1)')
    post_parser.add_argument('--delay', type=int, default=5, help='Delay between posts in seconds (default: 5)')

    # Schedule command
    schedule_parser = subparsers.add_parser('schedule', help='Schedule a post for future posting')
    schedule_parser.add_argument('--id', type=int, required=True, help='Post ID to schedule')
    schedule_parser.add_argument('--datetime', required=True, help='Schedule datetime (YYYY-MM-DD HH:MM)')
    schedule_parser.add_argument('--platform', help='Target platform (default: use original platform)')

    # List command
    list_parser = subparsers.add_parser('list', help='List posts in database')
    list_parser.add_argument('--status', help='Filter by status (scraped, scheduled, posted, failed)')
    list_parser.add_argument('--platform', help='Filter by platform')
    list_parser.add_argument('--limit', type=int, default=20, help='Limit number of results (default: 20)')

    # Delete command
    delete_parser = subparsers.add_parser('delete', help='Delete a post from database')
    delete_parser.add_argument('--id', type=int, required=True, help='Post ID to delete')

    # Stats command
    stats_parser = subparsers.add_parser('stats', help='Show database statistics')

    # Daemon command
    daemon_parser = subparsers.add_parser('daemon', help='Run scheduler daemon for automated posting')

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(1)

    # Initialize config and database
    try:
        config = ConfigManager()
        db = DatabaseManager()
    except FileNotFoundError as e:
        print(f"\n{e}\n")
        sys.exit(1)
    except Exception as e:
        print(f"Initialization error: {e}")
        sys.exit(1)

    # Route to command handlers
    commands = {
        'scrape': command_scrape,
        'post': command_post,
        'schedule': command_schedule,
        'list': command_list,
        'delete': command_delete,
        'stats': command_stats,
        'daemon': command_daemon
    }

    handler = commands.get(args.command)
    if handler:
        handler(args, config, db)
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
