# Aave V3 USDC Capacity Bot

Polls the Aave V3 USDC lending pool on Ethereum mainnet every 60 seconds and sends a Telegram notification the moment available withdrawal liquidity crosses a configurable threshold.

## How it works

Available liquidity in Aave V3 equals `USDC.balanceOf(aUSDC_contract)` — the same number displayed as "Available liquidity" on the Aave UI. When borrow utilization is high, this drops; when borrowers repay or new deposits arrive, it rises. The bot watches for the upward crossing of your threshold and alerts exactly once per crossing.

## Setup

```bash
cd ../aave-v3-usdc-capacity-bot
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.sample .env
# edit .env with your real values
```

## Run

```bash
source .venv/bin/activate
python bot.py
```

Runs in the foreground. Keep it alive under `tmux` or `screen` for background monitoring.

## Configuration

All tunables live in `.env`:

| Variable | Purpose |
|----------|---------|
| `RPC_URL` | Any Ethereum mainnet JSON-RPC endpoint |
| `WITHDRAWAL_THRESHOLD_USDC` | USDC amount that triggers an alert |
| `POLL_INTERVAL_SECONDS` | Seconds between checks |
| `TELEGRAM_BOT_TOKEN` | Bot token from @BotFather |
| `TELEGRAM_CHAT_ID` | Chat ID where alerts are sent |

## Alert semantics

- Edge-triggered: alert fires only when liquidity transitions from below to at-or-above the threshold.
- If you launch the bot while liquidity is already above threshold, you get one alert on the first tick.
- When liquidity drops below the threshold, internal state resets; the next crossing alerts again.

## Testing

```bash
python -m pytest tests/ -v
```

Covers the edge-detection state machine. Chain-read and Telegram delivery are verified by manual smoke-test (run the bot and lower `WITHDRAWAL_THRESHOLD_USDC` below current liquidity).
