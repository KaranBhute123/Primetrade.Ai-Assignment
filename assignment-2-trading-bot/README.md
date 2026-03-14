# Binance Futures Testnet Trading Bot

A production-grade Python CLI application for managing spot and perpetual futures orders on the Binance Futures Testnet.

## Overview

This application provides a clean, RESTful interface to the Binance Futures API. It implements complete order lifecycle management including placement, status tracking, cancellation, and account balance queries with integrated rate limiting, logging, and error handling.

## Features

- **Order Types:** MARKET and LIMIT orders with BUY/SELL support
- **Order Management:** Status tracking, bulk listing, and cancellation
- **Account Information:** Real-time balance queries with unrealized P&L
- **Rate Limiting:** Conservative sliding-window tracker (1200 req/min, 300 orders/min)
- **Request Signing:** HMAC-SHA256 authentication with automatic server time sync
- **Comprehensive Logging:** DEBUG-level file logging + WARNING-level console output
- **Production-Ready:** Input validation, error handling, and graceful degradation
- **Rich CLI:** Colored output with formatted tables and status indicators

## Architecture

```
bot/
├── client.py           # HTTP client with rate limiting
├── orders.py           # Order placement logic
├── order_manager.py    # Status, cancellation, listing
├── validators.py       # Input validation
└── logging_config.py   # Logging setup
cli.py                   # CLI interface
.env                     # API configuration
requirements.txt         # Dependencies
```

## Installation & Configuration

### Prerequisites
- Python 3.8+
- [Binance Futures Testnet](https://testnet.binancefuture.com) account

### Steps

1. **Get API Credentials**
   - Register at https://testnet.binancefuture.com
   - Navigate to API Management
   - Generate API Key & Secret

2. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure Environment**
   ```bash
   cp .env.example .env
   # Edit .env with your API credentials
   ```

   Example `.env`:
   ```
   BINANCE_API_KEY=your_api_key
   BINANCE_API_SECRET=your_api_secret
   BINANCE_BASE_URL=https://testnet.binancefuture.com
   ```

## Usage

All commands follow the format: `python cli.py <command> [options]`

### Place Orders

**MARKET Order** — Executes immediately at best available price
```bash
python cli.py order --symbol BTCUSDT --side BUY --type MARKET --qty 0.002
python cli.py order --symbol BTCUSDT --side SELL --type MARKET --qty 0.002
```

**LIMIT Order** — Executes at specified price or better
```bash
python cli.py order --symbol BTCUSDT --side BUY --type LIMIT --qty 0.002 --price 62000
python cli.py order --symbol BTCUSDT --side SELL --type LIMIT --qty 0.002 --price 150000
```

### Manage Orders

**Check Status**
```bash
python cli.py status --symbol BTCUSDT --order-id 12813052548
```

**Cancel Order**
```bash
python cli.py cancel --symbol BTCUSDT --order-id 12813052548
```

**List Open Orders**
```bash
python cli.py list --symbol BTCUSDT  # Filtered by symbol
python cli.py list                    # All open orders
```

**Check Balance**
```bash
python cli.py balance               # All non-zero balances
python cli.py balance --asset USDT  # Specific asset
```

## Response Format

All order responses contain:
- **Order ID:** Unique identifier for tracking
- **Status:** NEW, FILLED, PARTIALLY_FILLED, CANCELED, REJECTED, EXPIRED
- **Executed Qty:** Filled quantity
- **Avg Price:** Average execution price

## Logging

Activity is logged to `trading_bot.log` with dual output:
- **File**: DEBUG level (complete request/response details)
- **Console**: WARNING level only (errors and advisories)

Log format: `timestamp | level | module | message | context`

Log files rotate automatically at 5 MB with 3 backups retained.

## Architecture & Implementation

### Request Signing
The client implements HMAC-SHA256 request signing as required by Binance:
1. Construct query string with all parameters sorted alphabetically
2. Append current timestamp (synced with Binance server to prevent -1021 errors)
3. Sign with API secret key using HMAC-SHA256
4. Include signature in request header

### Rate Limiting
Uses a sliding-window deque to track all requests over the past 60 seconds:
- Binance limit: 1200 requests/min, 300 orders/min
- Client threshold: 80% (960 requests/min, 240 orders/min)
- When limit approached: automatically sleep and log warning
- On HTTP 429: raise `RateLimitError` with clear message

### Input Validation
All validation occurs **before** any API call in `validators.py`:
- Symbol format validation (e.g., BTCUSDT)
- Side validation (BUY/SELL)
- Quantity and price validation (must be positive)
- Logical price relationship checks
- This prevents wasted API requests and provides clear error messages

## Implementation Details

### Why Direct REST Over Libraries?
The solution uses direct HTTP calls via `httpx` rather than a client library like `python-binance`. This approach:
- Demonstrates complete understanding of Binance API mechanics
- Provides full visibility into request signing and parameter handling
- Avoids abstraction layers that hide API behavior
- Enables precise error handling and logging

### Command-Line Interface
Built with `click` (declarative argument parsing) and `rich` (professional colored output). Provides automatic `--help` generation and consistent command structure across all operations.

## Known Limitations

**Binance Testnet Restriction**: The Binance Futures testnet does not support STOP_LIMIT or OCO orders through the primary REST endpoint. These features are not implemented bugs — they are API limitations of the testnet environment. The implementation supports MARKET and LIMIT orders which work reliably on testnet.

## Assumptions

1. **Testnet environment** — Base URL defaults to `https://testnet.binancefuture.com`. Production API keys should not be used.
2. **USDT-M perpetuals** — All orders use USDT-margined perpetual futures contracts.
3. **GTC time-in-force** — All LIMIT orders use Good Till Cancelled (can be modified in `orders.py` if needed).
4. **Minimum order size** — Binance testnet enforces ~5 USDT minimum notional value per order.
5. **Symbol precision** — Each trading pair has specific tick size and lot size constraints (e.g., BTCUSDT: 3 decimal places for quantity, 1 for price).

## Development & Testing

### Example Command Sequence

```bash
# Check USDT balance
python cli.py balance --asset USDT

# Place test MARKET buy
python cli.py order --symbol BTCUSDT --side BUY --type MARKET --qty 0.001

# Place test LIMIT sell above current price (will remain open)
python cli.py order --symbol BTCUSDT --side SELL --type LIMIT --qty 0.001 --price 999999

# List all open orders for symbol
python cli.py list --symbol BTCUSDT

# Check specific order status
python cli.py status --symbol BTCUSDT --order-id 12813052548

# Cancel the order
python cli.py cancel --symbol BTCUSDT --order-id 12813052548
```

## Support & Troubleshooting

If you encounter API errors:
- **Error -1021**: Local time is out of sync. The client automatically corrects this.
- **Error -4120**: Feature not supported on testnet (e.g., STOP orders).
- **Error 429**: Rate limit exceeded. The client implements sliding-window limits.
- **Error 401**: Invalid API key or signature. Verify `.env` credentials.

Check `trading_bot.log` for detailed request/response logging when debugging.

## License

This project was created as an assignment demonstration.
