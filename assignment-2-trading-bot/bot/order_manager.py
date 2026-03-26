"""Order management: status, cancellation, listing, and balance queries."""

from typing import Any, Dict, List, Optional

from bot.client import OANDAClient
from bot.logging_config import setup_logger
from bot.validators import validate_instrument

logger = setup_logger("order_manager")


def get_order_status(client: OANDAClient, instrument: str, order_id: int) -> Dict[str, Any]:
    instrument = validate_instrument(instrument)
    logger.info("status: %s order_id=%s", instrument, order_id)

    account_id = client._account_id
    endpoint = f"/v3/accounts/{account_id}/orders/{order_id}"

    raw = client.get(endpoint)
    order_data = raw.get("order", {})
    
    units_val = float(order_data.get("units", 0))
    return {
        "orderID": order_data.get("id"),
        "instrument": order_data.get("instrument"),
        "side": "BUY" if units_val > 0 else "SELL",
        "type": order_data.get("type"),
        "status": order_data.get("state"),
        "priceBound": order_data.get("priceBound"),
        "units": abs(units_val),
    }


def cancel_order(client: OANDAClient, instrument: str, order_id: int) -> Dict[str, Any]:
    instrument = validate_instrument(instrument)
    logger.info("cancel: %s order_id=%s", instrument, order_id)

    account_id = client._account_id
    endpoint = f"/v3/accounts/{account_id}/orders/{order_id}/cancel"

    raw = client.delete(endpoint)
    order_fill_txn = raw.get("orderFillTransaction", {})
    
    return {
        "orderID": order_fill_txn.get("orderID"),
        "instrument": order_fill_txn.get("instrument"),
        "status": "CANCELLED",
    }


def list_open_orders(client: OANDAClient, instrument: Optional[str] = None) -> List[Dict[str, Any]]:
    params = {}
    if instrument:
        params["instrument"] = validate_instrument(instrument)
        logger.info("list: %s", params["instrument"])
    else:
        logger.info("list: all instruments")

    account_id = client._account_id
    endpoint = f"/v3/accounts/{account_id}/orders"

    raw_list = client.get(endpoint, params=params)
    orders_data = raw_list.get("orders", [])
    
    if not isinstance(orders_data, list):
        orders_data = [orders_data]

    orders = []
    for o in orders_data:
        units_val = float(o.get("units", 0))
        orders.append({
            "orderID": o.get("id"),
            "instrument": o.get("instrument"),
            "side": "BUY" if units_val > 0 else "SELL",
            "type": o.get("type"),
            "status": o.get("state"),
            "units": abs(units_val),
            "priceBound": o.get("priceBound"),
        })

    logger.info("list: %d orders", len(orders))
    return orders


def get_account_balance(client: OANDAClient) -> List[Dict[str, Any]]:
    logger.info("balance: account info requested")

    account_id = client._account_id
    endpoint = f"/v3/accounts/{account_id}"

    raw = client.get(endpoint)
    account = raw.get("account", {})
    
    balances = [{
        "currency": "USD",
        "balance": account.get("balance"),
        "equity": account.get("equity"),
        "marginUsed": account.get("marginUsed"),
        "marginAvailable": account.get("marginAvailable"),
        "unrealizedPL": account.get("unrealizedPL"),
    }]

    logger.info("balance: retrieved")
    return balances
