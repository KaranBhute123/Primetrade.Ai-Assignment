"""CLI entry point for OANDA Forex Trading Bot."""

import sys
import os
from typing import Optional
import click
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich import box

# Enable UTF-8 encoding on Windows
if sys.platform == "win32":
    os.environ["PYTHONIOENCODING"] = "utf-8"
    try:
        sys.stdout.reconfigure(encoding="utf-8")  # type: ignore
    except (AttributeError, Exception):
        pass  # Fallback for older Python versions

from bot.client import OANDAClient, OANDAClientError, RateLimitError
from bot.logging_config import setup_logger
from bot import orders, order_manager, orders_history

console = Console(force_terminal=True)
logger = setup_logger("cli")

THEME = {
    "buy": "bold green",
    "sell": "bold red",
    "success": "bold green",
    "error": "bold red",
    "header": "bold white on dark_blue",
    "label": "dim white",
    "value": "bright_white",
}


def _side_style(side: str) -> str:
    return THEME["buy"] if str(side).upper() == "BUY" else THEME["sell"]


def _status_style(status: str) -> str:
    styles = {
        "FILLED": "bold green",
        "NEW": "bold cyan",
        "PARTIALLY_FILLED": "bold yellow",
        "CANCELED": "dim red",
        "REJECTED": "bold red",
        "EXPIRED": "dim yellow",
    }
    return styles.get(str(status).upper(), "white")


def _fmt(value, fallback: str = "—") -> str:
    if value is None or str(value).strip() in ("", "0", "0.0", "None"):
        return fallback
    return str(value)


def _print_error(message: str) -> None:
    try:
        console.print(f"\n  [bold red]✗ Error:[/bold red] {message}\n")
    except (UnicodeEncodeError, UnicodeDecodeError):
        console.print(f"\n  [bold red][!] Error:[/bold red] {message}\n")


def _print_success(message: str) -> None:
    try:
        console.print(f"\n  [bold green]✓[/bold green] {message}\n")
    except (UnicodeEncodeError, UnicodeDecodeError):
        console.print(f"\n  [bold green][OK][/bold green] {message}\n")


def _make_client() -> OANDAClient:
    try:
        return OANDAClient()
    except EnvironmentError as exc:
        _print_error(str(exc))
        console.print(
            "  [dim]Create [bold].env[/bold] from [bold].env.example[/bold] "
            "and add your OANDA API credentials.[/dim]\n"
        )
        sys.exit(1)


def _print_order_summary(
    title: str, instrument: str, side: str, order_type: str, units: float, price: Optional[float] = None
) -> None:
    table = Table(
        title=f"[bold]{title}[/bold]",
        box=box.ROUNDED,
        show_header=False,
        padding=(0, 2),
        title_style=THEME["header"],
    )
    table.add_column("Field", style=THEME["label"], width=18)
    table.add_column("Value", style=THEME["value"])
    table.add_row("Instrument", f"[bold]{instrument}[/bold]")
    table.add_row("Side", f"[{_side_style(side)}]{side}[/]")
    table.add_row("Type", order_type)
    table.add_row("Units", str(units))
    if price is not None:
        table.add_row("Price", f"{price:,.2f}")
    console.print()
    console.print(table)


def _print_order_response(result: dict) -> None:
    try:
        order_id = _fmt(result.get("orderID"))
        status = _fmt(result.get("status"))
        side = _fmt(result.get("side"))
        
        if order_id != "—":
            orders_history.save_order(result)
        
        table = Table(
            title="[bold]Order Response[/bold]",
            box=box.ROUNDED,
            show_header=False,
            padding=(0, 2),
            title_style="bold green on dark_green",
        )
        table.add_column("Field", style=THEME["label"], width=20)
        table.add_column("Value", style=THEME["value"])

        table.add_row("Order ID", f"[bold cyan]{order_id}[/bold cyan]")
        table.add_row("Instrument", _fmt(result.get("instrument")))
        table.add_row("Side", f"[{_side_style(side)}]{side}[/]")
        table.add_row("Type", _fmt(result.get("type")))
        table.add_row("Status", f"[{_status_style(status)}]{status}[/]")
        table.add_row("Price", _fmt(result.get("priceBound")))
        table.add_row("Units", _fmt(result.get("units")))
        table.add_row("Executed", _fmt(result.get("executedUnits")))
        table.add_row("Avg Price", _fmt(result.get("avgPrice")))
        
        console.print()
        console.print(table)
        _print_success(f"Order placed | ID: {order_id} | Status: {status}")
    except Exception as exc:
        logger.error("Error displaying order response: %s", exc)
        raise


@click.group()
def cli():
    """OANDA Forex Trading Bot"""


@cli.command()
@click.option("--instrument", required=True, help="Forex pair (e.g., EUR_USD)")
@click.option("--side", required=True, type=click.Choice(["BUY", "SELL"], case_sensitive=False), help="BUY or SELL")
@click.option("--type", "order_type", required=True, type=click.Choice(["MARKET", "LIMIT", "STOP-LIMIT", "TWAP"], case_sensitive=False), help="Order type")
@click.option("--units", required=True, type=float, help="Order units")
@click.option("--price", default=None, type=float, help="Limit price (required for LIMIT)")
@click.option("--stop-price", default=None, type=float, help="Stop price (required for STOP-LIMIT)")
@click.option("--limit-price", default=None, type=float, help="Limit price (required for STOP-LIMIT)")
@click.option("--duration", default=None, type=int, help="Duration in minutes (required for TWAP)")
@click.option("--chunks", default=None, type=int, help="Number of chunks (required for TWAP)")
@click.option("--take-profit", default=None, type=float, help="Optional take-profit price")
@click.option("--stop-loss", default=None, type=float, help="Optional stop-loss price")
def order(instrument, side, order_type, units, price, stop_price, limit_price, duration, chunks, take_profit, stop_loss):
    """Place order: MARKET, LIMIT, STOP-LIMIT, or TWAP (Time-Weighted Average Price).
    
    MARKET: Instant execution at market price
    LIMIT: Execute at specific price or better
    STOP-LIMIT: Trigger at stop price, execute at limit price
    TWAP: Divide order into chunks executed over time
    """
    order_type = order_type.upper()
    side = side.upper()
    instrument = instrument.upper()
    
    if order_type == "LIMIT" and price is None:
        _print_error("--price required for LIMIT orders")
        return
    
    if order_type == "STOP-LIMIT":
        if stop_price is None or limit_price is None:
            _print_error("--stop-price and --limit-price required for STOP-LIMIT orders")
            return
    
    if order_type == "TWAP":
        if duration is None or chunks is None:
            _print_error("--duration and --chunks required for TWAP orders")
            return

    logger.info(
        "order: %s %s %s units=%s price=%s stop=%s limit=%s duration=%s chunks=%s tp=%s sl=%s",
        instrument, side, order_type, units, price, stop_price, limit_price, duration, chunks, take_profit, stop_loss
    )

    if order_type == "TWAP":
        _print_order_summary(
            title=f"New TWAP Order ({chunks} chunks over {duration} mins)",
            instrument=instrument,
            side=side,
            order_type=order_type,
            units=units,
            price=units / chunks,  # Show chunk size
        )
    elif order_type == "STOP-LIMIT":
        _print_order_summary(
            title=f"New {order_type} Order",
            instrument=instrument,
            side=side,
            order_type=order_type,
            units=units,
            price=stop_price,
        )
    else:
        _print_order_summary(
            title=f"New {order_type} Order",
            instrument=instrument,
            side=side,
            order_type=order_type,
            units=units,
            price=price,
        )
    
    if take_profit or stop_loss:
        console.print("[dim yellow]Note: Take-profit/stop-loss features require manual setup in OANDA platform[/dim yellow]")

    client = _make_client()
    try:
        with console.status("[bold cyan]Submitting to OANDA...[/bold cyan]"):
            if order_type == "MARKET":
                result = orders.place_market_order(client, instrument, side, units)
            elif order_type == "LIMIT":
                result = orders.place_limit_order(client, instrument, side, units, price)
            elif order_type == "STOP-LIMIT":
                result = orders.place_stop_limit_order(client, instrument, side, units, stop_price, limit_price)
            elif order_type == "TWAP":
                result = orders.place_twap_order(client, instrument, side, units, duration, chunks)
            
            _print_order_response(result)

    except ValueError as exc:
        logger.warning("Validation error: %s", exc)
        _print_error(f"Validation error: {str(exc)}")
    except OANDAClientError as exc:
        logger.error("API error: %s", exc)
        _print_error(f"API error: {str(exc)}")
    except RateLimitError as exc:
        logger.warning("Rate limit exceeded: %s", exc)
        _print_error(f"Rate limit: {str(exc)}")
    except ConnectionError as exc:
        logger.error("Connection failed: %s", exc)
        _print_error(f"Connection error: {str(exc)}")
    except Exception as exc:
        logger.error("Unexpected error: %s", exc)
        _print_error(f"Unexpected error: {str(exc)}")
    finally:
        try:
            client.close()
        except Exception:
            pass


@cli.command()
@click.option("--instrument", required=True, help="Forex pair (e.g., EUR_USD)")
@click.option("--order-id", required=True, type=int, help="Order ID to query")
def status(instrument, order_id):
    """Get order status by ID."""
    logger.info("status: %s order_id=%s", instrument, order_id)
    instrument = instrument.upper()

    client = _make_client()
    try:
        with console.status("[bold cyan]Fetching order details...[/bold cyan]"):
            result = order_manager.get_order_status(client, instrument, order_id)

        if not result:
            _print_error(f"Order {order_id} not found")
            return

        status_val = _fmt(result.get("status"))
        side_val = _fmt(result.get("side"))

        table = Table(
            title="[bold]Order Status[/bold]",
            box=box.ROUNDED,
            show_header=False,
            padding=(0, 2),
            title_style=THEME["header"],
        )
        table.add_column("Field", style=THEME["label"], width=18)
        table.add_column("Value", style=THEME["value"])

        table.add_row("Order ID", f"[bold cyan]{_fmt(result.get('orderID'))}[/bold cyan]")
        table.add_row("Instrument", _fmt(result.get("instrument")))
        table.add_row("Side", f"[{_side_style(side_val)}]{side_val}[/]")
        table.add_row("Type", _fmt(result.get("type")))
        table.add_row("Status", f"[{_status_style(status_val)}]{status_val}[/]")
        table.add_row("Price", _fmt(result.get("priceBound")))
        table.add_row("Units", _fmt(result.get("units")))

        console.print()
        console.print(table)

    except ValueError as exc:
        logger.warning("Validation error: %s", exc)
        _print_error(f"Validation error: {str(exc)}")
    except OANDAClientError as exc:
        logger.error("API error: %s", exc)
        _print_error(f"API error: {str(exc)}")
    except (RateLimitError, ConnectionError) as exc:
        logger.error("Network error: %s", exc)
        _print_error(f"Network error: {str(exc)}")
    except Exception as exc:
        logger.error("Unexpected error: %s", exc)
        _print_error(f"Error: {str(exc)}")
    finally:
        try:
            client.close()
        except Exception:
            pass


@cli.command()
@click.option("--instrument", required=True, help="Forex pair (e.g., EUR_USD)")
@click.option("--order-id", required=True, type=int, help="Order ID to cancel")
def cancel(instrument, order_id):
    """Cancel an open order."""
    logger.info("cancel: %s order_id=%s", instrument, order_id)
    instrument = instrument.upper()

    client = _make_client()
    try:
        with console.status("[bold yellow]Cancelling order...[/bold yellow]"):
            result = order_manager.cancel_order(client, instrument, order_id)

        if not result:
            _print_error(f"Failed to cancel order {order_id}")
            return

        table = Table(
            title="[bold]Order Cancelled[/bold]",
            box=box.ROUNDED,
            show_header=False,
            padding=(0, 2),
            title_style="bold yellow on dark_orange3",
        )
        table.add_column("Field", style=THEME["label"], width=18)
        table.add_column("Value", style=THEME["value"])

        table.add_row("Order ID", f"[bold cyan]{_fmt(result.get('orderID'))}[/bold cyan]")
        table.add_row("Instrument", _fmt(result.get("instrument")))
        table.add_row("Status", "[bold red]CANCELLED[/bold red]")

        console.print()
        console.print(table)
        _print_success(f"Order {order_id} cancelled successfully")

    except ValueError as exc:
        logger.warning("Validation error: %s", exc)
        _print_error(f"Validation error: {str(exc)}")
    except OANDAClientError as exc:
        logger.error("API error: %s", exc)
        _print_error(f"API error: {str(exc)}")
    except (RateLimitError, ConnectionError) as exc:
        logger.error("Network error: %s", exc)
        _print_error(f"Network error: {str(exc)}")
    except Exception as exc:
        logger.error("Unexpected error: %s", exc)
        _print_error(f"Error: {str(exc)}")
    finally:
        try:
            client.close()
        except Exception:
            pass


@cli.command("list")
@click.option("--instrument", default=None, help="Filter by instrument (optional)")
def list_orders(instrument):
    """List all open orders."""
    if instrument:
        instrument = instrument.upper()
    logger.info("list: instrument=%s", instrument or "all")

    client = _make_client()
    try:
        with console.status("[bold cyan]Fetching orders...[/bold cyan]"):
            result = order_manager.list_open_orders(client, instrument)

        console.print()

        if not result:
            console.print(
                Panel("[dim]No open orders.[/dim]", title="[bold]Open Orders[/bold]", border_style="cyan")
            )
            return

        table = Table(
            title=f"[bold]Open Orders[/bold] [dim]({len(result)} found)[/dim]",
            box=box.ROUNDED,
            show_header=True,
            header_style=THEME["header"],
            padding=(0, 1),
        )
        table.add_column("Order ID", style="bold", justify="right")
        table.add_column("Instrument", style="cyan")
        table.add_column("Side", justify="center")
        table.add_column("Type", justify="center")
        table.add_column("Status", justify="center")
        table.add_column("Price", justify="right")
        table.add_column("Units", justify="right")
        table.add_column("Executed", justify="right", style="dim")

        for o in result:
            s = _fmt(o.get("side"))
            st = _fmt(o.get("status"))
            table.add_row(
                _fmt(o.get("orderID")),
                _fmt(o.get("instrument")),
                f"[{_side_style(s)}]{s}[/]",
                _fmt(o.get("type")),
                f"[{_status_style(st)}]{st}[/]",
                _fmt(o.get("priceBound")),
                _fmt(o.get("units")),
                _fmt(o.get("executedUnits")),
            )

        console.print(table)

    except ValueError as exc:
        logger.warning("Validation error: %s", exc)
        _print_error(f"Validation error: {str(exc)}")
    except OANDAClientError as exc:
        logger.error("API error: %s", exc)
        _print_error(f"API error: {str(exc)}")
    except (RateLimitError, ConnectionError) as exc:
        logger.error("Network error: %s", exc)
        _print_error(f"Network error: {str(exc)}")
    except Exception as exc:
        logger.error("Unexpected error: %s", exc)
        _print_error(f"Error: {str(exc)}")
    finally:
        try:
            client.close()
        except Exception:
            pass


@cli.command()
def balance():
    """Display account balance and details."""
    logger.info("balance: account info requested")

    client = _make_client()
    try:
        with console.status("[bold cyan]Fetching account balance...[/bold cyan]"):
            result = order_manager.get_account_balance(client)

        console.print()

        if not result:
            console.print(
                Panel("[dim]No account data available.[/dim]", title="[bold]Account[/bold]", border_style="cyan")
            )
            return

        table = Table(
            title="[bold]Account Information[/bold]",
            box=box.ROUNDED,
            show_header=True,
            header_style=THEME["header"],
        )
        table.add_column("Field", style="cyan")
        table.add_column("Value (USD)", justify="right")

        for b in result:
            table.add_row("Balance", _fmt(b.get("balance")))
            table.add_row("Equity", _fmt(b.get("equity")))
            table.add_row("Margin Used", _fmt(b.get("marginUsed")))
            table.add_row("Margin Available", _fmt(b.get("marginAvailable")))
            table.add_row("Unrealized P&L", _fmt(b.get("unrealizedPL")))

        console.print(table)

    except ValueError as exc:
        logger.warning("Validation error: %s", exc)
        _print_error(f"Validation error: {str(exc)}")
    except OANDAClientError as exc:
        logger.error("API error: %s", exc)
        _print_error(f"API error: {str(exc)}")
    except (RateLimitError, ConnectionError) as exc:
        logger.error("Network error: %s", exc)
        _print_error(f"Network error: {str(exc)}")
    except Exception as exc:
        logger.error("Unexpected error: %s", exc)
        _print_error(f"Error: {str(exc)}")
    finally:
        try:
            client.close()
        except Exception:
            pass


@cli.command()
@click.option("--limit", default=10, type=int, help="Number of recent trades to show")
def history(limit):
    """Show recent trade history."""
    logger.info("history: limit=%s", limit)
    
    try:
        trades = orders_history.get_recent_trades(limit)
        
        console.print()
        
        if not trades:
            console.print(
                Panel("[dim]No trade history yet.[/dim]", title="[bold]Trade History[/bold]", border_style="cyan")
            )
            return
        
        table = Table(
            title=f"[bold]Recent Trades[/bold] [dim]({len(trades)} records)[/dim]",
            box=box.ROUNDED,
            show_header=True,
            header_style=THEME["header"],
        )
        table.add_column("Timestamp", style="dim", justify="left")
        table.add_column("Order ID", style="bold cyan", justify="right")
        table.add_column("Instrument", style="cyan")
        table.add_column("Side", justify="center")
        table.add_column("Type", justify="center")
        table.add_column("Units", justify="right")
        table.add_column("Status", justify="center")
        
        for t in trades:
            side = _fmt(t.get("side"))
            status = _fmt(t.get("status"))
            timestamp = t.get("timestamp", "")[:19]
            
            table.add_row(
                timestamp,
                _fmt(t.get("orderId")),
                _fmt(t.get("instrument")),
                f"[{_side_style(side)}]{side}[/]" if side != "—" else "—",
                _fmt(t.get("type")),
                _fmt(t.get("units")),
                f"[{_status_style(status)}]{status}[/]" if status != "—" else "—",
            )
        
        console.print(table)
    
    except Exception as exc:
        logger.error("History error: %s", exc)
        _print_error(f"Error: {str(exc)}")


@cli.command()
def stats():
    """Display trade statistics and performance."""
    logger.info("stats: trade statistics requested")
    
    try:
        stats_data = orders_history.get_trade_stats()
        
        console.print()
        
        table = Table(
            title="[bold]Trade Statistics[/bold]",
            box=box.ROUNDED,
            show_header=True,
            header_style=THEME["header"],
        )
        table.add_column("Metric", style="cyan")
        table.add_column("Value", justify="right")
        
        table.add_row("Total Trades", str(stats_data["total_trades"]))
        table.add_row("Buy Orders", str(stats_data["buy_orders"]))
        table.add_row("Sell Orders", str(stats_data["sell_orders"]))
        table.add_row("Filled Orders", "[bold green]" + str(stats_data["filled_orders"]) + "[/bold green]")
        table.add_row("Pending Orders", "[bold yellow]" + str(stats_data["pending_orders"]) + "[/bold yellow]")
        table.add_row("Total Units Traded", f"{stats_data['total_units_traded']:,.2f}")
        
        console.print(table)
    
    except Exception as exc:
        logger.error("Stats error: %s", exc)
        _print_error(f"Error: {str(exc)}")


if __name__ == "__main__":
    cli()
