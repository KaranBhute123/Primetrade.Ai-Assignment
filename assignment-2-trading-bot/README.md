# OANDA Forex Trading Bot

A command-line trading bot for executing and managing forex orders on OANDA. Supports multiple order types including MARKET, LIMIT, STOP-LIMIT, and TWAP (Time-Weighted Average Price) orders with comprehensive logging and error handling.

## Features

### Order Types
- **MARKET** - Instant execution at current market price
- **LIMIT** - Execute at specified price or better
- **STOP-LIMIT** - Conditional order with stop and limit prices
- **TWAP** - Time-Weighted Average Price across multiple chunks

### Capabilities
- Place and manage multiple order types
- Track real-time order status
- View account balance and available margin
- Persistent trade history with statistics
- Comprehensive request/response logging
- Built-in rate limiting for API quotas

### Supported Instruments
EUR_USD, GBP_USD, USD_JPY, USD_CHF, AUD_USD, USD_CAD, NZD_USD, EUR_GBP, EUR_JPY, GBP_JPY, and many commodities and stocks.

## Quick Start

### Requirements
- Python 3.8+
- OANDA account (practice or live)

### Installation

```bash
# Clone the repository
git clone <repository-url>
cd assignment-2-trading-bot

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Setup credentials
cp .env.example .env
# Edit .env with your OANDA API key and account ID
```

### First Trade

```bash
# Check your account balance
python cli.py balance

# Place a market order
python cli.py order --instrument EUR_USD --side BUY --type MARKET --units 100

# List all open orders
python cli.py list

# View trade history
python cli.py history
```

## Commands

### Place Orders

**MARKET Order** (immediate execution):
```bash
python cli.py order --instrument EUR_USD --side BUY --type MARKET --units 1000
```

**LIMIT Order** (at specified price):
```bash
python cli.py order --instrument EUR_USD --side SELL --type LIMIT --units 500 \
  --price 1.1600
```

**STOP-LIMIT Order** (trigger + execution range):
```bash
python cli.py order --instrument EUR_USD --side BUY --type STOP-LIMIT \
  --units 300 --stop-price 1.1500 --limit-price 1.1480
```

**TWAP Order** (split execution over time):
```bash
python cli.py order --instrument EUR_USD --side BUY --type TWAP \
  --units 1000 --chunks 5 --duration 30
```
This executes 200 units every 6 minutes for 30 minutes.

### Order Management

```bash
# Check account balance
python cli.py balance

# List open orders
python cli.py list [--instrument EUR_USD]

# Get specific order status
python cli.py status --instrument EUR_USD --order-id 12345

# Cancel an order
python cli.py cancel --instrument EUR_USD --order-id 12345

# View trade history
python cli.py history [--limit 20]

# Display statistics
python cli.py stats

# Show help
python cli.py help
```

## Order Types Explained

### MARKET Orders
Execute immediately at the current market price. Best for entering/exiting positions quickly.

```bash
python cli.py order --instrument EUR_USD --side BUY --type MARKET --units 500
```

### LIMIT Orders
Place an order at a specific price or better. The order remains open until filled or canceled.
- BUY LIMIT: Executes at limit price or lower
- SELL LIMIT: Executes at limit price or higher

```bash
python cli.py order --instrument EUR_USD --side BUY --type LIMIT --units 300 --price 1.1850
```

### STOP-LIMIT Orders
Combines a stop price (trigger) with a limit price (execution range). Useful for reducing risk.

```bash
python cli.py order --instrument EUR_USD --side BUY --type STOP-LIMIT \
  --units 200 --stop-price 1.1550 --limit-price 1.1520
```

When price drops to 1.1550, a LIMIT order is created at 1.1520 (or better).

### TWAP Orders
Splits large orders into smaller chunks executed over time to reduce market impact.

```bash
python cli.py order --instrument EUR_USD --side BUY --type TWAP \
  --units 1000 --chunks 5 --duration 30
```

This creates 5 market orders of 200 units each, spaced 6 minutes apart.

## Configuration

Create a `.env` file with your OANDA credentials:

```
OANDA_API_KEY=your_api_token
OANDA_ACCOUNT_ID=your_account_id
OANDA_BASE_URL=https://api-fxpractice.oanda.com
```

For live trading, use: `https://api-fxtrade.oanda.com`

## Logging

The bot logs all activity to `trading_bot.log`:
- **File Output**: DEBUG level (complete details)
- **Console Output**: WARNING level (errors only)

Log entries include timestamp, level, module, and full request/response details.

Logs rotate automatically at 5 MB with 3 backups retained.

## Project Structure

```
bot/
├── client.py           - OANDA API client with rate limiting
├── orders.py           - Order placement logic
├── order_manager.py    - Status, balance, list, cancel operations
├── orders_history.py   - Trade history persistence
├── validators.py       - Input validation
└── logging_config.py   - Logging setup

cli.py                  - Command-line interface
requirements.txt        - Python dependencies
.env.example           - Configuration template
README.md              - This file
```

## Error Handling

The bot validates all input before making API calls and handles common errors:

| Error | Solution |
|-------|----------|
| Invalid credentials | Check `.env` file with OANDA API key and account ID |
| Invalid instrument | Use format like EUR_USD or GBP_USD |
| Rate limit exceeded | Bot auto-retries; check logs if persistent |
| Invalid order details | Verify units > 0, prices positive, stop > limit for sells |

## Technical Details

### Rate Limiting
Client tracks a 60-second window of all requests:
- OANDA limit: 240 requests/min
- Bot threshold: 192 requests/min (80%)
- Automatic back-off when approaching limit

### Validation
All input validated before API calls:
- Instrument format and availability
- Order side (BUY/SELL) and type validity
- Units and prices (positive, correct precision)
- Logic checks (stop price above limit for buys, etc.)

### Authentication
Authorization via Bearer token in headers:
```
Authorization: Bearer {OANDA_API_KEY}
```

## Testing

Test all features with this sequence:

```bash
# 1. Check starting balance
python cli.py balance

# 2. Place test orders
python cli.py order --instrument EUR_USD --side BUY --type MARKET --units 100
python cli.py order --instrument EUR_USD --side SELL --type LIMIT --units 50 --price 1.20

# 3. Monitor orders
python cli.py list
python cli.py status --instrument EUR_USD --order-id <order_id>

# 4. View history and stats
python cli.py history
python cli.py stats

# 5. Cleanup
python cli.py cancel --instrument EUR_USD --order-id <order_id>
```

All commands log to `trading_bot.log` with full details.

## Troubleshooting

**401 Unauthorized Error**
- Verify API key in `.env`
- Regenerate API token in OANDA account settings

**404 Not Found**
- Check instrument name (use EUR_USD format, not EUR/USD)
- Verify order ID exists

**Rate Limit Exceeded**
- Client implements automatic rate limiting
- Check logs for throttling messages

**Order Remains Pending**
- LIMIT orders wait for price conditions
- Use `python cli.py status` to check status
- Cancel with `python cli.py cancel` if needed

## Dependencies

- `httpx` - HTTP client with connection pooling
- `click` - CLI argument parsing
- `rich` - Formatted console output
- `python-dotenv` - Environment variable management

## License

This project is provided for educational and trading purposes.

---

Version 2.0 | Python 3.8+ | OANDA v3 API
