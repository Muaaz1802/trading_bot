# Binance Futures Testnet Trading Bot

A Python CLI application that places **Market**, **Limit**, and **Stop-Limit** orders on [Binance Futures Testnet (USDT-M)](https://testnet.binancefuture.com).

## Features

- **MARKET orders** – instant execution at current price
- **LIMIT orders** – placed at a specified price
- **STOP_LIMIT orders** *(bonus)* – triggered when stop price is reached
- **Interactive CLI mode** with guided prompts and validation
- **One-shot CLI mode** via `argparse` for scripting
- Structured logging to console + rotating log file
- Full input validation with clear error messages
- Clean separation: API client → order logic → CLI layer

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py          # Package marker
│   ├── client.py            # Binance REST API client (HMAC-SHA256 auth)
│   ├── orders.py            # Order building, placement, formatting
│   ├── validators.py        # Input validation helpers
│   └── logging_config.py    # Rotating file + console logger setup
├── logs/                    # Generated at runtime
│   └── trading_bot.log
├── cli.py                   # CLI entry point (argparse)
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

## Setup

### 1. Prerequisites
- Python 3.8+
- A [Binance Futures Testnet](https://testnet.binancefuture.com) account with API credentials

### 2. Clone & install

```bash
git clone <repo-url>
cd trading_bot

# Create and activate a virtual environment (recommended)
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Configure credentials

```bash
cp .env.example .env
# Edit .env and paste your testnet API key + secret
```

Or export them directly:

```bash
export BINANCE_API_KEY="your_key"
export BINANCE_API_SECRET="your_secret"
```

## How to Run

### Test connectivity

```bash
python cli.py ping
```

### Check current price

```bash
python cli.py price BTCUSDT
```

### Place a MARKET order

```bash
python cli.py order --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
```

### Place a LIMIT order

```bash
python cli.py order --symbol ETHUSDT --side SELL --type LIMIT --quantity 0.05 --price 3000
```

### Place a STOP_LIMIT order (bonus)

```bash
python cli.py order --symbol BTCUSDT --side SELL --type STOP_LIMIT \
    --quantity 0.001 --price 94000 --stop-price 94500
```

### Interactive mode (bonus — enhanced CLI UX)

```bash
python cli.py interactive
```

This launches a menu with guided prompts, input validation messages, and order confirmation.

## Example Output

### Market Order

```
╔══════════════════════════════════════════════╗
║            ORDER REQUEST SUMMARY             ║
╠══════════════════════════════════════════════╣
  Symbol        : BTCUSDT
  Side          : BUY
  Order Type    : MARKET
  Quantity      : 0.001
╚══════════════════════════════════════════════╝

╔══════════════════════════════════════════════╗
║            ORDER RESPONSE DETAILS            ║
╠══════════════════════════════════════════════╣
  Order ID      : 123456789
  Symbol        : BTCUSDT
  Side          : BUY
  Type          : MARKET
  Status        : FILLED
  Orig Qty      : 0.001
  Executed Qty  : 0.001
  Avg Price     : 97234.50
╚══════════════════════════════════════════════╝

[SUCCESS] Order 123456789 placed successfully (status: FILLED).
```

## Logging

All API requests, responses, and errors are logged to `logs/trading_bot.log` (rotating, 5 MB max, 3 backups).

Set `LOG_LEVEL=DEBUG` in `.env` for verbose output during development.

## Assumptions

1. **Testnet only** – the base URL is hard-coded to `https://testnet.binancefuture.com`. Do not point this at production.
2. **USDT-M Futures** – uses `/fapi/v1/` endpoints exclusively.
3. **No position management** – this bot places individual orders; it does not manage open positions or portfolio risk.
4. **GTC time-in-force** – limit and stop-limit orders default to Good-Til-Cancelled.
5. **Quantity precision** – the user is responsible for providing a quantity that meets the symbol's lot-size filter. Invalid values will be caught by the API and shown as a clear error.

## Dependencies

| Package        | Purpose                              |
|----------------|--------------------------------------|
| requests       | HTTP client for Binance REST API     |
| python-dotenv  | Load `.env` credentials              |

No heavy frameworks — the bot uses only the Python standard library plus the two packages above.

## License

MIT
