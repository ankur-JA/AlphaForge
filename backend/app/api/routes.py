from datetime import UTC, datetime
from typing import Any

import pandas as pd
from fastapi import APIRouter, HTTPException

from app.analytics.fundamentals import calculate_fundamentals
from app.analytics.optimization import PortfolioConstraints, optimize_portfolio
from app.analytics.regime import detect_regime
from app.analytics.scoring import composite_alpha
from app.backtest.engine import BacktestConfig, BacktestEngine
from app.backtest.strategies import momentum_signal
from app.config import get_settings

from .schemas import (
    FundamentalRequest,
    HealthResponse,
    OptimizationRequest,
    PriceSeriesRequest,
    ScoreRequest,
)

router = APIRouter(prefix="/api/v1")


@router.get("/health", response_model=HealthResponse, tags=["operations"])
async def health() -> HealthResponse:
    settings = get_settings()
    return HealthResponse(
        status="ok",
        environment=settings.app_env,
        live_trading_enabled=settings.groww_enable_live_trading,
    )


@router.post("/research/fundamentals", tags=["research"])
async def fundamentals(payload: FundamentalRequest) -> dict[str, Any]:
    result = calculate_fundamentals(payload.latest, payload.prior)
    return {
        "metrics": result.metrics,
        "quality_score": result.quality_score,
        "valuation_score": result.valuation_score,
        "as_of": datetime.now(UTC),
    }


@router.post("/research/composite-score", tags=["research"])
async def score(payload: ScoreRequest) -> dict[str, float]:
    return {"composite_alpha_score": composite_alpha(**payload.model_dump())}


@router.post("/portfolio/optimize", tags=["portfolio"])
async def optimize(payload: OptimizationRequest) -> dict[str, Any]:
    settings = get_settings()
    try:
        returns = pd.DataFrame(payload.returns)
        expected = pd.Series(payload.expected_returns) if payload.expected_returns else None
        result = optimize_portfolio(
            returns,
            expected,
            payload.sectors,
            payload.method,
            PortfolioConstraints(
                settings.max_stock_weight,
                settings.max_sector_weight,
                settings.max_portfolio_var,
                settings.target_annual_volatility,
            ),
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return result.__dict__


@router.post("/market/regime", tags=["market"])
async def regime(payload: PriceSeriesRequest) -> dict[str, Any]:
    if len(payload.prices) != 1:
        raise HTTPException(status_code=422, detail="Provide one benchmark index price series")
    series = pd.Series(next(iter(payload.prices.values())), index=pd.to_datetime(payload.dates))
    try:
        result = detect_regime(series)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {
        "regime": result.regime,
        "confidence": result.confidence,
        "equity_multiplier": result.equity_multiplier,
        "evidence": result.evidence,
    }


@router.post("/backtests/momentum", tags=["backtesting"])
async def backtest_momentum(payload: PriceSeriesRequest) -> dict[str, Any]:
    frame = pd.DataFrame(payload.prices, index=pd.to_datetime(payload.dates))
    try:
        result = BacktestEngine(frame, BacktestConfig(monthly_sip=payload.monthly_sip)).run(
            momentum_signal
        )
    except (ValueError, IndexError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {
        "metrics": result.metrics,
        "final_value": float(result.equity_curve.iloc[-1]),
        "equity_curve": {date.isoformat(): value for date, value in result.equity_curve.items()},
    }
