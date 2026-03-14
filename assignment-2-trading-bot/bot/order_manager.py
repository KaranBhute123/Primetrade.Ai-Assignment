"""Order management: status, cancellation, listing, and balance queries."""

from typing import Any, Dict, List, Optional

from bot.client import BinanceClient
from bot.logging_config import setup_logger
from bot.validators import validate_symbol

logger = setup_logger("order_manager")

ORDER_ENDPOINT = "/fapi/v1/order"
OPEN_ORDERS_EP = "/fapi/v1/openOrders"
BALANCE_ENDPOINT = "/fapi/v2/balance"


def get_order_status(client: BinanceClient, symbol: str, order_id: int) -> Dict[str, Any]:
    """Retrieve status of a specific order."""
    symbol = validate_symbol(symbol)
    logger.info("status: %s orderId=%s", symbol, order_id)

    raw = client.get(
        ORDER_ENDPOINT,
        params={"symbol": symbol, "orderId": order_id},
    )

    return {
        "orderId": raw.get("orderId"),
        "symbol": raw.get("symbol"),
        "side": raw.get("side"),
        "type": raw.get("type") or raw.get("origType"),
        "status": raw.get("status"),
        "price": raw.get("price"),
        "origQty": raw.get("origQty"),
        "executedQty": raw.get("executedQty"),
        "avgPrice": raw.get("avgPrice"),
    }


def cancel_order(client: BinanceClient, symbol: str, order_id: int) -> Dict[str, Any]:
    """Cancel an open order."""
    symbol = validate_symbol(symbol)
    logger.info("cancel: %s orderId=%s", symbol, order_id)

    raw = client.delete(
        ORDER_ENDPOINT,
        params={"symbol": symbol, "orderId": order_id},
    )

    return {
        "orderId": raw.get("orderId"),
        "symbol": raw.get("symbol"),
        "side": raw.get("side"),
        "type": raw.get("type") or raw.get("origType"),
        "status": raw.get("status"),
        "price": raw.get("price"),
        "origQty": raw.get("origQty"),
        "executedQty": raw.get("executedQty"),
    }


def list_open_orders(client: BinanceClient, symbol: Optional[str] = None) -> List[Dict[str, Any]]:
    """List all open orders (optionally filtered by symbol)."""
    params = {}
    if symbol:
        params["symbol"] = validate_symbol(symbol)
        logger.info("list: %s", params["symbol"])
    else:
        logger.info("list: all symbols")

    raw_list = client.get(OPEN_ORDERS_EP, params=params)

    if not isinstance(raw_list, list):
        raw_list = [raw_list]

    orders = [
        {
            "orderId": o.get("orderId"),
            "symbol": o.get("symbol"),
            "side": o.get("side"),
            "type": o.get("type") or o.get("origType"),
            "status": o.get("status"),
            "price": o.get("price"),
            "origQty": o.get("origQty"),
            "executedQty": o.get("executedQty"),
        }
        for o in raw_list
    ]

    logger.info("list: %d orders", len(orders))
    return orders


def get_account_balance(
    client: BinanceClient, asset_filter: Optional[str] = None
) -> List[Dict[str, Any]]:
    """Get account wallet balances. Filter by asset if provided."""
    logger.info("balance: %s", asset_filter or "all")

    raw_list = client.get(BALANCE_ENDPOINT)

    if not isinstance(raw_list, list):
        raw_list = [raw_list]

    balances = []
    for item in raw_list:
        balance = float(item.get("balance", 0))
        available = float(item.get("availableBalance", 0))
        asset = item.get("asset", "")

        if asset_filter:
            if asset.upper() != asset_filter.upper():
                continue
        else:
            if balance == 0 and available == 0:
                continue

        balances.append({
            "asset": asset,
            "total": item.get("balance"),
            "available": item.get("availableBalance"),
            "unrealisedProfit": item.get("crossUnPnl"),
        })

    logger.info("balance: %d assets", len(balances))
    return balances
