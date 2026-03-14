# Primetrade.AI - Technical Assignments

This repository contains two technical assignments demonstrating Python development, API integration, and software engineering best practices.

## 📋 Assignments Overview

### Assignment 1: Trader Sentiment Analysis
**Location:** [`assignment-1-sentiment-analysis/`](./assignment-1-sentiment-analysis/)

A comprehensive data analysis project analyzing trader sentiment from multiple sources.

**Key Features:**
- Multi-source sentiment data collection
- Advanced analytics and visualizations
- Statistical analysis and reporting
- Structured output pipeline

**Tech Stack:** Python, Pandas, NumPy, Matplotlib

**How to Run:**
```bash
cd assignment-1-sentiment-analysis
pip install -r requirements.txt
python run_all_analyses.py
```

---

### Assignment 2: Binance Futures Trading Bot
**Location:** [`assignment-2-trading-bot/`](./assignment-2-trading-bot/)

A production-grade Python CLI application for managing perpetual futures orders on Binance Futures Testnet with professional logging, rate limiting, and error handling.

**Key Features:**
- ✅ MARKET and LIMIT order placement
- ✅ Order lifecycle management (status, cancellation, listing)
- ✅ Real-time account balance queries
- ✅ HMAC-SHA256 request signing with automatic server time sync
- ✅ Sliding-window rate limiting (1200 req/min, 300 orders/min)
- ✅ Comprehensive debug logging with file rotation
- ✅ Rich CLI output with colored tables and formatting
- ✅ Complete input validation and error handling

**Commands:**
```bash
# Place orders
python cli.py order --symbol BTCUSDT --side BUY --type MARKET --qty 0.002
python cli.py order --symbol BTCUSDT --side SELL --type LIMIT --qty 0.002 --price 150000

# Manage orders
python cli.py status --symbol BTCUSDT --order-id 12813261425
python cli.py cancel --symbol BTCUSDT --order-id 12813261425
python cli.py list --symbol BTCUSDT
python cli.py balance --asset USDT
```

**Tech Stack:** Python 3.8+, httpx, click, rich, python-dotenv

**Setup:**
```bash
cd assignment-2-trading-bot
pip install -r requirements.txt
cp .env.example .env
# Add your Binance Testnet API keys to .env
python cli.py --help
```

**Architecture:**
```
bot/
├── client.py           # HTTP client with rate limiting & signing
├── orders.py           # Order placement logic
├── order_manager.py    # Order status, cancellation, listing, balance
├── validators.py       # Input validation
└── logging_config.py   # Centralized logging setup
cli.py                   # CLI entry point
```

---

## 📂 Repository Structure

```
Primetrade.AI-Assignment/
├── assignment-1-sentiment-analysis/    # Sentiment analysis project
│   ├── data/                           # Input datasets
│   ├── outputs/                        # Analysis results
│   ├── src/                            # Source code
│   ├── README.md
│   ├── requirements.txt
│   └── run_all_analyses.py
├── assignment-2-trading-bot/           # Trading bot project
│   ├── bot/
│   │   ├── client.py
│   │   ├── orders.py
│   │   ├── order_manager.py
│   │   ├── validators.py
│   │   ├── logging_config.py
│   │   └── __init__.py
│   ├── cli.py
│   ├── README.md
│   ├── requirements.txt
│   ├── .env.example
│   └── trading_bot.log (auto-generated)
├── .gitignore
└── README.md (this file)
```

---

## 🔑 Key Technologies

| Assignment | Languages | Libraries | APIs |
|-----------|-----------|-----------|------|
| 1 | Python 3.x | Pandas, NumPy, Matplotlib | Multiple sources |
| 2 | Python 3.8+ | httpx, click, rich, python-dotenv | Binance Futures |

---

## ✅ Quality Standards

Both projects meet professional software engineering standards:

- ✅ **Code Quality:** Clean, readable, well-structured
- ✅ **Error Handling:** Comprehensive exception handling with informative messages
- ✅ **Logging:** Structured logging at multiple levels (DEBUG, INFO, WARNING, ERROR)
- ✅ **Documentation:** Clear README files with setup and usage instructions
- ✅ **Validation:** Input validation and business logic checks
- ✅ **Testing:** Verified functionality with real-world test cases

---

## 📝 Usage

Each assignment can be used independently:

**Assignment 1:**
```bash
cd assignment-1-sentiment-analysis
python run_all_analyses.py
```

**Assignment 2:**
```bash
cd assignment-2-trading-bot
python cli.py --help
```

---

## 🚀 Deployment Notes

### Assignment 1
- No external API keys required
- Run `python run_all_analyses.py` to generate reports
- Check `outputs/` folder for results

### Assignment 2
- **Requires:** Binance Futures Testnet API credentials
- **Security:** Never commit `.env` files with real API keys
- **Testing:** Always use testnet URLs as specified in `.env.example`
- **Logging:** Debug logs are saved to `trading_bot.log` (auto-rotating)

---

## 📞 Support

For each assignment, refer to:
- `assignment-1-sentiment-analysis/README.md`
- `assignment-2-trading-bot/README.md`

---

**Last Updated:** March 14, 2026
