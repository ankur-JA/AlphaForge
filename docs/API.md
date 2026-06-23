# API

Interactive OpenAPI documentation is available at `/docs`.

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/v1/health` | Runtime mode and liveness |
| POST | `/api/v1/research/fundamentals` | Fundamental metrics and scores |
| POST | `/api/v1/research/composite-score` | Composite Alpha Score |
| POST | `/api/v1/portfolio/optimize` | Max-Sharpe, min-variance, or risk-parity weights |
| POST | `/api/v1/market/regime` | Benchmark regime classification |
| POST | `/api/v1/backtests/momentum` | Point-in-time momentum backtest |
| GET | `/metrics` | Prometheus exposition |

Persisted portfolio, ranking, order-preview, news, and dashboard routes should be added through
application services after the production Groww response contract and market-data license are
confirmed. Do not bind route handlers directly to broker JSON.

