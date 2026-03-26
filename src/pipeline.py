import logging
from src.db import Database
from src.fetcher import fetch_feeds
from src.filter import filter_by_keywords
from src.scorer import score_articles
from src.emailer import format_digest, send_email

logger = logging.getLogger(__name__)


def run_crawl(config: dict, db_path: str = "crawler.db") -> None:
    db = Database(db_path)
    watchlist = config["watchlist"]
    threshold = config["ai_relevance_threshold"]

    logger.info("Fetching RSS feeds...")
    all_articles = fetch_feeds(config["feeds"])
    logger.info(f"Fetched {len(all_articles)} articles total")

    new_articles = [a for a in all_articles if not db.is_seen(a["url"])]
    logger.info(f"{len(new_articles)} new articles after dedup")

    matched = filter_by_keywords(new_articles, watchlist)
    logger.info(f"{len(matched)} articles matched keywords")

    if matched:
        scored = score_articles(matched, watchlist)
        logger.info(f"AI scored {len(scored)} articles")
    else:
        scored = []

    for article in scored:
        db.save_article(
            url=article["url"],
            title=article["title"],
            source=article["source"],
            published_date=article["published_date"],
            matched_stock=article["matched_stock"],
            ai_score=article["ai_score"],
            ai_reason=article["ai_reason"],
        )

    relevant = [a for a in scored if a["ai_score"] >= threshold]
    logger.info(f"{len(relevant)} articles above threshold ({threshold})")

    if relevant:
        subject, body = format_digest(relevant, watchlist, config["schedule_interval_minutes"])
        send_email(subject, body, config["email"])
    else:
        logger.info("No relevant articles found — no email sent")

    db.close()
