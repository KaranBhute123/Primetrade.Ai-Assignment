"""Input validation for order placement."""

VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT"}
KNOWN_SYMBOLS = {
    "BTCUSDT", "ETHUSDT", "BNBUSDT", "XRPUSDT", "SOLUSDT",
    "ADAUSDT", "DOGEUSDT", "AVAXUSDT", "DOTUSDT", "MATICUSDT",
}


def validate_symbol(symbol: str) -> str:
    if not symbol or not symbol.strip():
        raise ValueError("Symbol cannot be empty. Example: BTCUSDT")
    symbol = symbol.strip().upper()
    if not symbol.isalnum():
        raise ValueError(f"Symbol '{symbol}' contains invalid characters. Use alphanumeric only.")
    if symbol not in KNOWN_SYMBOLS:
        import warnings
        warnings.warn(f"Symbol '{symbol}' not in known list. Proceeding anyway.", stacklevel=2)
    return symbol


def validate_side(side: str) -> str:
    if not side:
        raise ValueError("Side cannot be empty. Must be BUY or SELL.")
    side = side.strip().upper()
    if side not in VALID_SIDES:
        raise ValueError(f"Invalid side '{side}'. Must be BUY or SELL.")
    return side


def validate_quantity(quantity: float) -> float:
    try:
        quantity = float(quantity)
    except (TypeError, ValueError):
        raise ValueError(f"Quantity must be a number. Got: '{quantity}'")
    if quantity <= 0:
        raise ValueError(f"Quantity must be > 0. Got: {quantity}")
    return quantity


def validate_price(price, field_name: str = "price") -> float:
    if price is None:
        raise ValueError(f"'{field_name}' is required.")
    try:
        price = float(price)
    except (TypeError, ValueError):
        raise ValueError(f"'{field_name}' must be a number. Got: '{price}'")
    if price <= 0:
        raise ValueError(f"'{field_name}' must be > 0. Got: {price}")
    return price


def validate_market_order(symbol: str, side: str, quantity: float) -> dict:
    return {
        "symbol": validate_symbol(symbol),
        "side": validate_side(side),
        "quantity": validate_quantity(quantity),
    }


def validate_limit_order(symbol: str, side: str, quantity: float, price: float) -> dict:
    return {
        "symbol": validate_symbol(symbol),
        "side": validate_side(side),
        "quantity": validate_quantity(quantity),
        "price": validate_price(price, "price"),
    }
