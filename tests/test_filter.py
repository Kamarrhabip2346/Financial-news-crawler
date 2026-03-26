import pytest
from src.filter import filter_by_keywords


def test_matches_ticker_in_title():
    watchlist = [{"ticker": "AAPL", "name": "Apple"}]
    articles = [{"title": "AAPL surges after earnings", "url": "https://example.com/1",
                 "source": "Feed", "published_date": "2026-03-26"}]
    matches = filter_by_keywords(articles, watchlist)
    assert len(matches) == 1
    assert matches[0]["matched_stocks"] == ["AAPL"]


def test_matches_company_name_case_insensitive():
    watchlist = [{"ticker": "AAPL", "name": "Apple"}]
    articles = [{"title": "apple announces new product line", "url": "https://example.com/1",
                 "source": "Feed", "published_date": "2026-03-26"}]
    matches = filter_by_keywords(articles, watchlist)
    assert len(matches) == 1
    assert matches[0]["matched_stocks"] == ["AAPL"]


def test_no_match_returns_empty():
    watchlist = [{"ticker": "AAPL", "name": "Apple"}]
    articles = [{"title": "Fed raises interest rates", "url": "https://example.com/1",
                 "source": "Feed", "published_date": "2026-03-26"}]
    matches = filter_by_keywords(articles, watchlist)
    assert len(matches) == 0


def test_matches_multiple_stocks():
    watchlist = [{"ticker": "AAPL", "name": "Apple"}, {"ticker": "TSLA", "name": "Tesla"}]
    articles = [{"title": "Apple and Tesla compete in EV market", "url": "https://example.com/1",
                 "source": "Feed", "published_date": "2026-03-26"}]
    matches = filter_by_keywords(articles, watchlist)
    assert len(matches) == 1
    assert set(matches[0]["matched_stocks"]) == {"AAPL", "TSLA"}


def test_ticker_word_boundary():
    watchlist = [{"ticker": "AI", "name": "C3.ai"}]
    articles = [
        {"title": "AI stocks rally", "url": "https://example.com/1",
         "source": "Feed", "published_date": "2026-03-26"},
        {"title": "MAIN street investors", "url": "https://example.com/2",
         "source": "Feed", "published_date": "2026-03-26"},
    ]
    matches = filter_by_keywords(articles, watchlist)
    assert len(matches) == 1
    assert matches[0]["url"] == "https://example.com/1"
