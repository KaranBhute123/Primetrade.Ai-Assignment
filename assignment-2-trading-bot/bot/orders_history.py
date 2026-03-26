import json
import os
from datetime import datetime
from typing import Dict, List, Any

HISTORY_FILE = "order_history.json"


def save_order(order_data: Dict[str, Any]) -> None:
    history = load_history()
    order_entry = {
        "timestamp": datetime.utcnow().isoformat(),
        "orderId": order_data.get("orderId"),
        "instrument": order_data.get("instrument"),
        "side": order_data.get("side"),
        "type": order_data.get("type"),
        "units": order_data.get("units"),
        "price": order_data.get("priceBound"),
        "status": order_data.get("status"),
        "avgPrice": order_data.get("avgPrice"),
    }
    history.append(order_entry)
    
    with open(HISTORY_FILE, "w") as f:
        json.dump(history, f, indent=2)


def load_history() -> List[Dict[str, Any]]:
    if not os.path.exists(HISTORY_FILE):
        return []
    
    try:
        with open(HISTORY_FILE, "r") as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError):
        return []


def get_trade_stats() -> Dict[str, Any]:
    history = load_history()
    
    if not history:
        return {
            "total_trades": 0,
            "buy_orders": 0,
            "sell_orders": 0,
            "filled_orders": 0,
            "pending_orders": 0,
            "total_units_traded": 0.0,
        }
    
    buy_count = sum(1 for o in history if o.get("side") == "BUY")
    sell_count = sum(1 for o in history if o.get("side") == "SELL")
    filled_count = sum(1 for o in history if o.get("status") == "FILLED")
    pending_count = sum(1 for o in history if o.get("status") in ["PENDING", "NEW"])
    total_units = sum(float(o.get("units", 0)) for o in history)
    
    return {
        "total_trades": len(history),
        "buy_orders": buy_count,
        "sell_orders": sell_count,
        "filled_orders": filled_count,
        "pending_orders": pending_count,
        "total_units_traded": total_units,
    }


def get_recent_trades(limit: int = 10) -> List[Dict[str, Any]]:
    history = load_history()
    return sorted(history, key=lambda x: x.get("timestamp", ""), reverse=True)[:limit]
