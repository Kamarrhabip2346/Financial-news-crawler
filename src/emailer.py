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
