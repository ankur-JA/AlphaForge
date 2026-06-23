from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.stats import norm


@dataclass(frozen=True)
class PortfolioConstraints:
    max_stock_weight: float = 0.10
    max_sector_weight: float = 0.25
    max_var: float = 0.05
    target_volatility: float = 0.15


@dataclass(frozen=True)
class OptimizationResult:
    weights: dict[str, float]
    expected_return: float
    volatility: float
    var_95: float
    method: str
    success: bool
    message: str


def optimize_portfolio(
    returns: pd.DataFrame,
    expected_returns: pd.Series | None = None,
    sectors: dict[str, str] | None = None,
    method: str = "max_sharpe",
    constraints: PortfolioConstraints | None = None,
    risk_free_rate: float = 0.07,
) -> OptimizationResult:
    clean = returns.dropna(how="all").fillna(0)
    if clean.shape[0] < 60 or clean.shape[1] < 2:
        raise ValueError("Optimization requires at least 60 rows and 2 assets")
    limits = constraints or PortfolioConstraints()
    columns = list(clean.columns)
    covariance = clean.cov().to_numpy() * 252
    mu = (
        expected_returns.reindex(columns).fillna(0).to_numpy()
        if expected_returns is not None
        else clean.mean().to_numpy() * 252
    )
    n = len(columns)
    upper = min(limits.max_stock_weight, 1.0)
    if upper * n < 1 - 1e-9:
        raise ValueError(
            f"max_stock_weight={upper:.2%} requires at least {np.ceil(1 / upper):.0f} assets"
        )
    bounds = [(0.0, upper)] * n
    scipy_constraints: list[dict[str, Any]] = [{"type": "eq", "fun": lambda w: np.sum(w) - 1}]
    if sectors:
        for sector in sorted(set(sectors.values())):
            indexes = [i for i, symbol in enumerate(columns) if sectors.get(symbol) == sector]
            scipy_constraints.append(
                {
                    "type": "ineq",
                    "fun": lambda w, idx=indexes: limits.max_sector_weight - np.sum(w[idx]),
                }
            )

    def volatility(w: np.ndarray) -> float:
        return float(np.sqrt(max(w @ covariance @ w, 0)))

    def objective(w: np.ndarray) -> float:
        if method == "min_variance":
            return volatility(w)
        if method == "risk_parity":
            vol = volatility(w)
            marginal = covariance @ w / max(vol, 1e-12)
            contributions = w * marginal
            return float(np.sum((contributions - vol / n) ** 2))
        return -float((w @ mu - risk_free_rate) / max(volatility(w), 1e-12))

    result = minimize(
        objective,
        np.repeat(1 / n, n),
        method="SLSQP",
        bounds=bounds,
        constraints=scipy_constraints,
        options={"maxiter": 1000, "ftol": 1e-10},
    )
    weights = np.clip(result.x, 0, upper)
    weights /= weights.sum()
    weights = volatility_target(weights, covariance, limits.target_volatility)
    expected = float(weights @ mu)
    vol = volatility(weights)
    var95 = parametric_var(weights, clean, 0.95, 1)
    return OptimizationResult(
        dict(zip(columns, weights, strict=True)),
        expected,
        vol,
        var95,
        method,
        bool(result.success and var95 <= limits.max_var),
        str(result.message),
    )


def volatility_target(weights: np.ndarray, covariance: np.ndarray, target: float) -> np.ndarray:
    current = float(np.sqrt(max(weights @ covariance @ weights, 0)))
    if current <= target or current == 0:
        return weights
    # Remaining capital is implicitly cash.
    return weights * (target / current)


def fractional_kelly(
    expected_returns: pd.Series,
    covariance: pd.DataFrame,
    fraction: float = 0.25,
    cap: float = 0.10,
) -> pd.Series:
    raw = np.linalg.pinv(covariance.to_numpy()) @ expected_returns.to_numpy()
    weights = np.clip(raw * fraction, 0, cap)
    if weights.sum() > 1:
        weights /= weights.sum()
    return pd.Series(weights, index=expected_returns.index)


def parametric_var(
    weights: np.ndarray, returns: pd.DataFrame, confidence: float = 0.95, horizon_days: int = 1
) -> float:
    portfolio = returns.to_numpy() @ weights
    mean = float(np.mean(portfolio)) * horizon_days
    volatility = float(np.std(portfolio, ddof=1)) * np.sqrt(horizon_days)
    return float(max(0.0, -(mean + norm.ppf(1 - confidence) * volatility)))


def apply_drawdown_control(weights: dict[str, float], drawdown: float) -> dict[str, float]:
    if drawdown <= -0.20:
        multiplier = 0.35
    elif drawdown <= -0.15:
        multiplier = 0.50
    elif drawdown <= -0.10:
        multiplier = 0.75
    else:
        multiplier = 1.0
    return {symbol: weight * multiplier for symbol, weight in weights.items()}
