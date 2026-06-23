from collections.abc import Callable
from dataclasses import dataclass

import numpy as np
import pandas as pd

SignalFunction = Callable[[pd.Timestamp, pd.DataFrame], pd.Series]


@dataclass(frozen=True)
class BacktestConfig:
    initial_cash: float = 100_000
    monthly_sip: float = 40_000
    transaction_cost_bps: float = 15
    slippage_bps: float = 10
    rebalance_frequency: str = "ME"
    max_stock_weight: float = 0.10


@dataclass(frozen=True)
class BacktestResult:
    equity_curve: pd.Series
    returns: pd.Series
    turnover: pd.Series
    metrics: dict[str, float]


class BacktestEngine:
    """Vectorized monthly backtester with lagged signals and explicit trading costs."""

    def __init__(self, prices: pd.DataFrame, config: BacktestConfig | None = None):
        self.prices = prices.sort_index().ffill()
        self.config = config or BacktestConfig()

    def run(self, signal_fn: SignalFunction, benchmark: pd.Series | None = None) -> BacktestResult:
        daily_returns = self.prices.pct_change().fillna(0)
        rebalance_dates = self.prices.resample(self.config.rebalance_frequency).last().index
        rebalance_dates = self.prices.index[
            self.prices.index.searchsorted(rebalance_dates, side="right") - 1
        ]
        weights = pd.DataFrame(0.0, index=self.prices.index, columns=self.prices.columns)
        turnover = pd.Series(0.0, index=self.prices.index)
        previous = pd.Series(0.0, index=self.prices.columns)

        for day in pd.Index(rebalance_dates).unique():
            history = self.prices.loc[:day]
            raw = signal_fn(day, history).reindex(self.prices.columns).fillna(0).clip(lower=0)
            target = raw / raw.sum() if raw.sum() else raw
            target = target.clip(upper=self.config.max_stock_weight)
            if target.sum() > 1:
                target /= target.sum()
            effective_day_idx = self.prices.index.searchsorted(day) + 1
            if effective_day_idx >= len(self.prices.index):
                continue
            effective_day = self.prices.index[effective_day_idx]
            weights.loc[effective_day] = target
            turnover.loc[effective_day] = float((target - previous).abs().sum())
            previous = target

        weights = weights.replace(0, np.nan).ffill().fillna(0)
        gross = (weights.shift().fillna(0) * daily_returns).sum(axis=1)
        costs = turnover * (self.config.transaction_cost_bps + self.config.slippage_bps) / 10_000
        net = gross - costs
        equity = pd.Series(index=self.prices.index, dtype=float)
        value = self.config.initial_cash
        previous_month: tuple[int, int] | None = None
        for day, ret in net.items():
            month = (day.year, day.month)
            if previous_month is not None and month != previous_month:
                value += self.config.monthly_sip
            value *= 1 + ret
            equity.loc[day] = value
            previous_month = month
        benchmark_returns = (
            benchmark.pct_change().reindex(net.index).fillna(0) if benchmark is not None else None
        )
        return BacktestResult(equity, net, turnover, performance_metrics(net, benchmark_returns))


def performance_metrics(
    returns: pd.Series, benchmark_returns: pd.Series | None = None, risk_free_rate: float = 0.07
) -> dict[str, float]:
    returns = returns.dropna()
    years = len(returns) / 252
    total = float((1 + returns).prod())
    cagr = total ** (1 / years) - 1 if years > 0 else 0.0
    volatility = float(returns.std() * np.sqrt(252))
    excess = cagr - risk_free_rate
    downside = float(returns.clip(upper=0).std() * np.sqrt(252))
    cumulative = (1 + returns).cumprod()
    drawdown = cumulative / cumulative.cummax() - 1
    metrics = {
        "cagr": cagr,
        "annual_volatility": volatility,
        "sharpe_ratio": excess / volatility if volatility else 0.0,
        "sortino_ratio": excess / downside if downside else 0.0,
        "max_drawdown": float(drawdown.min()),
        "win_rate": float((returns > 0).mean()),
    }
    if benchmark_returns is not None:
        aligned = pd.concat([returns, benchmark_returns], axis=1).dropna()
        covariance = aligned.cov().iloc[0, 1]
        benchmark_variance = aligned.iloc[:, 1].var()
        beta = float(covariance / benchmark_variance) if benchmark_variance else 0.0
        strategy_annual = float(aligned.iloc[:, 0].mean() * 252)
        benchmark_annual = float(aligned.iloc[:, 1].mean() * 252)
        metrics.update({"beta": beta, "alpha": strategy_annual - beta * benchmark_annual})
    return metrics
