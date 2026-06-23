# AlphaForge

AlphaForge is an auditable Indian-equity research and portfolio-management platform built around
a ₹40,000 monthly SIP and a 5–10 year horizon. It produces constrained BUY/HOLD/SELL research;
live broker execution is disabled by default.

This repository is a production-oriented foundation, not a claim that an unattended system can
guarantee ₹50 lakh or maximize returns. At ₹40,000/month, contributions alone are ₹24 lakh over
5 years and ₹48 lakh over 10 years. Market returns are uncertain; taxes, costs, slippage, data
quality, and drawdowns materially affect results.

## Included

- Async FastAPI service, PostgreSQL models, Redis adapter, Alembic migration.
- Isolated Groww adapter for holdings, positions, orders, funds, transactions, quotes, and history.
- Fundamental quality and valuation metrics.
- SMA, EMA, RSI, MACD, ATR, ADX, volume profile, and relative-strength analytics.
- Composite alpha scoring and BUY/HOLD/SELL policy.
- Bull/bear/sideways/high-volatility regime detection.
- Maximum-Sharpe, minimum-variance, risk-parity, fractional Kelly, VaR, volatility targeting,
  sector/stock limits, and drawdown controls.
- Point-in-time backtester with signal lag, SIP deposits, turnover, slippage, trading costs,
  CAGR, Sharpe, Sortino, drawdown, win rate, alpha, and beta.
- Quality Growth, Momentum, Value, Sector Rotation, and Hybrid strategy signal implementations.
- React operations dashboard shell, Docker Compose, Prometheus, tests, and GitHub Actions.

## Repository

```text
backend/app/
  analytics/       fundamentals, technicals, scoring, regime, optimization
  api/             FastAPI routes and schemas
  backtest/        point-in-time engine and strategy signals
  integrations/    Groww, Redis, news/LLM boundaries
  config.py        environment configuration
  models.py        normalized PostgreSQL schema
  jobs.py          automation entry points
frontend/          React dashboard
migrations/        database migrations
ops/               monitoring configuration
tests/             unit/API tests
docs/              architecture, API, and operations
```

## Local deployment

Prerequisites: Docker 25+ and Compose v2.

```bash
cp .env.example .env
# Add Groww credentials to .env. Keep GROWW_ENABLE_LIVE_TRADING=false.
docker compose up -d postgres redis
docker compose run --rm api alembic upgrade head
docker compose up --build
```

- Dashboard: <http://localhost:3000>
- API/OpenAPI: <http://localhost:8000/docs>
- Prometheus: <http://localhost:9090>

The Groww URL paths, auth scheme, pagination fields, and response mappings in
`integrations/groww.py` must be validated against the current documentation enabled for the
specific Groww account before enabling sync. Broker APIs are versioned external contracts.

## Development

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
pytest
ruff check .
mypy backend/app
```

## Data needed for a valid 2010–present backtest

The engine accepts point-in-time matrices, but this repository intentionally does not fabricate
licensed historical data. A valid Indian-equity backtest requires:

- Survivorship-bias-free NSE/BSE membership and delisted securities.
- Split, bonus, dividend, merger, and symbol-change adjustments.
- Fundamental report publication timestamps, not only fiscal period ends.
- Historical sector classifications and benchmark constituents.
- Realistic liquidity filters, impact, STT, stamp duty, exchange charges, GST, and brokerage.
- Current tax assumptions modeled separately from pre-tax strategy performance.

Run walk-forward tests with purged validation, compare to NIFTY 50/NIFTY 500 total-return indices,
and preserve every dataset and model version.

## Implementation plan

1. Validate Groww contracts in a sandbox; add contract tests and normalize broker identifiers.
2. License point-in-time market/fundamental/corporate-action data; implement raw immutable storage.
3. Build daily ingestion with exchange calendars, reconciliation, checksums, and stale-data alerts.
4. Calibrate scoring thresholds by market-cap bucket and sector using walk-forward validation.
5. Add Quality Growth, Momentum, Value, Sector Rotation, and Hybrid strategy definitions without
   reusing future index membership or report data.
6. Run 2010–present backtests, stress tests, bootstrap confidence intervals, and capacity analysis.
7. Shadow-run recommendations for at least 3–6 months and reconcile every signal and broker fill.
8. Add two-person approval, per-order notional limits, kill switch, and broker-side reconciliation
   before considering live execution.
9. Deploy with managed PostgreSQL, Redis, secrets, object storage, centralized logs, alerts,
   backups, and disaster-recovery exercises.
10. Review model drift, costs, constraints, and data vendors quarterly; never allow an LLM to
    directly place or size an order.

See [architecture](docs/ARCHITECTURE.md), [API](docs/API.md), and
[operations](docs/OPERATIONS.md).
