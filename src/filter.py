import re


def filter_by_keywords(articles: list[dict], watchlist: list[dict]) -> list[dict]:
    matches = []
    for article in articles:
        title = article["title"]
        matched_stocks = []
        for stock in watchlist:
            ticker = stock["ticker"]
            name = stock["name"]
            if re.search(rf"\b{re.escape(ticker)}\b", title):
                matched_stocks.append(ticker)
            elif re.search(rf"\b{re.escape(name)}\b", title, re.IGNORECASE):
                matched_stocks.append(ticker)
        if matched_stocks:
            matches.append({**article, "matched_stocks": matched_stocks})
    return matches
