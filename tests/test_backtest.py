import numpy as np
import pandas as pd
from app.backtest.engine import BacktestEngine
from app.backtest.strategies import momentum_signal


def test_backtest_lags_signals_and_returns_metrics() -> None:
    dates = pd.bdate_range("2018-01-01", periods=800)
    base = np.linspace(100, 180, 800)
    prices = pd.DataFrame({f"S{i}": base * (1 + i / 100) for i in range(12)}, index=dates)
    result = BacktestEngine(prices).run(momentum_signal)
    assert result.equity_curve.iloc[-1] > 0
    assert "cagr" in result.metrics
    assert result.turnover.index.equals(prices.index)
