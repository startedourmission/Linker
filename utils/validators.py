"""
Input validation utilities for SNS Automation Toolkit
"""

import re
from datetime import datetime
from typing import Optional
from urllib.parse import urlparse


def validate_keyword(keyword: str) -> bool:
    """
    Validate search keyword.

    Args:
        keyword: Search keyword

    Returns:
        True if valid

    Raises:
        ValueError: If keyword is invalid
    """
    if not keyword or not keyword.strip():
        raise ValueError("Keyword cannot be empty")
    if len(keyword) > 500:
        raise ValueError("Keyword is too long (max 500 characters)")
    return True


def validate_platform(platform: str) -> str:
    """
    Validate and normalize platform name.

    Args:
        platform: Platform name

    Returns:
        Normalized platform name

    Raises:
        ValueError: If platform is not supported
    """
    valid_platforms = {
        "x": "x_twitter",
        "twitter": "x_twitter",
        "x_twitter": "x_twitter",
        "threads": "threads",
        "linkedin": "linkedin",
        "facebook": "facebook",
        "fb": "facebook"
    }

    platform_lower = platform.lower().strip()
    if platform_lower not in valid_platforms:
        raise ValueError(
            f"Unsupported platform: {platform}. "
            f"Valid platforms: {', '.join(set(valid_platforms.values()))}"
        )

    return valid_platforms[platform_lower]


def validate_count(count: int) -> bool:
    """
    Validate post count.

    Args:
        count: Number of posts to scrape

    Returns:
        True if valid

    Raises:
        ValueError: If count is invalid
    """
    if count < 1:
        raise ValueError("Count must be at least 1")
    if count > 1000:
        raise ValueError("Count is too large (max 1000)")
    return True


def validate_days(days: int) -> bool:
    """
    Validate days parameter.

    Args:
        days: Number of days

    Returns:
        True if valid

    Raises:
        ValueError: If days is invalid
    """
    if days < 1:
        raise ValueError("Days must be at least 1")
    if days > 365:
        raise ValueError("Days is too large (max 365)")
    return True


def validate_url(url: str) -> bool:
    """
    Validate URL format.

    Args:
        url: URL to validate

    Returns:
        True if valid

    Raises:
        ValueError: If URL is invalid
    """
    try:
        result = urlparse(url)
        if not all([result.scheme, result.netloc]):
            raise ValueError("Invalid URL format")
        return True
    except Exception:
        raise ValueError("Invalid URL format")


def validate_datetime(datetime_str: str) -> datetime:
    """
    Validate and parse datetime string.

    Args:
        datetime_str: Datetime string in format 'YYYY-MM-DD HH:MM'

    Returns:
        Parsed datetime object

    Raises:
        ValueError: If datetime format is invalid
    """
    formats = [
        '%Y-%m-%d %H:%M',
        '%Y-%m-%d %H:%M:%S',
        '%Y/%m/%d %H:%M',
        '%Y-%m-%d'
    ]

    for fmt in formats:
        try:
            dt = datetime.strptime(datetime_str, fmt)
            if dt < datetime.now():
                raise ValueError("Scheduled time must be in the future")
            return dt
        except ValueError:
            continue

    raise ValueError(
        f"Invalid datetime format: {datetime_str}. "
        f"Expected format: YYYY-MM-DD HH:MM"
    )


def validate_username(username: str) -> str:
    """
    Validate and normalize username/handle.

    Args:
        username: Username or handle

    Returns:
        Normalized username

    Raises:
        ValueError: If username is invalid
    """
    if not username or not username.strip():
        raise ValueError("Username cannot be empty")

    # Remove @ if present
    username = username.strip().lstrip('@')

    # Check for valid characters (alphanumeric, underscore, hyphen)
    if not re.match(r'^[a-zA-Z0-9_-]+$', username):
        raise ValueError("Username contains invalid characters")

    if len(username) > 50:
        raise ValueError("Username is too long (max 50 characters)")

    return username


def validate_post_content(content: str, platform: str) -> bool:
    """
    Validate post content length based on platform limits.

    Args:
        content: Post content
        platform: Platform name

    Returns:
        True if valid

    Raises:
        ValueError: If content exceeds platform limits
    """
    if not content or not content.strip():
        raise ValueError("Post content cannot be empty")

    # Platform character limits
    limits = {
        "x_twitter": 280,
        "threads": 500,
        "linkedin": 3000,
        "facebook": 63206
    }

    platform = validate_platform(platform)
    limit = limits.get(platform, 280)

    if len(content) > limit:
        raise ValueError(
            f"Content exceeds {platform} limit of {limit} characters "
            f"(current: {len(content)})"
        )

    return True
