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
        for ticker in existing - tickers:
            self.conn.execute("DELETE FROM watchlist WHERE ticker = ?", (ticker,))
        for item in watchlist:
            self.conn.execute(
                "INSERT OR REPLACE INTO watchlist (ticker, company_name, added_at) VALUES (?, ?, ?)",
                (item["ticker"], item["name"], now),
            )
        self.conn.commit()

    def close(self):
        self.conn.close()
