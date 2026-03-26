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
