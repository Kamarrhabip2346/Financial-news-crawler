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
