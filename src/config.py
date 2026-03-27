import copy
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
        return copy.deepcopy(DEFAULT_CONFIG)
    with open(path, "r") as f:
        return json.load(f)


def save_config(config: dict, path: str = "config.json") -> None:
    with open(path, "w") as f:
        json.dump(config, f, indent=2)
