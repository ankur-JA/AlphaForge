from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, Field, model_validator


class HealthResponse(BaseModel):
    status: str
    environment: str
    live_trading_enabled: bool


class FundamentalRequest(BaseModel):
    latest: dict[str, float]
    prior: dict[str, float] = Field(default_factory=dict)


class ScoreRequest(BaseModel):
    quality: float = Field(ge=0, le=100)
    momentum: float = Field(ge=0, le=100)
    valuation: float = Field(ge=0, le=100)
    sector_rotation: float = Field(ge=0, le=100)
    risk: float = Field(ge=0, le=100)
    news: float = Field(default=50, ge=0, le=100)


class OptimizationRequest(BaseModel):
    returns: dict[str, list[float]]
    expected_returns: dict[str, float] | None = None
    sectors: dict[str, str] | None = None
    method: str = Field(default="max_sharpe", pattern="^(max_sharpe|min_variance|risk_parity)$")

    @model_validator(mode="after")
    def aligned_returns(self) -> "OptimizationRequest":
        lengths = {len(values) for values in self.returns.values()}
        if len(lengths) > 1:
            raise ValueError("All return series must have equal length")
        return self


class PriceSeriesRequest(BaseModel):
    dates: list[date]
    prices: dict[str, list[float]]
    monthly_sip: float = Field(default=40_000, gt=0)


class RecommendationResponse(BaseModel):
    symbol: str
    action: str
    score: float
    current_weight: float
    target_weight: float
    rationale: str
    generated_at: datetime
    disclaimer: str = "Research output, not personalized financial advice."


class DashboardSummary(BaseModel):
    portfolio_value: float
    invested_value: float
    cash: float
    cagr: float | None
    xirr: float | None
    sharpe_ratio: float | None
    sortino_ratio: float | None
    max_drawdown: float | None
    sector_allocation: dict[str, float]
    top_opportunities: list[dict[str, Any]]
