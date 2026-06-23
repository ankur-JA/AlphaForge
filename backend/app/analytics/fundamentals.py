from dataclasses import dataclass
from typing import Any

import numpy as np


def _safe_div(a: float | None, b: float | None) -> float:
    if a is None or b is None or b == 0:
        return float("nan")
    return a / b


def cagr(current: float | None, previous: float | None, years: float = 1.0) -> float:
    if current is None or previous is None or current <= 0 or previous <= 0 or years <= 0:
        return float("nan")
    return float((current / previous) ** (1 / years) - 1)


@dataclass(frozen=True)
class FundamentalResult:
    metrics: dict[str, float]
    quality_score: float
    valuation_score: float


def calculate_fundamentals(
    latest: dict[str, Any], prior: dict[str, Any] | None = None
) -> FundamentalResult:
    prior = prior or {}
    equity = latest.get("shareholders_equity")
    capital_employed = latest.get("total_assets", 0) - latest.get("current_liabilities", 0)
    debt = latest.get("total_debt")
    net_income = latest.get("net_income")
    ebit = latest.get("ebit")
    eps = latest.get("eps")
    revenue = latest.get("revenue")
    fcf = latest.get("operating_cash_flow", 0) - latest.get("capital_expenditure", 0)
    pe = latest.get("pe_ratio")
    eps_growth = cagr(eps, prior.get("eps"))

    metrics = {
        "roe": _safe_div(net_income, equity),
        "roce": _safe_div(ebit, capital_employed),
        "debt_to_equity": _safe_div(debt, equity),
        "eps_growth": eps_growth,
        "revenue_growth": cagr(revenue, prior.get("revenue")),
        "profit_growth": cagr(net_income, prior.get("net_income")),
        "free_cash_flow": float(fcf),
        "free_cash_flow_growth": cagr(
            fcf,
            prior.get("operating_cash_flow", 0) - prior.get("capital_expenditure", 0),
        ),
        "peg_ratio": _safe_div(pe, eps_growth * 100 if eps_growth > 0 else None),
        "market_cap": float(latest.get("market_cap", float("nan"))),
        "promoter_holding": float(latest.get("promoter_holding", float("nan"))),
        "promoter_holding_change": float(latest.get("promoter_holding", 0))
        - float(prior.get("promoter_holding", latest.get("promoter_holding", 0))),
    }

    # Thresholds are interpretable Indian large/mid-cap priors, not learned coefficients.
    quality_components = [
        _linear(metrics["roe"], 0.08, 0.25),
        _linear(metrics["roce"], 0.10, 0.30),
        _linear(metrics["eps_growth"], 0.00, 0.25),
        _linear(metrics["revenue_growth"], 0.00, 0.20),
        _linear(metrics["profit_growth"], 0.00, 0.25),
        _linear(metrics["free_cash_flow_growth"], -0.10, 0.25),
        _linear(-metrics["debt_to_equity"], -1.5, 0.0),
        _linear(metrics["promoter_holding_change"], -0.03, 0.02),
    ]
    quality = float(np.nanmean(quality_components) * 100)
    valuation_components = [
        _linear(-float(pe or np.nan), -60, -12),
        _linear(-metrics["peg_ratio"], -3, -0.5),
        _linear(float(latest.get("earnings_yield", np.nan)), 0.015, 0.08),
        _linear(float(latest.get("fcf_yield", np.nan)), 0.00, 0.06),
    ]
    valuation = float(np.nanmean(valuation_components) * 100)
    return FundamentalResult(metrics, _finite_score(quality), _finite_score(valuation))


def _linear(value: float, low: float, high: float) -> float:
    if not np.isfinite(value):
        return float("nan")
    return float(np.clip((value - low) / (high - low), 0, 1))


def _finite_score(score: float) -> float:
    return float(np.clip(score if np.isfinite(score) else 50.0, 0, 100))
