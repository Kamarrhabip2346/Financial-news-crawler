import logging
import feedparser

logger = logging.getLogger(__name__)


def parse_feed(feed) -> list[dict]:
    source = feed.feed.get("title", "Unknown")
    articles = []
    for entry in feed.entries:
        articles.append({
            "title": entry.title,
            "url": entry.link,
            "published_date": entry.get("published", ""),
            "source": source,
        })
    return articles


def fetch_feeds(feed_urls: list[str]) -> list[dict]:
    all_articles = []
    for url in feed_urls:
        try:
            feed = feedparser.parse(url)
            if feed.bozo and not feed.entries:
                logger.warning(f"Failed to parse feed: {url}")
                continue
            articles = parse_feed(feed)
            logger.info(f"Fetched {len(articles)} articles from {url}")
            all_articles.extend(articles)
        except Exception as e:
            logger.error(f"Error fetching feed {url}: {e}")
    return all_articles
