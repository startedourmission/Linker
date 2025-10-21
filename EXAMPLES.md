# Usage Examples

This document provides practical examples for using the SNS Automation Toolkit.

## Table of Contents

1. [Initial Setup](#initial-setup)
2. [Scraping Examples](#scraping-examples)
3. [Posting Examples](#posting-examples)
4. [Scheduling Examples](#scheduling-examples)
5. [Database Management](#database-management)
6. [Advanced Usage](#advanced-usage)

## Initial Setup

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure API Credentials

Copy the example configuration:

```bash
cp config.json.example config.json
```

Edit `config.json` with your API credentials:

```json
{
  "x_twitter": {
    "api_key": "your_actual_key",
    "api_secret": "your_actual_secret",
    "access_token": "your_actual_token",
    "access_token_secret": "your_actual_token_secret",
    "bearer_token": "your_actual_bearer_token"
  }
}
```

## Scraping Examples

### Search by Keyword on X (Twitter)

```bash
# Search for "Python" tweets, get 20 results
python main.py scrape --platform x --keyword "Python" --count 20

# Search for "AI" tweets from the last 7 days
python main.py scrape --platform x --keyword "AI" --days 7

# Search with minimum likes filter
python main.py scrape --platform x --keyword "Machine Learning" --min-likes 100
```

### Scrape from Specific Account

```bash
# Get latest 10 tweets from @elonmusk
python main.py scrape --platform x --account elonmusk --count 10

# Get tweets from last 30 days
python main.py scrape --platform x --account openai --days 30
```

### Scrape Specific Post by URL

```bash
# Scrape a specific tweet
python main.py scrape --platform x --url "https://twitter.com/user/status/1234567890"
```

### LinkedIn Scraping

```bash
# Search LinkedIn posts
python main.py scrape --platform linkedin --keyword "data science" --count 15
```

### Facebook Scraping

```bash
# Get posts from a Facebook page
python main.py scrape --platform facebook --account "your_page_id" --count 20
```

## Posting Examples

### Post Single Item

```bash
# Post a specific scraped post (by ID)
python main.py post --id 1

# Post to a different platform
python main.py post --id 1 --platform linkedin
```

### Batch Posting

```bash
# Post 5 scraped posts to X
python main.py post --platform x --count 5

# Post with 10 second delay between posts
python main.py post --platform x --count 3 --delay 10
```

## Scheduling Examples

### Schedule a Post

```bash
# Schedule post ID 1 for specific datetime
python main.py schedule --id 1 --datetime "2024-12-25 10:00"

# Schedule to different platform
python main.py schedule --id 1 --datetime "2024-12-25 15:30" --platform linkedin
```

### Run Scheduler Daemon

```bash
# Start the scheduler daemon (processes scheduled posts automatically)
python main.py daemon
```

The daemon will:
- Process scheduled posts when their time arrives
- Continue running until you press Ctrl+C
- Handle graceful shutdown

## Database Management

### List Posts

```bash
# List all posts
python main.py list

# List only scraped posts
python main.py list --status scraped

# List posts from specific platform
python main.py list --platform x_twitter

# List with limit
python main.py list --limit 50
```

### View Statistics

```bash
# Show database statistics
python main.py stats
```

Output example:
```
=== Database Statistics ===
Total posts: 150

By status:
  scraped: 80
  posted: 50
  scheduled: 15
  failed: 5

By platform:
  x_twitter: 100
  linkedin: 30
  facebook: 20
```

### Delete Posts

```bash
# Delete a specific post
python main.py delete --id 1
```

## Advanced Usage

### Chaining Commands

```bash
# Scrape and then post immediately
python main.py scrape --platform x --keyword "Python" --count 5
python main.py post --platform x --count 5 --delay 5
```

### Cross-Platform Posting

```bash
# Scrape from X and post to LinkedIn
python main.py scrape --platform x --keyword "Tech News" --count 10
python main.py post --platform linkedin --count 10
```

### Scheduled Automation Workflow

```bash
# 1. Scrape content
python main.py scrape --platform x --keyword "AI News" --count 20

# 2. Review scraped posts
python main.py list --status scraped

# 3. Schedule posts throughout the day
python main.py schedule --id 1 --datetime "2024-12-20 09:00"
python main.py schedule --id 2 --datetime "2024-12-20 12:00"
python main.py schedule --id 3 --datetime "2024-12-20 15:00"
python main.py schedule --id 4 --datetime "2024-12-20 18:00"

# 4. Start daemon to auto-post at scheduled times
python main.py daemon
```

### Python Script Usage

You can also use the toolkit in your own Python scripts:

```python
from config.config_manager import ConfigManager
from storage.db_manager import DatabaseManager
from posting.post_engine import PostEngine
from scrapers.x_scraper import XScraper

# Initialize
config = ConfigManager()
db = DatabaseManager()

# Scrape
x_config = config.get_platform_config('x_twitter')
scraper = XScraper(x_config)
scraper.authenticate()

posts = scraper.search_by_keyword("Python", count=10)

# Save to database
for post in posts:
    db.add_post(
        platform=post['platform'],
        content=post['content'],
        post_id=post.get('post_id'),
        author=post.get('author'),
        url=post.get('url'),
        likes=post.get('likes', 0)
    )

# Post
engine = PostEngine(config, db)
engine.post_batch(status='scraped', platform='x_twitter', limit=5)
```

## Tips and Best Practices

1. **Rate Limits**: Always use appropriate delays between posts to avoid API rate limits
2. **Content Review**: Review scraped content before posting to ensure quality
3. **Scheduling**: Use scheduling for optimal posting times
4. **Backup**: Regularly backup your `posts.db` database
5. **Security**: Never commit `config.json` to version control
6. **Testing**: Test with small counts first before running large batches

## Troubleshooting

### Authentication Errors

```bash
# Check if your credentials are configured
python -c "from config.config_manager import ConfigManager; c = ConfigManager(); print(c.list_configured_platforms())"
```

### Check Logs

Logs are written to `sns_toolkit.log`:

```bash
tail -f sns_toolkit.log
```

### Database Issues

```bash
# View database statistics
python main.py stats

# Check specific posts
python main.py list --limit 10
```

## Platform-Specific Notes

### X (Twitter)
- Requires Twitter Developer account and API v2 access
- Rate limits: 50 requests per 15 minutes (varies by endpoint)
- Character limit: 280 characters

### LinkedIn
- Requires LinkedIn Developer account
- Limited search capabilities without Marketing Developer Platform
- Character limit: 3000 characters

### Facebook
- Requires Facebook App and Page Access Token
- Search limited to pages you manage
- Character limit: 63,206 characters

### Threads
- Currently has limited/no official API
- Implementation pending API availability
- Character limit: 500 characters
