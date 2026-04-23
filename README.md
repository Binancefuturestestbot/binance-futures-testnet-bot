# Binance Futures Testnet — Trading Bot

A clean, minimal Python CLI that places **MARKET**, **LIMIT**, and **STOP_MARKET** orders on the [Binance Futures Testnet (USDT-M)](https://testnet.binancefuture.com).

---

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py
│   ├── client.py          # Binance REST client (signing, HTTP)
│   ├── orders.py          # Order placement logic
│   ├── validators.py      # Input validation
│   └── logging_config.py  # Rotating file + console logging
├── cli.py                 # CLI entry point (argparse)
├── logs/
│   ├── market_order.log   # Sample MARKET order log
│   └── limit_order.log    # Sample LIMIT order log
├── requirements.txt
└── README.md
```

---

## Setup

### 1 — Get a Demo account & API keys

1. Go to [https://demo.binance.com](https://demo.binance.com)
2. Log in with your Binance account and enable **Demo Trading**.
3. Go to **Settings → API Management** → create a key with **Enable Futures** checked.
4. Copy your **API Key** and **Secret Key**.

### 2 — Clone & install

```bash
git clone https://github.com/YOUR_USERNAME/trading-bot.git
cd trading-bot
pip install -r requirements.txt
```

### 3 — Set credentials

**Option A — environment variables (recommended)**

```bash
export BINANCE_API_KEY="your_api_key_here"
export BINANCE_API_SECRET="your_api_secret_here"
```

**Option B — pass on the command line**

```bash
python cli.py ... --api-key YOUR_KEY --api-secret YOUR_SECRET
```

---

## How to Run

### MARKET order

```bash
python cli.py \
  --symbol BTCUSDT \
  --side BUY \
  --type MARKET \
  --quantity 0.001
```

### LIMIT order

```bash
python cli.py \
  --symbol BTCUSDT \
  --side SELL \
  --type LIMIT \
  --quantity 0.001 \
  --price 70000
```

### STOP_MARKET order *(bonus)*

```bash
python cli.py \
  --symbol BTCUSDT \
  --side SELL \
  --type STOP_MARKET \
  --quantity 0.001 \
  --stop-price 60000
```

### Cancel an open order

```bash
python cli.py --symbol BTCUSDT --cancel 13064964953
```

---

## Example Output

```
════════════════════════════════════════════════
  ORDER REQUEST SUMMARY
════════════════════════════════════════════════
  Symbol     : BTCUSDT
  Side       : BUY
  Type       : MARKET
  Quantity   : 0.001
════════════════════════════════════════════════

────────────────────────────────────────────────
  ORDER RESULT
────────────────────────────────────────────────
  Order ID    : 4751283910
  Symbol      : BTCUSDT
  Side        : BUY
  Type        : MARKET
  Status      : FILLED
  Quantity    : 0.001
  Executed    : 0.001
  Avg Price   : 67423.50
  Price       : 0
────────────────────────────────────────────────
✓  Order placed successfully!
```

---

## Logging

All activity is logged to `logs/trading_bot.log` (rotating, max 5 MB × 3 backups).

- **Console** → INFO and above
- **File** → DEBUG and above (includes full request/response bodies)

Sample logs from real testnet runs are in `logs/market_order.log` and `logs/limit_order.log`.

---

## Assumptions

- USDT-M Futures testnet only (`https://testnet.binancefuture.com`).
- `timeInForce` defaults to `GTC` for LIMIT orders.
- Quantities must be valid for the symbol (the testnet enforces the same filters as mainnet). For BTCUSDT the minimum quantity is `0.001`.
- Only `httpx` is used — no `python-binance` dependency.

---

## Requirements

```
httpx>=0.27.0
Python 3.10+
```
