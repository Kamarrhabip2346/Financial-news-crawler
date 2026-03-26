import pytest
from unittest.mock import patch, MagicMock
from src.pipeline import run_crawl


@patch("src.pipeline.send_email")
@patch("src.pipeline.score_articles")
@patch("src.pipeline.filter_by_keywords")
@patch("src.pipeline.fetch_feeds")
def test_run_crawl_full_pipeline(mock_fetch, mock_filter, mock_score, mock_email, tmp_path):
    db_path = str(tmp_path / "test.db")

    mock_fetch.return_value = [
        {"title": "Apple Q4 earnings", "url": "https://example.com/1",
         "source": "Feed", "published_date": "2026-03-26"},
        {"title": "Fed rates unchanged", "url": "https://example.com/2",
         "source": "Feed", "published_date": "2026-03-26"},
    ]
    mock_filter.return_value = [
        {"title": "Apple Q4 earnings", "url": "https://example.com/1",
         "source": "Feed", "published_date": "2026-03-26", "matched_stocks": ["AAPL"]},
    ]
    mock_score.return_value = [
        {"title": "Apple Q4 earnings", "url": "https://example.com/1", "source": "Feed",
         "published_date": "2026-03-26", "matched_stock": "AAPL", "ai_score": 9,
         "ai_reason": "Earnings report"},
    ]

    config = {
        "watchlist": [{"ticker": "AAPL", "name": "Apple"}],
        "feeds": ["https://feed.com/rss"],
        "ai_relevance_threshold": 7,
        "schedule_interval_minutes": 30,
        "email": {"smtp_host": "smtp.gmail.com", "smtp_port": 587,
                  "sender": "a@b.com", "password": "pass", "recipient": "c@d.com"},
    }

    run_crawl(config, db_path)

    mock_fetch.assert_called_once_with(["https://feed.com/rss"])
    mock_filter.assert_called_once()
    mock_score.assert_called_once()
    mock_email.assert_called_once()


@patch("src.pipeline.send_email")
@patch("src.pipeline.score_articles")
@patch("src.pipeline.filter_by_keywords")
@patch("src.pipeline.fetch_feeds")
def test_run_crawl_skips_seen_articles(mock_fetch, mock_filter, mock_score, mock_email, tmp_path):
    db_path = str(tmp_path / "test.db")
    from src.db import Database
    db = Database(db_path)
    db.save_article(url="https://example.com/1", title="Old", source="Feed",
                    published_date="2026-03-26", matched_stock="AAPL", ai_score=9,
                    ai_reason="Already seen")
    db.close()

    mock_fetch.return_value = [
        {"title": "Old article", "url": "https://example.com/1",
         "source": "Feed", "published_date": "2026-03-26"},
    ]

    config = {
        "watchlist": [{"ticker": "AAPL", "name": "Apple"}],
        "feeds": ["https://feed.com/rss"],
        "ai_relevance_threshold": 7,
        "schedule_interval_minutes": 30,
        "email": {"smtp_host": "smtp.gmail.com", "smtp_port": 587,
                  "sender": "a@b.com", "password": "pass", "recipient": "c@d.com"},
    }

    run_crawl(config, db_path)

    mock_filter.assert_called_once_with([], config["watchlist"])
    mock_email.assert_not_called()


@patch("src.pipeline.send_email")
@patch("src.pipeline.score_articles")
@patch("src.pipeline.filter_by_keywords")
@patch("src.pipeline.fetch_feeds")
def test_run_crawl_filters_below_threshold(mock_fetch, mock_filter, mock_score, mock_email, tmp_path):
    db_path = str(tmp_path / "test.db")

    mock_fetch.return_value = [
        {"title": "Vague mention of Apple", "url": "https://example.com/1",
         "source": "Feed", "published_date": "2026-03-26"},
    ]
    mock_filter.return_value = [
        {"title": "Vague mention of Apple", "url": "https://example.com/1",
         "source": "Feed", "published_date": "2026-03-26", "matched_stocks": ["AAPL"]},
    ]
    mock_score.return_value = [
        {"title": "Vague mention of Apple", "url": "https://example.com/1", "source": "Feed",
         "published_date": "2026-03-26", "matched_stock": "AAPL", "ai_score": 3,
         "ai_reason": "Barely relevant"},
    ]

    config = {
        "watchlist": [{"ticker": "AAPL", "name": "Apple"}],
        "feeds": ["https://feed.com/rss"],
        "ai_relevance_threshold": 7,
        "schedule_interval_minutes": 30,
        "email": {"smtp_host": "smtp.gmail.com", "smtp_port": 587,
                  "sender": "a@b.com", "password": "pass", "recipient": "c@d.com"},
    }

    run_crawl(config, db_path)

    mock_email.assert_not_called()
