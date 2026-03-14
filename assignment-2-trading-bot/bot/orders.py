"""Order placement logic for Binance Futures."""

from typing import Any, Dict

from bot.client import BinanceClient
from bot.logging_config import setup_logger
from bot import validators

logger = setup_logger("orders")

ORDER_ENDPOINT = "/fapi/v1/order"


def _normalise_response(raw: Dict[str, Any]) -> Dict[str, Any]:
    """Extract key fields from Binance API response."""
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


def place_market_order(client: BinanceClient, symbol: str, side: str, quantity: float) -> Dict[str, Any]:
    """Place a MARKET order."""
    fields = validators.validate_market_order(symbol, side, quantity)

    payload = {
        "symbol": fields["symbol"],
        "side": fields["side"],
        "type": "MARKET",
        "quantity": fields["quantity"],
    }

    logger.info("MARKET order: %s %s qty=%s", fields["symbol"], fields["side"], fields["quantity"])
    raw = client.post(ORDER_ENDPOINT, params=payload, is_order=True)
    return _normalise_response(raw)


def place_limit_order(
    client: BinanceClient, symbol: str, side: str, quantity: float, price: float
) -> Dict[str, Any]:
    """Place a LIMIT order."""
    fields = validators.validate_limit_order(symbol, side, quantity, price)

    payload = {
        "symbol": fields["symbol"],
        "side": fields["side"],
        "type": "LIMIT",
        "quantity": fields["quantity"],
        "price": fields["price"],
        "timeInForce": "GTC",
    }

    logger.info("LIMIT order: %s %s qty=%s price=%s", fields["symbol"], fields["side"], fields["quantity"], fields["price"])
    raw = client.post(ORDER_ENDPOINT, params=payload, is_order=True)
    return _normalise_response(raw)
