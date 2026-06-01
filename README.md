# Sentinel FX

Sentinel FX is a modular AI-assisted forex trading platform built for reliability-first automated execution. The system combines live market ingestion, technical analysis, candlestick intelligence, machine learning trade filtering, risk controls, Telegram alerting, WebSocket streaming, and a React operations dashboard.

## Architecture

- `backend/`: FastAPI application, trading engines, AI pipeline, persistence, and APIs.
- `frontend/`: React + Tailwind dashboard for monitoring, signals, and operations.
- `infra/`: Docker and deployment assets for local and cloud environments.

## Core Capabilities

- MetaTrader 5 market data and execution adapter with reconnect handling
- Multi-symbol, multi-timeframe OHLCV ingestion and WebSocket price streaming
- Watchlist scanner that ranks AI-approved opportunities across major forex pairs
- Indicator engine: RSI, MACD, EMA, SMA, Bollinger Bands, ATR, volume, trend, support/resistance
- Candlestick detection: engulfing, pin bar, doji, morning star, evening star, hammer, shooting star
- Incremental AI trade-quality model using engineered candle and indicator features
- Paper trading and live trading execution modes
- Risk controls: lot sizing, daily loss guardrails, drawdown lock, cooldowns, exposure limits
- Telegram operational and trade notifications
- Historical backtesting and analytics
- SQLite by default, structured for PostgreSQL migration

## Backend Quick Start

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -e .
copy .env.example .env
uvicorn backend.app.main:app --reload --host 0.0.0.0 --port 8000
```

Current local backend URL:

- `http://localhost:8000/api/v1/health`

## Frontend Quick Start

```bash
cd frontend
npm install
npm run dev
```

Current local frontend URL:

- `http://localhost:5173`

Phone URL on the same Wi-Fi:

- Open `http://<PC-LAN-IP>:5173` on the phone
- On this PC right now, the detected Wi-Fi IP is `192.168.1.5`, so the phone URL is `http://192.168.1.5:5173`
- The frontend automatically rewrites backend and WebSocket calls from `localhost` to the PC LAN host when opened from another device

## Testing

```bash
pytest
```

## Operator Workflow

- Set `OPERATOR_API_KEY` in `.env` and `VITE_OPERATOR_API_KEY` in `frontend/.env` to protect operational routes
- Use `POST /api/v1/trades/auto` or the dashboard auto-trade button to create a filtered trade
- Use `POST /api/v1/trades/auto-best` or the dashboard best-ranked trade button to scan the watchlist and trade the highest-ranked AI-approved pair
- Use `GET /api/v1/analysis/scan` to inspect ranked watchlist opportunities
- Use `POST /api/v1/trades/sync` or the dashboard sync button to reconcile lifecycle state
- Use `POST /api/v1/trades/{trade_id}/close` or the dashboard close button to force-close an open trade
- Use `GET /api/v1/trades/broker/positions` to inspect MT5 open positions directly

## Telegram Setup

- Create a bot with BotFather and copy the bot token into `TELEGRAM_BOT_TOKEN`
- Send a message to that bot once, then determine your chat ID and place it in `TELEGRAM_CHAT_ID`
- Restart the backend after updating `.env`

## Live Trading Notes

Live MetaTrader 5 execution requires a running MT5 terminal, broker credentials, and validated symbol permissions. Start in paper mode, confirm telemetry and risk logic, then enable live execution only after environment and broker validation.

To enable live demo execution after validation:

- set `PAPER_TRADING=false` in `.env`
- confirm MT5 login details in `.env`
- restart the backend
