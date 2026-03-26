"""Input validation for order placement."""

VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT", "STOP-LIMIT", "TWAP"}
KNOWN_INSTRUMENTS = {
    "EUR_USD", "GBP_USD", "USD_JPY", "USD_CHF", "AUD_USD",
    "USD_CAD", "NZD_USD", "EUR_GBP", "EUR_JPY", "GBP_JPY",
    "GOLD", "CRUDE_OIL", "NATGAS", "SPY", "AAPL",
}


def validate_instrument(instrument: str) -> str:
    if not instrument or not instrument.strip():
        raise ValueError("Instrument cannot be empty. Example: EUR_USD")
    instrument = instrument.strip().upper()
    # Allow alphanumeric and underscore for OANDA instruments
    if not all(c.isalnum() or c == "_" for c in instrument):
        raise ValueError(f"Instrument '{instrument}' contains invalid characters. Use alphanumeric and underscore only.")
    if instrument not in KNOWN_INSTRUMENTS:
        import warnings
        warnings.warn(f"Instrument '{instrument}' not in known list. Proceeding anyway.", stacklevel=2)
    return instrument


def validate_side(side: str) -> str:
    if not side:
        raise ValueError("Side cannot be empty. Must be BUY or SELL.")
    side = side.strip().upper()
    if side not in VALID_SIDES:
        raise ValueError(f"Invalid side '{side}'. Must be BUY or SELL.")
    return side


def validate_units(units: float) -> float:
    try:
        units = float(units)
    except (TypeError, ValueError):
        raise ValueError(f"Units must be a number. Got: '{units}'")
    if units <= 0:
        raise ValueError(f"Units must be > 0. Got: {units}")
    return units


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


def validate_market_order(instrument: str, side: str, units: float) -> dict:
    return {
        "instrument": validate_instrument(instrument),
        "side": validate_side(side),
        "units": validate_units(units),
    }


def validate_limit_order(instrument: str, side: str, units: float, price: float) -> dict:
    return {
        "instrument": validate_instrument(instrument),
        "side": validate_side(side),
        "units": validate_units(units),
        "price": validate_price(price, "price"),
    }


def validate_stop_limit_order(instrument: str, side: str, units: float, stop_price: float, limit_price: float) -> dict:
    """Validate Stop-Limit order: stop_price triggers, limit_price is execution range."""
    instrument = validate_instrument(instrument)
    side = validate_side(side)
    units = validate_units(units)
    stop_price = validate_price(stop_price, "stop_price")
    limit_price = validate_price(limit_price, "limit_price")
    
    # For stop-limit: price should be "between" stop and limit (or close to trigger)
    if side == "BUY":
        # Stop price should be below current market (triggers when price drops to stop)
        # Limit price should be at or below stop price (execution floor)
        if limit_price > stop_price:
            raise ValueError(f"For BUY Stop-Limit: limit_price ({limit_price}) must be <= stop_price ({stop_price})")
    else:  # SELL
        # Stop price should be above current market (triggers when price rises to stop)
        # Limit price should be at or above stop price (execution ceiling)
        if limit_price < stop_price:
            raise ValueError(f"For SELL Stop-Limit: limit_price ({limit_price}) must be >= stop_price ({stop_price})")
    
    return {
        "instrument": instrument,
        "side": side,
        "units": units,
        "stop_price": stop_price,
        "limit_price": limit_price,
    }


def validate_twap_order(instrument: str, side: str, units: float, duration_minutes: int, num_chunks: int) -> dict:
    """Validate TWAP (Time-Weighted Average Price) order.
    
    TWAP divides the order into smaller chunks executed over time.
    duration_minutes: Total time to execute the order
    num_chunks: Number of smaller orders to split into
    """
    instrument = validate_instrument(instrument)
    side = validate_side(side)
    units = validate_units(units)
    
    if not isinstance(duration_minutes, int) or duration_minutes <= 0:
        raise ValueError(f"Duration must be positive integer (minutes). Got: {duration_minutes}")
    
    if not isinstance(num_chunks, int) or num_chunks <= 0:
        raise ValueError(f"Number of chunks must be positive integer. Got: {num_chunks}")
    
    if num_chunks > units:
        raise ValueError(f"Number of chunks ({num_chunks}) cannot exceed total units ({units})")
    
    # Use integer division and round to whole units
    chunk_size = int(units // num_chunks)
    interval_minutes = duration_minutes / num_chunks
    
    if chunk_size <= 0:
        raise ValueError(f"Chunk size too small: {units} units / {num_chunks} chunks = {chunk_size} units per chunk (must be > 0)")
    
    return {
        "instrument": instrument,
        "side": side,
        "units": units,
        "duration_minutes": duration_minutes,
        "num_chunks": num_chunks,
        "chunk_size": chunk_size,
        "interval_minutes": interval_minutes,
    }
