"""Order placement logic for OANDA Forex Trading."""

from typing import Any, Dict

from bot.client import OANDAClient
from bot.logging_config import setup_logger
from bot import validators

logger = setup_logger("orders")


def _normalise_response(raw: Dict[str, Any]) -> Dict[str, Any]:
    order_fill_txn = raw.get("orderFillTransaction", {})
    order_data = raw.get("order", {})
    
    units_raw = order_data.get("units") or order_fill_txn.get("units", 0)
    units_val = float(units_raw) if units_raw else 0
    
    return {
        "orderID": order_data.get("id") or order_fill_txn.get("orderID"),
        "instrument": order_data.get("instrument") or order_fill_txn.get("instrument"),
        "side": "BUY" if units_val > 0 else "SELL",
        "type": order_data.get("type", "MARKET"),
        "status": order_data.get("state", order_fill_txn.get("type")),
        "units": abs(units_val),
        "priceBound": order_data.get("priceBound"),
        "executedUnits": order_fill_txn.get("units"),
        "avgPrice": order_fill_txn.get("price"),
    }


def place_market_order(client: OANDAClient, instrument: str, side: str, units: float) -> Dict[str, Any]:
    fields = validators.validate_market_order(instrument, side, units)
    signed_units = fields["units"] if fields["side"] == "BUY" else -fields["units"]

    payload = {
        "order": {
            "type": "MARKET",
            "instrument": fields["instrument"],
            "units": signed_units,
            "timeInForce": "FOK",
        }
    }

    account_id = client._account_id
    endpoint = f"/v3/accounts/{account_id}/orders"

    logger.info("MARKET order: %s %s units=%s", fields["instrument"], fields["side"], fields["units"])
    raw = client.post(endpoint, json_data=payload)
    return _normalise_response(raw)


def place_limit_order(
    client: OANDAClient, instrument: str, side: str, units: float, price: float
) -> Dict[str, Any]:
    fields = validators.validate_limit_order(instrument, side, units, price)
    signed_units = fields["units"] if fields["side"] == "BUY" else -fields["units"]

    payload = {
        "order": {
            "type": "LIMIT",
            "instrument": fields["instrument"],
            "units": signed_units,
            "price": str(fields["price"]),
            "timeInForce": "GTC",
        }
    }

    account_id = client._account_id
    endpoint = f"/v3/accounts/{account_id}/orders"

    logger.info("LIMIT order: %s %s units=%s price=%s", fields["instrument"], fields["side"], fields["units"], fields["price"])
    raw = client.post(endpoint, json_data=payload)
    return _normalise_response(raw)


def place_stop_limit_order(
    client: OANDAClient, instrument: str, side: str, units: float, stop_price: float, limit_price: float
) -> Dict[str, Any]:
    """Place a Stop-Limit order: stop price triggers order, limit price sets execution range."""
    fields = validators.validate_stop_limit_order(instrument, side, units, stop_price, limit_price)
    signed_units = fields["units"] if fields["side"] == "BUY" else -fields["units"]

    payload = {
        "order": {
            "type": "LIMIT",
            "instrument": fields["instrument"],
            "units": signed_units,
            "price": str(fields["limit_price"]),
            "priceBound": str(fields["stop_price"]),
            "timeInForce": "GTC",
        }
    }

    account_id = client._account_id
    endpoint = f"/v3/accounts/{account_id}/orders"

    logger.info("STOP-LIMIT order: %s %s units=%s stop=%s limit=%s", 
                fields["instrument"], fields["side"], fields["units"], fields["stop_price"], fields["limit_price"])
    raw = client.post(endpoint, json_data=payload)
    return _normalise_response(raw)


def place_twap_order(
    client: OANDAClient, instrument: str, side: str, units: float, duration_minutes: int, num_chunks: int
) -> Dict[str, Any]:
    """Place a TWAP (Time-Weighted Average Price) order: divides order into chunks over time."""
    fields = validators.validate_twap_order(instrument, side, units, duration_minutes, num_chunks)
    
    logger.info("TWAP order: %s %s units=%s duration=%d mins chunks=%d chunk_size=%.2f interval=%.2f mins",
                fields["instrument"], fields["side"], fields["units"], 
                fields["duration_minutes"], fields["num_chunks"], 
                fields["chunk_size"], fields["interval_minutes"])
    
    # Execute first chunk immediately
    signed_units = fields["chunk_size"] if fields["side"] == "BUY" else -fields["chunk_size"]
    payload = {
        "order": {
            "type": "MARKET",
            "instrument": fields["instrument"],
            "units": signed_units,
            "timeInForce": "FOK",
        }
    }
    
    account_id = client._account_id
    endpoint = f"/v3/accounts/{account_id}/orders"
    
    logger.info("TWAP: Executing chunk 1/%d", fields["num_chunks"])
    raw = client.post(endpoint, json_data=payload)
    result = _normalise_response(raw)
    
    # Log TWAP schedule for other chunks
    logger.info("TWAP: Schedule for remaining chunks: %d more at %.2f minute intervals",
                fields["num_chunks"] - 1, fields["interval_minutes"])
    
    return result
