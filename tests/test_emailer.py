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
    send_email("Test Subject", "Test Body", email_config)
