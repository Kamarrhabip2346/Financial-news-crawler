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
