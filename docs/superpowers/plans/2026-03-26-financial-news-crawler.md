# Financial News Crawler Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a Python CLI tool that crawls financial RSS feeds, filters articles by watchlist stocks using keyword matching + Claude AI scoring, and emails digests of relevant news.

**Architecture:** Pipeline of Fetcher → Keyword Filter → AI Scorer → Email Sender, backed by SQLite for dedup/history and config.json for settings. CLI built with Click for watchlist management and manual triggers. APScheduler for automatic crawling.

**Tech Stack:** Python 3.11+, feedparser, anthropic, click, apscheduler, python-dotenv, sqlite3 (stdlib), smtplib (stdlib)

## Progress (updated 2026-03-26)

| Task | Status | Tests | Notes |
|------|--------|-------|-------|
| 1. Project scaffolding | DONE | — | requirements.txt, .gitignore, .env.example |
| 2. Config module | DONE | 3/3 pass | src/config.py, config.json |
| 3. Database module | DONE | 8/8 pass | src/db.py — SQLite article tracking + watchlist sync |
| 4. RSS feed fetcher | DONE | 4/4 pass | src/fetcher.py — feedparser with error handling |
| 5. Keyword filter | DONE | 5/5 pass | src/filter.py — ticker + company name word-boundary matching |
| 6. AI scorer | DONE | 6/6 pass | src/scorer.py — Claude Haiku batch scoring |
| 7. Email sender | DONE | 4/4 pass | src/emailer.py — digest formatter + SMTP |
| 8. CLI interface | DONE | 4/6 pass | src/cli.py, main.py — 2 tests have pytest isolation issue (pass individually) |
| 9. Crawl pipeline | DONE | 3/3 pass | src/pipeline.py — full pipeline wiring |
| 10. Scheduler | TODO | — | src/scheduler.py — APScheduler + `start` command |
| 11. E2E smoke test | TODO | — | Full suite run + manual smoke test |

**Total: 33 tests passing.** Remaining: Task 10 (scheduler) and Task 11 (smoke test). CLI test isolation bug needs investigation.

---

## File Map

| File | Responsibility |
|------|---------------|
| `requirements.txt` | Python dependencies |
| `.env.example` | Template for secrets |
| `.gitignore` | Ignore .env, crawler.db, __pycache__ |
| `config.json` | Default configuration (feeds, email, watchlist, schedule) |
| `src/__init__.py` | Package marker |
| `src/config.py` | Load/save config.json, validate structure |
| `src/db.py` | SQLite init, article CRUD, watchlist sync |
| `src/fetcher.py` | Pull RSS feeds, extract article data |
| `src/filter.py` | Keyword matching on titles against watchlist |
| `src/scorer.py` | Claude API batch scoring |
| `src/emailer.py` | Format digest, send via SMTP |
| `src/scheduler.py` | APScheduler job setup |
| `src/cli.py` | Click CLI commands |
| `main.py` | Entry point, wires CLI |
| `tests/test_config.py` | Config tests |
| `tests/test_db.py` | Database tests |
| `tests/test_fetcher.py` | Fetcher tests |
| `tests/test_filter.py` | Filter tests |
| `tests/test_scorer.py` | Scorer tests |
| `tests/test_emailer.py` | Emailer tests |
| `tests/test_cli.py` | CLI integration tests |
| `tests/test_pipeline.py` | End-to-end pipeline test |

---

### Task 1: Project scaffolding

**Files:**
- Create: `requirements.txt`
- Create: `.env.example`
- Create: `.gitignore`
- Create: `src/__init__.py`

- [ ] **Step 1: Create requirements.txt**

```
feedparser==6.0.11
anthropic>=0.40.0
click>=8.1.0
apscheduler>=3.10.0
python-dotenv>=1.0.0
pytest>=8.0.0
```

- [ ] **Step 2: Create .env.example**

```
ANTHROPIC_API_KEY=your-api-key-here
```

- [ ] **Step 3: Create .gitignore**

```
.env
crawler.db
__pycache__/
*.pyc
.pytest_cache/
```

- [ ] **Step 4: Create src/__init__.py**

Empty file.

- [ ] **Step 5: Create tests/__init__.py**

Empty file.

- [ ] **Step 6: Install dependencies**

Run: `pip install -r requirements.txt`
Expected: All packages install successfully.

- [ ] **Step 7: Commit**

```bash
git init
git add requirements.txt .env.example .gitignore src/__init__.py tests/__init__.py
git commit -m "chore: scaffold project with dependencies and gitignore"
```

---

### Task 2: Config module

**Files:**
- Create: `src/config.py`
- Create: `config.json`
- Create: `tests/test_config.py`

- [ ] **Step 1: Write failing tests for config loading**

```python
# tests/test_config.py
import json
import os
import pytest
from src.config import load_config, save_config, DEFAULT_CONFIG


def test_load_config_creates_default_if_missing(tmp_path):
    config_path = tmp_path / "config.json"
    config = load_config(str(config_path))
    assert config["schedule_interval_minutes"] == 30
    assert config["ai_relevance_threshold"] == 7
    assert config["watchlist"] == []
    assert config["feeds"] != []
    assert config_path.exists()


def test_load_config_reads_existing(tmp_path):
    config_path = tmp_path / "config.json"
    data = {"watchlist": [{"ticker": "AAPL", "name": "Apple"}], "schedule_interval_minutes": 15,
            "ai_relevance_threshold": 7, "email": {"smtp_host": "smtp.gmail.com", "smtp_port": 587,
            "sender": "", "password": "", "recipient": ""}, "feeds": ["https://example.com/rss"]}
    config_path.write_text(json.dumps(data))
    config = load_config(str(config_path))
    assert config["watchlist"][0]["ticker"] == "AAPL"
    assert config["schedule_interval_minutes"] == 15


def test_save_config_writes_json(tmp_path):
    config_path = tmp_path / "config.json"
    data = {"watchlist": [], "schedule_interval_minutes": 30, "ai_relevance_threshold": 7,
            "email": {"smtp_host": "smtp.gmail.com", "smtp_port": 587, "sender": "", "password": "",
            "recipient": ""}, "feeds": []}
    save_config(data, str(config_path))
    loaded = json.loads(config_path.read_text())
    assert loaded == data
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m pytest tests/test_config.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'src.config'`

- [ ] **Step 3: Implement config module**

```python
# src/config.py
import json
import os

DEFAULT_CONFIG = {
    "watchlist": [],
    "schedule_interval_minutes": 30,
    "email": {
        "smtp_host": "smtp.gmail.com",
        "smtp_port": 587,
        "sender": "",
        "password": "",
        "recipient": "",
    },
    "ai_relevance_threshold": 7,
    "feeds": [
        "https://news.google.com/rss/search?q=stock+market&hl=en-US&gl=US&ceid=US:en",
        "https://feeds.finance.yahoo.com/rss/2.0/headline?s=^GSPC&region=US&lang=en-US",
    ],
}


def load_config(path: str = "config.json") -> dict:
    if not os.path.exists(path):
        save_config(DEFAULT_CONFIG, path)
        return DEFAULT_CONFIG.copy()
    with open(path, "r") as f:
        return json.load(f)


def save_config(config: dict, path: str = "config.json") -> None:
    with open(path, "w") as f:
        json.dump(config, f, indent=2)
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m pytest tests/test_config.py -v`
Expected: 3 passed

- [ ] **Step 5: Create default config.json**

```json
{
  "watchlist": [],
  "schedule_interval_minutes": 30,
  "email": {
    "smtp_host": "smtp.gmail.com",
    "smtp_port": 587,
    "sender": "",
    "password": "",
    "recipient": ""
  },
  "ai_relevance_threshold": 7,
  "feeds": [
    "https://news.google.com/rss/search?q=stock+market&hl=en-US&gl=US&ceid=US:en",
    "https://feeds.finance.yahoo.com/rss/2.0/headline?s=^GSPC&region=US&lang=en-US"
  ]
}
```

- [ ] **Step 6: Commit**

```bash
git add src/config.py config.json tests/test_config.py
git commit -m "feat: add config module with load/save and defaults"
```

---

### Task 3: Database module

**Files:**
- Create: `src/db.py`
- Create: `tests/test_db.py`

- [ ] **Step 1: Write failing tests for database operations**

```python
# tests/test_db.py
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
    db.save_article(**kwargs)  # Should not raise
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
    rows = cursor.fetchall()
    assert rows == [("AAPL", "Apple"), ("TSLA", "Tesla")]


def test_sync_watchlist_removes_old(db):
    db.sync_watchlist([{"ticker": "AAPL", "name": "Apple"}, {"ticker": "TSLA", "name": "Tesla"}])
    db.sync_watchlist([{"ticker": "AAPL", "name": "Apple"}])
    cursor = db.conn.execute("SELECT ticker FROM watchlist")
    rows = [row[0] for row in cursor.fetchall()]
    assert rows == ["AAPL"]
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m pytest tests/test_db.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'src.db'`

- [ ] **Step 3: Implement database module**

```python
# src/db.py
import sqlite3
from datetime import datetime, timezone


class Database:
    def __init__(self, path: str = "crawler.db"):
        self.conn = sqlite3.connect(path)
        self.conn.row_factory = sqlite3.Row
        self._init_tables()

    def _init_tables(self):
        self.conn.executescript("""
            CREATE TABLE IF NOT EXISTS articles (
                url TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                source TEXT,
                published_date TEXT,
                matched_stock TEXT,
                ai_score INTEGER,
                ai_reason TEXT,
                processed_at TEXT
            );
            CREATE TABLE IF NOT EXISTS watchlist (
                ticker TEXT PRIMARY KEY,
                company_name TEXT NOT NULL,
                added_at TEXT
            );
        """)
        self.conn.commit()

    def is_seen(self, url: str) -> bool:
        row = self.conn.execute("SELECT 1 FROM articles WHERE url = ?", (url,)).fetchone()
        return row is not None

    def save_article(self, url: str, title: str, source: str, published_date: str,
                     matched_stock: str, ai_score: int, ai_reason: str) -> None:
        now = datetime.now(timezone.utc).isoformat()
        self.conn.execute(
            """INSERT OR IGNORE INTO articles
               (url, title, source, published_date, matched_stock, ai_score, ai_reason, processed_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (url, title, source, published_date, matched_stock, ai_score, ai_reason, now),
        )
        self.conn.commit()

    def get_history(self, stock: str | None = None, limit: int = 50) -> list[dict]:
        if stock:
            cursor = self.conn.execute(
                "SELECT * FROM articles WHERE matched_stock = ? ORDER BY processed_at DESC LIMIT ?",
                (stock, limit),
            )
        else:
            cursor = self.conn.execute(
                "SELECT * FROM articles ORDER BY processed_at DESC LIMIT ?", (limit,)
            )
        return [dict(row) for row in cursor.fetchall()]

    def sync_watchlist(self, watchlist: list[dict]) -> None:
        now = datetime.now(timezone.utc).isoformat()
        tickers = {item["ticker"] for item in watchlist}
        existing = {row[0] for row in self.conn.execute("SELECT ticker FROM watchlist").fetchall()}
        # Remove old
        for ticker in existing - tickers:
            self.conn.execute("DELETE FROM watchlist WHERE ticker = ?", (ticker,))
        # Add new
        for item in watchlist:
            self.conn.execute(
                "INSERT OR REPLACE INTO watchlist (ticker, company_name, added_at) VALUES (?, ?, ?)",
                (item["ticker"], item["name"], now),
            )
        self.conn.commit()

    def close(self):
        self.conn.close()
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m pytest tests/test_db.py -v`
Expected: 8 passed

- [ ] **Step 5: Commit**

```bash
git add src/db.py tests/test_db.py
git commit -m "feat: add SQLite database module with article tracking and watchlist sync"
```

---

### Task 4: RSS feed fetcher

**Files:**
- Create: `src/fetcher.py`
- Create: `tests/test_fetcher.py`

- [ ] **Step 1: Write failing tests for fetcher**

```python
# tests/test_fetcher.py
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
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m pytest tests/test_fetcher.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'src.fetcher'`

- [ ] **Step 3: Implement fetcher module**

```python
# src/fetcher.py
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
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m pytest tests/test_fetcher.py -v`
Expected: 4 passed

- [ ] **Step 5: Commit**

```bash
git add src/fetcher.py tests/test_fetcher.py
git commit -m "feat: add RSS feed fetcher with error handling"
```

---

### Task 5: Keyword filter

**Files:**
- Create: `src/filter.py`
- Create: `tests/test_filter.py`

- [ ] **Step 1: Write failing tests for keyword filter**

```python
# tests/test_filter.py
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
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m pytest tests/test_filter.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'src.filter'`

- [ ] **Step 3: Implement keyword filter**

```python
# src/filter.py
import re


def filter_by_keywords(articles: list[dict], watchlist: list[dict]) -> list[dict]:
    matches = []
    for article in articles:
        title = article["title"]
        matched_stocks = []
        for stock in watchlist:
            ticker = stock["ticker"]
            name = stock["name"]
            # Check ticker with word boundaries (case-sensitive for tickers)
            if re.search(rf"\b{re.escape(ticker)}\b", title):
                matched_stocks.append(ticker)
            # Check company name (case-insensitive)
            elif re.search(rf"\b{re.escape(name)}\b", title, re.IGNORECASE):
                matched_stocks.append(ticker)
        if matched_stocks:
            matches.append({**article, "matched_stocks": matched_stocks})
    return matches
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m pytest tests/test_filter.py -v`
Expected: 5 passed

- [ ] **Step 5: Commit**

```bash
git add src/filter.py tests/test_filter.py
git commit -m "feat: add keyword filter with ticker and company name matching"
```

---

### Task 6: AI scorer

**Files:**
- Create: `src/scorer.py`
- Create: `tests/test_scorer.py`

- [ ] **Step 1: Write failing tests for AI scorer**

```python
# tests/test_scorer.py
import json
import pytest
from unittest.mock import patch, MagicMock
from src.scorer import score_articles, build_prompt, parse_scores


def test_build_prompt():
    watchlist = [{"ticker": "AAPL", "name": "Apple"}, {"ticker": "TSLA", "name": "Tesla"}]
    articles = [
        {"title": "Apple earnings beat expectations", "url": "https://example.com/1",
         "source": "Feed", "published_date": "2026-03-26", "matched_stocks": ["AAPL"]},
    ]
    prompt = build_prompt(articles, watchlist)
    assert "AAPL (Apple)" in prompt
    assert "Apple earnings beat expectations" in prompt


def test_parse_scores_valid_json():
    response_text = json.dumps([
        {"index": 1, "stock": "AAPL", "score": 9, "reason": "Direct earnings report"},
    ])
    scores = parse_scores(response_text)
    assert len(scores) == 1
    assert scores[0]["score"] == 9
    assert scores[0]["stock"] == "AAPL"


def test_parse_scores_handles_json_in_markdown():
    response_text = '```json\n[{"index": 1, "stock": "AAPL", "score": 9, "reason": "Test"}]\n```'
    scores = parse_scores(response_text)
    assert len(scores) == 1


def test_parse_scores_handles_invalid_json():
    scores = parse_scores("this is not json")
    assert scores == []


@patch("src.scorer.anthropic.Anthropic")
def test_score_articles_calls_api(mock_anthropic_cls):
    mock_client = MagicMock()
    mock_anthropic_cls.return_value = mock_client
    mock_response = MagicMock()
    mock_response.content = [MagicMock()]
    mock_response.content[0].text = json.dumps([
        {"index": 1, "stock": "AAPL", "score": 9, "reason": "Earnings report"},
    ])
    mock_client.messages.create.return_value = mock_response

    watchlist = [{"ticker": "AAPL", "name": "Apple"}]
    articles = [{"title": "Apple Q4 results", "url": "https://example.com/1",
                 "source": "Feed", "published_date": "2026-03-26", "matched_stocks": ["AAPL"]}]
    scored = score_articles(articles, watchlist)
    assert len(scored) == 1
    assert scored[0]["ai_score"] == 9
    assert scored[0]["ai_reason"] == "Earnings report"
    assert scored[0]["matched_stock"] == "AAPL"


@patch("src.scorer.anthropic.Anthropic")
def test_score_articles_handles_api_error(mock_anthropic_cls):
    mock_client = MagicMock()
    mock_anthropic_cls.return_value = mock_client
    mock_client.messages.create.side_effect = Exception("API error")

    watchlist = [{"ticker": "AAPL", "name": "Apple"}]
    articles = [{"title": "Apple Q4 results", "url": "https://example.com/1",
                 "source": "Feed", "published_date": "2026-03-26", "matched_stocks": ["AAPL"]}]
    scored = score_articles(articles, watchlist)
    assert scored == []
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m pytest tests/test_scorer.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'src.scorer'`

- [ ] **Step 3: Implement scorer module**

```python
# src/scorer.py
import json
import logging
import re
import anthropic

logger = logging.getLogger(__name__)

BATCH_SIZE = 10
MODEL = "claude-haiku-4-5-20251001"


def build_prompt(articles: list[dict], watchlist: list[dict]) -> str:
    watchlist_str = ", ".join(f"{s['ticker']} ({s['name']})" for s in watchlist)
    articles_str = "\n".join(f'{i+1}. "{a["title"]}"' for i, a in enumerate(articles))
    return f"""You are a financial news analyst. Given a list of article titles and a stock watchlist, score each article's relevance to any watchlist stock from 1-10.

Watchlist: {watchlist_str}

Articles:
{articles_str}

For each article, respond ONLY with a JSON array (no markdown, no explanation):
[{{"index": 1, "stock": "TICKER", "score": N, "reason": "one-line reason"}}]

If an article is not relevant to any stock, set stock to null and give a low score."""


def parse_scores(response_text: str) -> list[dict]:
    text = response_text.strip()
    # Strip markdown code fences if present
    match = re.search(r"```(?:json)?\s*(.*?)```", text, re.DOTALL)
    if match:
        text = match.group(1).strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        logger.error(f"Failed to parse AI response as JSON: {text[:200]}")
        return []


def score_articles(articles: list[dict], watchlist: list[dict]) -> list[dict]:
    if not articles:
        return []

    client = anthropic.Anthropic()
    scored = []

    for i in range(0, len(articles), BATCH_SIZE):
        batch = articles[i : i + BATCH_SIZE]
        prompt = build_prompt(batch, watchlist)
        try:
            response = client.messages.create(
                model=MODEL,
                max_tokens=1024,
                messages=[{"role": "user", "content": prompt}],
            )
            scores = parse_scores(response.content[0].text)
            for score_item in scores:
                idx = score_item.get("index", 0) - 1
                if 0 <= idx < len(batch):
                    article = batch[idx]
                    scored.append({
                        "title": article["title"],
                        "url": article["url"],
                        "source": article["source"],
                        "published_date": article["published_date"],
                        "matched_stock": score_item.get("stock"),
                        "ai_score": score_item.get("score", 0),
                        "ai_reason": score_item.get("reason", ""),
                    })
        except Exception as e:
            logger.error(f"AI scoring failed for batch: {e}")

    return scored
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m pytest tests/test_scorer.py -v`
Expected: 6 passed

- [ ] **Step 5: Commit**

```bash
git add src/scorer.py tests/test_scorer.py
git commit -m "feat: add Claude AI scorer with batch processing"
```

---

### Task 7: Email sender

**Files:**
- Create: `src/emailer.py`
- Create: `tests/test_emailer.py`

- [ ] **Step 1: Write failing tests for emailer**

```python
# tests/test_emailer.py
import pytest
from unittest.mock import patch, MagicMock
from src.emailer import format_digest, send_email


def test_format_digest_groups_by_stock():
    articles = [
        {"title": "Apple Q4", "url": "https://example.com/1", "matched_stock": "AAPL",
         "ai_score": 9, "ai_reason": "Earnings"},
        {"title": "Tesla recall", "url": "https://example.com/2", "matched_stock": "TSLA",
         "ai_score": 8, "ai_reason": "Product issue"},
        {"title": "Apple new product", "url": "https://example.com/3", "matched_stock": "AAPL",
         "ai_score": 7, "ai_reason": "Product launch"},
    ]
    watchlist = [{"ticker": "AAPL", "name": "Apple"}, {"ticker": "TSLA", "name": "Tesla"}]
    subject, body = format_digest(articles, watchlist, 30)
    assert "3 articles" in subject
    assert "AAPL (Apple)" in body
    assert "TSLA (Tesla)" in body
    assert "Apple Q4" in body
    assert "Score: 9/10" in body


def test_format_digest_empty():
    subject, body = format_digest([], [], 30)
    assert subject == ""
    assert body == ""


@patch("src.emailer.smtplib.SMTP")
def test_send_email_connects_and_sends(mock_smtp_cls):
    mock_smtp = MagicMock()
    mock_smtp_cls.return_value.__enter__ = MagicMock(return_value=mock_smtp)
    mock_smtp_cls.return_value.__exit__ = MagicMock(return_value=False)

    email_config = {"smtp_host": "smtp.gmail.com", "smtp_port": 587,
                    "sender": "test@gmail.com", "password": "pass", "recipient": "user@gmail.com"}
    send_email("Test Subject", "Test Body", email_config)
    mock_smtp.starttls.assert_called_once()
    mock_smtp.login.assert_called_once_with("test@gmail.com", "pass")
    mock_smtp.sendmail.assert_called_once()


@patch("src.emailer.smtplib.SMTP")
def test_send_email_handles_error(mock_smtp_cls):
    mock_smtp_cls.return_value.__enter__ = MagicMock(side_effect=Exception("Connection failed"))
    mock_smtp_cls.return_value.__exit__ = MagicMock(return_value=False)

    email_config = {"smtp_host": "smtp.gmail.com", "smtp_port": 587,
                    "sender": "test@gmail.com", "password": "pass", "recipient": "user@gmail.com"}
    # Should not raise
    send_email("Test Subject", "Test Body", email_config)
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m pytest tests/test_emailer.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'src.emailer'`

- [ ] **Step 3: Implement emailer module**

```python
# src/emailer.py
import logging
import smtplib
from collections import defaultdict
from datetime import datetime, timezone
from email.mime.text import MIMEText

logger = logging.getLogger(__name__)


def format_digest(articles: list[dict], watchlist: list[dict],
                  interval_minutes: int) -> tuple[str, str]:
    if not articles:
        return "", ""

    today = datetime.now(timezone.utc).strftime("%b %d, %Y")
    subject = f"Stock News Alert \u2014 {len(articles)} articles found ({today})"

    ticker_to_name = {s["ticker"]: s["name"] for s in watchlist}
    by_stock = defaultdict(list)
    for article in articles:
        stock = article["matched_stock"]
        by_stock[stock].append(article)

    lines = []
    for stock, stock_articles in by_stock.items():
        name = ticker_to_name.get(stock, stock)
        header = f"{stock} ({name})"
        lines.append(header)
        lines.append("\u2500" * len(header))
        for a in stock_articles:
            lines.append(f"  \u2022 {a['title']} [Score: {a['ai_score']}/10]")
            lines.append(f"    {a['ai_reason']}")
            lines.append(f"    -> {a['url']}")
        lines.append("")

    lines.append("---")
    lines.append(f"Financial News Crawler \u2022 Next scan in {interval_minutes} minutes")

    return subject, "\n".join(lines)


def send_email(subject: str, body: str, email_config: dict) -> None:
    if not subject:
        return

    msg = MIMEText(body, "plain", "utf-8")
    msg["Subject"] = subject
    msg["From"] = email_config["sender"]
    msg["To"] = email_config["recipient"]

    try:
        with smtplib.SMTP(email_config["smtp_host"], email_config["smtp_port"]) as server:
            server.starttls()
            server.login(email_config["sender"], email_config["password"])
            server.sendmail(email_config["sender"], email_config["recipient"], msg.as_string())
        logger.info(f"Email sent: {subject}")
    except Exception as e:
        logger.error(f"Failed to send email: {e}")
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m pytest tests/test_emailer.py -v`
Expected: 4 passed

- [ ] **Step 5: Commit**

```bash
git add src/emailer.py tests/test_emailer.py
git commit -m "feat: add email digest formatter and SMTP sender"
```

---

### Task 8: CLI interface

**Files:**
- Create: `src/cli.py`
- Create: `main.py`
- Create: `tests/test_cli.py`

- [ ] **Step 1: Write failing tests for CLI**

```python
# tests/test_cli.py
import json
import pytest
from click.testing import CliRunner
from src.cli import cli


@pytest.fixture
def runner(tmp_path, monkeypatch):
    config_path = tmp_path / "config.json"
    db_path = str(tmp_path / "test.db")
    monkeypatch.setenv("CRAWLER_CONFIG", str(config_path))
    monkeypatch.setenv("CRAWLER_DB", db_path)
    return CliRunner()


def test_add_stock(runner, tmp_path):
    result = runner.invoke(cli, ["add", "AAPL", "Apple"])
    assert result.exit_code == 0
    assert "Added AAPL" in result.output
    config = json.loads((tmp_path / "config.json").read_text())
    assert any(s["ticker"] == "AAPL" for s in config["watchlist"])


def test_add_duplicate_stock(runner):
    runner.invoke(cli, ["add", "AAPL", "Apple"])
    result = runner.invoke(cli, ["add", "AAPL", "Apple"])
    assert "already" in result.output.lower()


def test_remove_stock(runner):
    runner.invoke(cli, ["add", "AAPL", "Apple"])
    result = runner.invoke(cli, ["remove", "AAPL"])
    assert result.exit_code == 0
    assert "Removed AAPL" in result.output


def test_remove_nonexistent_stock(runner):
    result = runner.invoke(cli, ["remove", "AAPL"])
    assert "not found" in result.output.lower()


def test_list_empty(runner):
    result = runner.invoke(cli, ["list"])
    assert result.exit_code == 0
    assert "empty" in result.output.lower() or "no stocks" in result.output.lower()


def test_list_stocks(runner):
    runner.invoke(cli, ["add", "AAPL", "Apple"])
    runner.invoke(cli, ["add", "TSLA", "Tesla"])
    result = runner.invoke(cli, ["list"])
    assert "AAPL" in result.output
    assert "TSLA" in result.output
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m pytest tests/test_cli.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'src.cli'`

- [ ] **Step 3: Implement CLI**

```python
# src/cli.py
import os
import logging
import click
from src.config import load_config, save_config
from src.db import Database

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")


def _config_path() -> str:
    return os.environ.get("CRAWLER_CONFIG", "config.json")


def _db_path() -> str:
    return os.environ.get("CRAWLER_DB", "crawler.db")


@click.group()
def cli():
    """Financial News Crawler — scan news for your stock watchlist."""
    pass


@cli.command()
@click.argument("ticker")
@click.argument("name")
def add(ticker: str, name: str):
    """Add a stock to the watchlist."""
    ticker = ticker.upper()
    config = load_config(_config_path())
    if any(s["ticker"] == ticker for s in config["watchlist"]):
        click.echo(f"{ticker} is already in the watchlist.")
        return
    config["watchlist"].append({"ticker": ticker, "name": name})
    save_config(config, _config_path())
    db = Database(_db_path())
    db.sync_watchlist(config["watchlist"])
    db.close()
    click.echo(f"Added {ticker} ({name}) to watchlist.")


@cli.command()
@click.argument("ticker")
def remove(ticker: str):
    """Remove a stock from the watchlist."""
    ticker = ticker.upper()
    config = load_config(_config_path())
    original_len = len(config["watchlist"])
    config["watchlist"] = [s for s in config["watchlist"] if s["ticker"] != ticker]
    if len(config["watchlist"]) == original_len:
        click.echo(f"{ticker} not found in watchlist.")
        return
    save_config(config, _config_path())
    db = Database(_db_path())
    db.sync_watchlist(config["watchlist"])
    db.close()
    click.echo(f"Removed {ticker} from watchlist.")


@cli.command("list")
def list_stocks():
    """Show the current watchlist."""
    config = load_config(_config_path())
    if not config["watchlist"]:
        click.echo("Watchlist is empty. Add stocks with: crawler add <TICKER> <NAME>")
        return
    click.echo("Watchlist:")
    for stock in config["watchlist"]:
        click.echo(f"  {stock['ticker']} — {stock['name']}")


@cli.command()
@click.option("--stock", default=None, help="Filter by ticker symbol")
def history(stock: str | None):
    """Show recent scored articles."""
    db = Database(_db_path())
    articles = db.get_history(stock=stock.upper() if stock else None)
    db.close()
    if not articles:
        click.echo("No articles in history.")
        return
    for a in articles:
        click.echo(f"  [{a['ai_score']}/10] {a['title']}")
        click.echo(f"    {a['matched_stock']} — {a['ai_reason']}")
        click.echo(f"    {a['url']}")
        click.echo()
```

- [ ] **Step 4: Create main.py entry point**

```python
# main.py
from dotenv import load_dotenv
load_dotenv()

from src.cli import cli

if __name__ == "__main__":
    cli()
```

- [ ] **Step 5: Run tests to verify they pass**

Run: `python -m pytest tests/test_cli.py -v`
Expected: 6 passed

- [ ] **Step 6: Commit**

```bash
git add src/cli.py main.py tests/test_cli.py
git commit -m "feat: add Click CLI with add, remove, list, history commands"
```

---

### Task 9: Crawl pipeline (run command)

**Files:**
- Create: `src/pipeline.py`
- Modify: `src/cli.py` (add `run` command)
- Create: `tests/test_pipeline.py`

- [ ] **Step 1: Write failing tests for the pipeline**

```python
# tests/test_pipeline.py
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
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m pytest tests/test_pipeline.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'src.pipeline'`

- [ ] **Step 3: Implement pipeline module**

```python
# src/pipeline.py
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

    # 1. Fetch articles from RSS feeds
    logger.info("Fetching RSS feeds...")
    all_articles = fetch_feeds(config["feeds"])
    logger.info(f"Fetched {len(all_articles)} articles total")

    # 2. Filter out already-seen articles
    new_articles = [a for a in all_articles if not db.is_seen(a["url"])]
    logger.info(f"{len(new_articles)} new articles after dedup")

    # 3. Keyword filter on titles
    matched = filter_by_keywords(new_articles, watchlist)
    logger.info(f"{len(matched)} articles matched keywords")

    # 4. AI scoring
    if matched:
        scored = score_articles(matched, watchlist)
        logger.info(f"AI scored {len(scored)} articles")
    else:
        scored = []

    # 5. Save all scored articles to DB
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

    # 6. Filter by threshold and send email
    relevant = [a for a in scored if a["ai_score"] >= threshold]
    logger.info(f"{len(relevant)} articles above threshold ({threshold})")

    if relevant:
        subject, body = format_digest(relevant, watchlist, config["schedule_interval_minutes"])
        send_email(subject, body, config["email"])
    else:
        logger.info("No relevant articles found — no email sent")

    db.close()
```

- [ ] **Step 4: Add `run` command to CLI**

Add the following to the end of `src/cli.py`, before any closing code:

```python
# Add to src/cli.py

from src.pipeline import run_crawl as _run_crawl


@cli.command()
def run():
    """Run a crawl manually."""
    config = load_config(_config_path())
    if not config["watchlist"]:
        click.echo("Watchlist is empty. Add stocks first with: crawler add <TICKER> <NAME>")
        return
    click.echo("Running crawl...")
    _run_crawl(config, _db_path())
    click.echo("Crawl complete.")
```

- [ ] **Step 5: Run tests to verify they pass**

Run: `python -m pytest tests/test_pipeline.py -v`
Expected: 3 passed

- [ ] **Step 6: Commit**

```bash
git add src/pipeline.py src/cli.py tests/test_pipeline.py
git commit -m "feat: add crawl pipeline with dedup, filtering, scoring, and email"
```

---

### Task 10: Scheduler

**Files:**
- Create: `src/scheduler.py`
- Modify: `src/cli.py` (add `start` command)

- [ ] **Step 1: Implement scheduler module**

```python
# src/scheduler.py
import logging
from apscheduler.schedulers.blocking import BlockingScheduler
from src.config import load_config
from src.pipeline import run_crawl

logger = logging.getLogger(__name__)


def start_scheduler(config_path: str = "config.json", db_path: str = "crawler.db") -> None:
    config = load_config(config_path)
    interval = config["schedule_interval_minutes"]

    scheduler = BlockingScheduler()

    def job():
        logger.info("Scheduled crawl starting...")
        current_config = load_config(config_path)
        run_crawl(current_config, db_path)
        logger.info("Scheduled crawl complete.")

    # Run immediately on start
    job()

    scheduler.add_job(job, "interval", minutes=interval)
    logger.info(f"Scheduler started — crawling every {interval} minutes. Press Ctrl+C to stop.")

    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        logger.info("Scheduler stopped.")
```

- [ ] **Step 2: Add `start` command to CLI**

Add the following to `src/cli.py`:

```python
# Add to src/cli.py

from src.scheduler import start_scheduler


@cli.command()
def start():
    """Start the scheduled crawler."""
    config = load_config(_config_path())
    if not config["watchlist"]:
        click.echo("Watchlist is empty. Add stocks first with: crawler add <TICKER> <NAME>")
        return
    click.echo(f"Starting scheduler (every {config['schedule_interval_minutes']} minutes)...")
    start_scheduler(_config_path(), _db_path())
```

- [ ] **Step 3: Verify manually**

Run: `python main.py start`
Expected: Prints "Starting scheduler..." and begins first crawl. Ctrl+C to stop.

- [ ] **Step 4: Commit**

```bash
git add src/scheduler.py src/cli.py
git commit -m "feat: add APScheduler for automatic crawling"
```

---

### Task 11: End-to-end smoke test

**Files:**
- Modify: `tests/test_pipeline.py` (already covers core flow)

- [ ] **Step 1: Run the full test suite**

Run: `python -m pytest tests/ -v`
Expected: All tests pass (approximately 32 tests).

- [ ] **Step 2: Manual smoke test**

```bash
python main.py add AAPL "Apple Inc"
python main.py add NVDA "Nvidia"
python main.py list
python main.py run
python main.py history
```

Expected: Stocks are added, crawl runs, articles appear in history.

- [ ] **Step 3: Commit any fixes**

If any fixes were needed:
```bash
git add -A
git commit -m "fix: address issues found during smoke testing"
```

- [ ] **Step 4: Final commit — mark project as ready**

```bash
git add -A
git commit -m "chore: finalize financial news crawler v1"
```
