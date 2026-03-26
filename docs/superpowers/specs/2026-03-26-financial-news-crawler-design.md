# Financial News Crawler — Design Spec

## Overview

A Python-based financial news crawler that scans RSS feeds, identifies articles relevant to a user-defined stock watchlist using a two-tier filtering system (keyword matching + Claude AI scoring), and delivers email digests of relevant news.

## Goals

- Crawl free financial news sources (RSS feeds) for articles mentioning watchlist stocks
- Use tiered relevance detection: fast keyword filter on titles, then AI scoring on the shortlist
- Deliver relevant articles via email digest
- Support both scheduled (automatic) and on-demand (manual) crawling
- Manage the watchlist via CLI commands and a config file
- Track seen articles to prevent duplicates

## Architecture

```
[RSS Feeds] -> [Fetcher] -> [Title Keyword Filter] -> [Claude AI Scorer] -> [Email Sender]
                                                                                  |
[CLI] -> [Watchlist Manager] <-> [config.json]                              [SQLite DB]
              |                                                        (dedup + history)
        [Manual Trigger]
```

### Components

1. **Fetcher** — pulls articles from RSS feeds (Yahoo Finance, Google News, MarketWatch, Reuters)
2. **Keyword Filter** — fast first pass: checks if any watchlist ticker/company name appears in the article title
3. **AI Scorer** — sends shortlisted titles to Claude API in batches, scores relevance 1-10 with a one-line reason
4. **Email Sender** — formats relevant articles (score >= threshold) into a digest email via Gmail SMTP
5. **Watchlist Manager** — CLI commands + config.json for managing tickers
6. **Scheduler** — APScheduler runs the pipeline on a configurable interval
7. **SQLite DB** — stores seen article URLs to prevent duplicates, plus a history of scored articles

## Data Flow

1. Fetcher pulls RSS feeds, extracts title, URL, published date, source
2. Check URL against SQLite `articles` table, skip if already processed
3. Keyword filter scans title for ticker symbols and company names (e.g., "AAPL" or "Apple")
4. Matches get sent to Claude API in batches (up to 10 titles per request to minimize API calls)
5. Articles scoring >= threshold (default 7) are flagged as relevant
6. All processed articles are saved to SQLite with score and reason
7. Relevant articles are queued for email digest

## Database Schema (SQLite)

### `articles` table

| Column         | Type    | Notes                    |
|----------------|---------|--------------------------|
| url            | TEXT    | UNIQUE, primary key      |
| title          | TEXT    | NOT NULL                 |
| source         | TEXT    | Feed source name         |
| published_date | TEXT    | ISO 8601                 |
| matched_stock  | TEXT    | Ticker that matched      |
| ai_score       | INTEGER | 1-10 relevance score     |
| ai_reason      | TEXT    | One-line explanation      |
| processed_at   | TEXT    | ISO 8601 timestamp       |

### `watchlist` table

| Column       | Type | Notes                        |
|--------------|------|------------------------------|
| ticker       | TEXT | UNIQUE, primary key          |
| company_name | TEXT | NOT NULL                     |
| added_at     | TEXT | ISO 8601 timestamp           |

## Configuration (`config.json`)

```json
{
  "watchlist": [
    { "ticker": "AAPL", "name": "Apple" },
    { "ticker": "TSLA", "name": "Tesla" }
  ],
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
    "https://finance.yahoo.com/news/rssindex",
    "https://news.google.com/rss/topics/CAAqJggKIiBDQkFTRWdvSUwyMHZNRGx6TVdZU0FtVnVHZ0pWVXlnQVAB"
  ]
}
```

The config file is the source of truth. CLI commands read/write this file and sync with the SQLite watchlist table.

## CLI Interface

Built with Python `click` library.

```
crawler add <TICKER> <COMPANY_NAME>   # Add stock to watchlist
crawler remove <TICKER>               # Remove stock from watchlist
crawler list                          # Show current watchlist
crawler run                           # Trigger a crawl manually
crawler history                       # Show recent scored articles
crawler history --stock <TICKER>      # Filter history by stock
```

## AI Scoring

Uses `claude-haiku-4-5-20251001` for cost efficiency. Titles are batched (up to 10 per request) with the following prompt structure:

```
You are a financial news analyst. Given a list of article titles and a stock
watchlist, score each article's relevance to any watchlist stock from 1-10.

Watchlist: AAPL (Apple), TSLA (Tesla), NVDA (Nvidia)

Articles:
1. "Apple Reports Record Q4 Revenue"
2. "Fed Raises Interest Rates Again"
3. "New AI Chip Competition Heats Up"

For each article, respond in JSON:
[
  { "index": 1, "stock": "AAPL", "score": 9, "reason": "Direct earnings report" },
  { "index": 2, "stock": null, "score": 2, "reason": "Macro news, not stock-specific" },
  { "index": 3, "stock": "NVDA", "score": 7, "reason": "AI chip competition impacts Nvidia" }
]
```

This catches both direct mentions (ticker/company name in title) and indirect relevance (sector news, competitor moves, supply chain impacts).

## Email Format

A digest email is sent after each crawl, only if there are new relevant articles.

```
Subject: Stock News Alert — 3 articles found (Mar 26, 2026)

AAPL (Apple)
────────────
- Apple Reports Record Q4 Revenue [Score: 9/10]
  Direct earnings report
  -> https://example.com/article1

NVDA (Nvidia)
─────────────
- New AI Chip Competition Heats Up [Score: 7/10]
  AI chip competition impacts Nvidia
  -> https://example.com/article3

---
Financial News Crawler - Next scan in 30 minutes
```

Uses Gmail SMTP with an app password. SMTP settings are configurable in `config.json` to support other providers.

## Project Structure

```
financial-news-crawler/
├── config.json
├── crawler.db              # SQLite database (gitignored)
├── requirements.txt
├── src/
│   ├── __init__.py
│   ├── cli.py              # Click CLI commands
│   ├── fetcher.py          # RSS feed fetching
│   ├── filter.py           # Keyword title matching
│   ├── scorer.py           # Claude AI relevance scoring
│   ├── emailer.py          # Email digest formatting + sending
│   ├── scheduler.py        # APScheduler setup
│   ├── db.py               # SQLite operations
│   └── config.py           # Config loading/saving
└── main.py                 # Entry point
```

## Error Handling

- **Feed failures** — log and skip the failing feed, continue with others. Retry on next scheduled run.
- **Claude API failures** — log error, skip AI scoring for that batch. Articles remain unscored and are retried on the next run.
- **Email failures** — log error, articles are still saved to DB. Resent on next successful run.
- **Duplicate prevention** — URL-based dedup in SQLite before any processing begins.

## Dependencies

- `feedparser` — RSS feed parsing
- `anthropic` — Claude API client
- `click` — CLI framework
- `apscheduler` — Job scheduling
- `python-dotenv` — Environment variable loading (for API keys)

## Secrets Management

- **Claude API key** — stored in a `.env` file as `ANTHROPIC_API_KEY` (not in config.json), loaded via `python-dotenv`
- **Email password** — stored in `config.json` as a Gmail app password (not the account password). Users must enable 2FA on their Google account and generate an app password at https://myaccount.google.com/apppasswords
- `.env` and `crawler.db` are gitignored

## Tech Decisions

- **Python** chosen for mature RSS/scraping ecosystem and straightforward Claude API integration
- **SQLite** for zero-config local storage — no external database needed
- **Claude Haiku** for AI scoring — fast, cheap, and accurate enough for title classification
- **Gmail SMTP** as default email transport — simplest setup, configurable for other providers
- **feedparser** over scraping — RSS is more reliable and doesn't break when site layouts change
