# Architecture

AlphaForge is a modular monorepo. It separates external data contracts from deterministic
research code and separates recommendations from broker mutations.

```text
Groww / NSE / news
       │
       ▼
Adapters ──► validation ──► PostgreSQL ◄── Redis cache
                               │
                 ┌─────────────┼─────────────┐
                 ▼             ▼             ▼
          fundamentals     technicals    news/event
                 └─────────────┬─────────────┘
                               ▼
                    versioned alpha scores
                               │
                regime + risk + optimizer
                               │
                     recommendation ledger
                               │
                    FastAPI ──► React
                               │
                  reviewed execution gate
                               ▼
                             Groww
```

## Design constraints

- Every signal must be reproducible from point-in-time inputs and a model version.
- Corporate-action-adjusted prices are required for research and backtests.
- Fundamental data must retain report date and availability date to prevent look-ahead bias.
- Live order placement is disabled by default and protected by an explicit environment flag.
- LLM output is an untrusted feature. It cannot bypass sizing, liquidity, VaR, sector, or stock caps.
- Missing data lowers confidence; it is never silently interpreted as a favorable value.

## Services at scale

The initial deployment is a modular monolith. When load warrants it, split ingestion, research,
backtesting, and reporting into workers behind a durable queue. PostgreSQL remains the system of
record; Redis is disposable. Store raw vendor payloads in object storage before normalization.

