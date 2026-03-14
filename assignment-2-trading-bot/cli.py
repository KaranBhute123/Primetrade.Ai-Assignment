"""CLI entry point for Binance Futures Testnet Trading Bot."""

import sys
import click
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich import box

from bot.client import BinanceClient, BinanceClientError, RateLimitError
from bot.logging_config import setup_logger
from bot import orders, order_manager

console = Console()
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
    console.print(f"\n  [bold red]✗ Error:[/bold red] {message}\n")


def _print_success(message: str) -> None:
    console.print(f"\n  [bold green]✓[/bold green] {message}\n")


def _make_client() -> BinanceClient:
    try:
        return BinanceClient()
    except EnvironmentError as exc:
        _print_error(str(exc))
        console.print(
            "  [dim]Create [bold].env[/bold] from [bold].env.example[/bold] "
            "and add your Binance Testnet API keys.[/dim]\n"
        )
        sys.exit(1)


def _print_order_summary(
    title: str, symbol: str, side: str, order_type: str, quantity: float, price: float = None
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
    table.add_row("Symbol", f"[bold]{symbol}[/bold]")
    table.add_row("Side", f"[{_side_style(side)}]{side}[/]")
    table.add_row("Type", order_type)
    table.add_row("Quantity", str(quantity))
    if price is not None:
        table.add_row("Price", f"{price:,.2f} USDT")
    console.print()
    console.print(table)


def _print_order_response(result: dict) -> None:
    table = Table(
        title="[bold]Order Response[/bold]",
        box=box.ROUNDED,
        show_header=False,
        padding=(0, 2),
        title_style="bold green on dark_green",
    )
    table.add_column("Field", style=THEME["label"], width=20)
    table.add_column("Value", style=THEME["value"])

    order_id = _fmt(result.get("orderId"))
    status = _fmt(result.get("status"))
    side = _fmt(result.get("side"))

    table.add_row("Order ID", f"[bold]{order_id}[/bold]")
    table.add_row("Symbol", _fmt(result.get("symbol")))
    table.add_row("Side", f"[{_side_style(side)}]{side}[/]")
    table.add_row("Type", _fmt(result.get("type")))
    table.add_row("Status", f"[{_status_style(status)}]{status}[/]")
    table.add_row("Price", _fmt(result.get("price")))
    table.add_row("Qty", _fmt(result.get("origQty")))
    table.add_row("Executed", _fmt(result.get("executedQty")))
    table.add_row("Avg Price", _fmt(result.get("avgPrice")))
    console.print()
    console.print(table)
    _print_success(f"Order placed | ID: {order_id} | Status: {status}")


@click.group()
def cli():
    """Binance Futures Testnet Trading Bot"""


@cli.command()
@click.option("--symbol", required=True, help="Trading pair (e.g., BTCUSDT)")
@click.option("--side", required=True, type=click.Choice(["BUY", "SELL"], case_sensitive=False), help="BUY or SELL")
@click.option("--type", "order_type", required=True, type=click.Choice(["MARKET", "LIMIT"], case_sensitive=False), help="Order type")
@click.option("--qty", required=True, type=float, help="Order quantity")
@click.option("--price", default=None, type=float, help="Limit price (required for LIMIT)")
def order(symbol, side, order_type, qty, price):
    """Place a MARKET or LIMIT order."""
    order_type = order_type.upper()
    side = side.upper()
    symbol = symbol.upper()

    logger.info("order: %s %s %s qty=%.4f price=%s", symbol, side, order_type, qty, price)

    _print_order_summary(
        title=f"New {order_type} Order",
        symbol=symbol,
        side=side,
        order_type=order_type,
        quantity=qty,
        price=price,
    )

    client = _make_client()
    try:
        with console.status("[bold cyan]Submitting to Binance...[/bold cyan]"):
            if order_type == "MARKET":
                result = orders.place_market_order(client, symbol, side, qty)
                _print_order_response(result)
            elif order_type == "LIMIT":
                if price is None:
                    _print_error("--price required for LIMIT orders")
                    sys.exit(1)
                result = orders.place_limit_order(client, symbol, side, qty, price)
                _print_order_response(result)

    except ValueError as exc:
        logger.warning("Validation error: %s", exc)
        _print_error(f"Validation: {exc}")
        sys.exit(1)
    except BinanceClientError as exc:
        logger.error("API error: %s", exc)
        _print_error(f"API: {exc}")
        sys.exit(1)
    except RateLimitError as exc:
        logger.warning("Rate limited: %s", exc)
        _print_error(f"Rate limit: {exc}")
        sys.exit(1)
    except ConnectionError as exc:
        logger.error("Network error: %s", exc)
        _print_error(f"Network: {exc}")
        sys.exit(1)
    finally:
        client.close()


@cli.command()
@click.option("--symbol", required=True, help="Trading pair")
@click.option("--order-id", required=True, type=int, help="Order ID")
def status(symbol, order_id):
    """Check order status by ID."""
    logger.info("status: %s orderId=%s", symbol, order_id)

    client = _make_client()
    try:
        with console.status("[bold cyan]Fetching...][/bold cyan]"):
            result = order_manager.get_order_status(client, symbol, order_id)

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

        table.add_row("Order ID", f"[bold]{_fmt(result.get('orderId'))}[/bold]")
        table.add_row("Symbol", _fmt(result.get("symbol")))
        table.add_row("Side", f"[{_side_style(side_val)}]{side_val}[/]")
        table.add_row("Type", _fmt(result.get("type")))
        table.add_row("Status", f"[{_status_style(status_val)}]{status_val}[/]")
        table.add_row("Price", _fmt(result.get("price")))
        table.add_row("Qty", _fmt(result.get("origQty")))
        table.add_row("Executed", _fmt(result.get("executedQty")))

        console.print()
        console.print(table)

    except (ValueError, BinanceClientError, RateLimitError, ConnectionError) as exc:
        logger.error("status failed: %s", exc)
        _print_error(str(exc))
        sys.exit(1)
    finally:
        client.close()


@cli.command()
@click.option("--symbol", required=True, help="Trading pair")
@click.option("--order-id", required=True, type=int, help="Order ID")
def cancel(symbol, order_id):
    """Cancel an open order."""
    logger.info("cancel: %s orderId=%s", symbol, order_id)

    client = _make_client()
    try:
        with console.status("[bold yellow]Cancelling...[/bold yellow]"):
            result = order_manager.cancel_order(client, symbol, order_id)

        status_val = _fmt(result.get("status"))
        side_val = _fmt(result.get("side"))

        table = Table(
            title="[bold]Cancellation Confirmed[/bold]",
            box=box.ROUNDED,
            show_header=False,
            padding=(0, 2),
            title_style="bold yellow on dark_orange3",
        )
        table.add_column("Field", style=THEME["label"], width=18)
        table.add_column("Value", style=THEME["value"])

        table.add_row("Order ID", f"[bold]{_fmt(result.get('orderId'))}[/bold]")
        table.add_row("Symbol", _fmt(result.get("symbol")))
        table.add_row("Side", f"[{_side_style(side_val)}]{side_val}[/]")
        table.add_row("Type", _fmt(result.get("type")))
        table.add_row("Status", f"[{_status_style(status_val)}]{status_val}[/]")

        console.print()
        console.print(table)
        _print_success(f"Order {result.get('orderId')} cancelled.")

    except (ValueError, BinanceClientError, RateLimitError, ConnectionError) as exc:
        logger.error("cancel failed: %s", exc)
        _print_error(str(exc))
        sys.exit(1)
    finally:
        client.close()


@cli.command("list")
@click.option("--symbol", default=None, help="Filter by symbol (optional)")
def list_orders(symbol):
    """List all open orders."""
    logger.info("list: symbol=%s", symbol or "all")

    client = _make_client()
    try:
        with console.status("[bold cyan]Fetching orders...[/bold cyan]"):
            result = order_manager.list_open_orders(client, symbol)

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
        table.add_column("Symbol", style="cyan")
        table.add_column("Side", justify="center")
        table.add_column("Type")
        table.add_column("Status", justify="center")
        table.add_column("Price", justify="right")
        table.add_column("Qty", justify="right")
        table.add_column("Exec'd", justify="right", style="dim")

        for o in result:
            s = _fmt(o.get("side"))
            st = _fmt(o.get("status"))
            table.add_row(
                _fmt(o.get("orderId")),
                _fmt(o.get("symbol")),
                f"[{_side_style(s)}]{s}[/]",
                _fmt(o.get("type")),
                f"[{_status_style(st)}]{st}[/]",
                _fmt(o.get("price")),
                _fmt(o.get("origQty")),
                _fmt(o.get("executedQty")),
            )

        console.print(table)

    except (ValueError, BinanceClientError, RateLimitError, ConnectionError) as exc:
        logger.error("list failed: %s", exc)
        _print_error(str(exc))
        sys.exit(1)
    finally:
        client.close()


@cli.command()
@click.option("--asset", default=None, help="Filter by asset (e.g., USDT)")
def balance(asset):
    """Display account balances."""
    logger.info("balance: asset=%s", asset or "all")

    client = _make_client()
    try:
        with console.status("[bold cyan]Fetching balances...[/bold cyan]"):
            result = order_manager.get_account_balance(client, asset)

        console.print()

        if not result:
            console.print(
                Panel("[dim]No balances found.[/dim]", title="[bold]Account Balance[/bold]", border_style="cyan")
            )
            return

        table = Table(
            title="[bold]Account Balance[/bold] [dim](Futures Wallet)[/dim]",
            box=box.ROUNDED,
            show_header=True,
            header_style=THEME["header"],
        )
        table.add_column("Asset", style="cyan")
        table.add_column("Total", justify="right")
        table.add_column("Available", justify="right")
        table.add_column("Unrealised PnL", justify="right")

        for b in result:
            table.add_row(
                _fmt(b.get("asset")),
                _fmt(b.get("total")),
                _fmt(b.get("available")),
                _fmt(b.get("unrealisedProfit")),
            )

        console.print(table)

    except (ValueError, BinanceClientError, RateLimitError, ConnectionError) as exc:
        logger.error("balance failed: %s", exc)
        _print_error(str(exc))
        sys.exit(1)
    finally:
        client.close()


if __name__ == "__main__":
    cli()
