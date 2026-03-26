import pytest
from unittest.mock import patch, MagicMock
from src.fetcher import fetch_feeds, parse_feed


def _make_entry(title, link, published="Wed, 26 Mar 2026 10:00:00 GMT"):
    entry = MagicMock()
    entry.title = title
    entry.link = link
    entry.get.side_effect = lambda k, default="": {"published": published}.get(k, default)
    return entry


def _make_feed(entries, href="https://example.com/rss"):
    feed = MagicMock()
    feed.entries = entries
    feed.href = href
    feed.bozo = False
    feed.feed = MagicMock()
    feed.feed.get.return_value = "TestFeed"
    return feed


def test_parse_feed_extracts_articles():
    entries = [_make_entry("Article 1", "https://example.com/1"),
               _make_entry("Article 2", "https://example.com/2")]
    feed = _make_feed(entries)
    articles = parse_feed(feed)
    assert len(articles) == 2
    assert articles[0]["title"] == "Article 1"
    assert articles[0]["url"] == "https://example.com/1"
    assert articles[0]["source"] == "TestFeed"


def test_parse_feed_handles_empty():
    feed = _make_feed([])
    articles = parse_feed(feed)
    assert articles == []


@patch("src.fetcher.feedparser.parse")
def test_fetch_feeds_aggregates_multiple(mock_parse):
    feed1 = _make_feed([_make_entry("A1", "https://example.com/1")], "https://feed1.com")
    feed2 = _make_feed([_make_entry("A2", "https://example.com/2")], "https://feed2.com")
    mock_parse.side_effect = [feed1, feed2]
    articles = fetch_feeds(["https://feed1.com", "https://feed2.com"])
    assert len(articles) == 2


@patch("src.fetcher.feedparser.parse")
def test_fetch_feeds_skips_broken_feed(mock_parse):
    good_feed = _make_feed([_make_entry("A1", "https://example.com/1")])
    bad_feed = MagicMock()
    bad_feed.bozo = True
    bad_feed.entries = []
    mock_parse.side_effect = [bad_feed, good_feed]
    articles = fetch_feeds(["https://bad.com", "https://good.com"])
    assert len(articles) == 1
