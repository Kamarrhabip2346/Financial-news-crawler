import os
import logging
import click
from src.config import load_config, save_config
from src.db import Database
from src.pipeline import run_crawl
from src.scheduler import start_scheduler

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")


@click.group()
@click.option("--config-path", envvar="CRAWLER_CONFIG", default="config.json", hidden=True)
@click.option("--db-path", envvar="CRAWLER_DB", default="crawler.db", hidden=True)
@click.pass_context
def cli(ctx, config_path, db_path):
    """Financial News Crawler — scan news for your stock watchlist."""
    ctx.ensure_object(dict)
    ctx.obj["config_path"] = config_path
    ctx.obj["db_path"] = db_path


@cli.command()
@click.argument("ticker")
@click.argument("name")
@click.pass_context
def add(ctx, ticker: str, name: str):
    """Add a stock to the watchlist."""
    ticker = ticker.upper()
    config_path = ctx.obj["config_path"]
    config = load_config(config_path)
    if any(s["ticker"] == ticker for s in config["watchlist"]):
        click.echo(f"{ticker} is already in the watchlist.")
        return
    config["watchlist"].append({"ticker": ticker, "name": name})
    save_config(config, config_path)
    db = Database(ctx.obj["db_path"])
    db.sync_watchlist(config["watchlist"])
    db.close()
    click.echo(f"Added {ticker} ({name}) to watchlist.")


@cli.command()
@click.argument("ticker")
@click.pass_context
def remove(ctx, ticker: str):
    """Remove a stock from the watchlist."""
    ticker = ticker.upper()
    config_path = ctx.obj["config_path"]
    config = load_config(config_path)
    original_len = len(config["watchlist"])
    config["watchlist"] = [s for s in config["watchlist"] if s["ticker"] != ticker]
    if len(config["watchlist"]) == original_len:
        click.echo(f"{ticker} not found in watchlist.")
        return
    save_config(config, config_path)
    db = Database(ctx.obj["db_path"])
    db.sync_watchlist(config["watchlist"])
    db.close()
    click.echo(f"Removed {ticker} from watchlist.")


@cli.command("list")
@click.pass_context
def list_stocks(ctx):
    """Show the current watchlist."""
    config = load_config(ctx.obj["config_path"])
    if not config["watchlist"]:
        click.echo("Watchlist is empty. Add stocks with: crawler add <TICKER> <NAME>")
        return
    click.echo("Watchlist:")
    for stock in config["watchlist"]:
        click.echo(f"  {stock['ticker']} — {stock['name']}")


@cli.command()
@click.pass_context
def run(ctx):
    """Run a single crawl cycle now."""
    config = load_config(ctx.obj["config_path"])
    if not config["watchlist"]:
        click.echo("Watchlist is empty. Add stocks first with: crawler add <TICKER> <NAME>")
        return
    click.echo("Running crawl...")
    run_crawl(config, ctx.obj["db_path"])
    click.echo("Crawl complete.")


@cli.command()
@click.pass_context
def start(ctx):
    """Start the scheduled crawler."""
    config = load_config(ctx.obj["config_path"])
    if not config["watchlist"]:
        click.echo("Watchlist is empty. Add stocks first with: crawler add <TICKER> <NAME>")
        return
    click.echo(f"Starting scheduler (every {config['schedule_interval_minutes']} minutes)...")
    start_scheduler(ctx.obj["config_path"], ctx.obj["db_path"])


@cli.command()
@click.option("--stock", default=None, help="Filter by ticker symbol")
@click.pass_context
def history(ctx, stock: str | None):
    """Show recent scored articles."""
    db = Database(ctx.obj["db_path"])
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
