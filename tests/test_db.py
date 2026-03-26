import pytest
from src.db import Database


@pytest.fixture
def db(tmp_path):
    db_path = str(tmp_path / "test.db")
    database = Database(db_path)
    yield database
    database.close()


def test_init_creates_tables(db):
    cursor = db.conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = {row[0] for row in cursor.fetchall()}
    assert "articles" in tables
    assert "watchlist" in tables


def test_is_seen_returns_false_for_new_url(db):
    assert db.is_seen("https://example.com/article1") is False


def test_save_article_and_is_seen(db):
    db.save_article(
        url="https://example.com/article1",
        title="Test Article",
        source="TestFeed",
        published_date="2026-03-26T10:00:00",
        matched_stock="AAPL",
        ai_score=8,
        ai_reason="Direct mention",
    )
    assert db.is_seen("https://example.com/article1") is True


def test_save_article_duplicate_ignored(db):
    kwargs = dict(url="https://example.com/dup", title="Dup", source="Feed",
                  published_date="2026-03-26T10:00:00", matched_stock="AAPL",
                  ai_score=5, ai_reason="Test")
    db.save_article(**kwargs)
    db.save_article(**kwargs)
    rows = db.conn.execute("SELECT COUNT(*) FROM articles WHERE url=?",
                           ("https://example.com/dup",)).fetchone()
    assert rows[0] == 1


def test_get_history(db):
    db.save_article(url="https://example.com/a1", title="Article 1", source="Feed",
                    published_date="2026-03-26T10:00:00", matched_stock="AAPL",
                    ai_score=9, ai_reason="Earnings")
    db.save_article(url="https://example.com/a2", title="Article 2", source="Feed",
                    published_date="2026-03-26T11:00:00", matched_stock="TSLA",
                    ai_score=7, ai_reason="Competitor news")
    history = db.get_history()
    assert len(history) == 2


def test_get_history_filtered_by_stock(db):
    db.save_article(url="https://example.com/a1", title="Article 1", source="Feed",
                    published_date="2026-03-26T10:00:00", matched_stock="AAPL",
                    ai_score=9, ai_reason="Earnings")
    db.save_article(url="https://example.com/a2", title="Article 2", source="Feed",
                    published_date="2026-03-26T11:00:00", matched_stock="TSLA",
                    ai_score=7, ai_reason="Competitor news")
    history = db.get_history(stock="AAPL")
    assert len(history) == 1
    assert history[0]["matched_stock"] == "AAPL"


def test_sync_watchlist(db):
    watchlist = [{"ticker": "AAPL", "name": "Apple"}, {"ticker": "TSLA", "name": "Tesla"}]
    db.sync_watchlist(watchlist)
    cursor = db.conn.execute("SELECT ticker, company_name FROM watchlist ORDER BY ticker")
    rows = [tuple(row) for row in cursor.fetchall()]
    assert rows == [("AAPL", "Apple"), ("TSLA", "Tesla")]


def test_sync_watchlist_removes_old(db):
    db.sync_watchlist([{"ticker": "AAPL", "name": "Apple"}, {"ticker": "TSLA", "name": "Tesla"}])
    db.sync_watchlist([{"ticker": "AAPL", "name": "Apple"}])
    cursor = db.conn.execute("SELECT ticker FROM watchlist")
    rows = [row[0] for row in cursor.fetchall()]
    assert rows == ["AAPL"]
