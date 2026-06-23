from collections.abc import Callable

import pandas as pd

StrategySignal = Callable[[pd.Timestamp, pd.DataFrame], pd.Series]


def momentum_signal(_: pd.Timestamp, prices: pd.DataFrame) -> pd.Series:
    if len(prices) < 252:
        return pd.Series(0.0, index=prices.columns)
    return (prices.iloc[-21] / prices.iloc[-252] - 1).rank(pct=True).where(lambda x: x >= 0.8, 0)


def quality_growth_signal(
    quality_scores: pd.DataFrame,
) -> StrategySignal:
    def signal(day: pd.Timestamp, prices: pd.DataFrame) -> pd.Series:
        del prices
        available = quality_scores.loc[:day]
        if available.empty:
            return pd.Series(dtype=float)
        scores = available.iloc[-1]
        return scores.rank(pct=True).where(lambda x: x >= 0.8, 0)

    return signal


def value_signal(valuation_scores: pd.DataFrame) -> StrategySignal:
    def signal(day: pd.Timestamp, prices: pd.DataFrame) -> pd.Series:
        del prices
        available = valuation_scores.loc[:day]
        if available.empty:
            return pd.Series(dtype=float)
        scores = available.iloc[-1]
        return scores.rank(pct=True).where(lambda x: x >= 0.8, 0)

    return signal


def sector_rotation_signal(
    sector_by_symbol: dict[str, str], top_sector_count: int = 3
) -> StrategySignal:
    def signal(_: pd.Timestamp, prices: pd.DataFrame) -> pd.Series:
        if len(prices) < 126:
            return pd.Series(0.0, index=prices.columns)
        momentum = prices.iloc[-1] / prices.iloc[-126] - 1
        frame = pd.DataFrame(
            {
                "momentum": momentum,
                "sector": [sector_by_symbol.get(symbol, "UNKNOWN") for symbol in momentum.index],
            }
        )
        sector_rank = frame.groupby("sector")["momentum"].median().nlargest(top_sector_count).index
        selected = frame["sector"].isin(sector_rank)
        return momentum.rank(pct=True).where(selected & (momentum > 0), 0)

    return signal


def hybrid_signal(scores: pd.DataFrame) -> StrategySignal:
    def signal(day: pd.Timestamp, prices: pd.DataFrame) -> pd.Series:
        del prices
        available = scores.loc[:day]
        if available.empty:
            return pd.Series(dtype=float)
        current = available.iloc[-1]
        return current.where(current >= 65, 0)

    return signal
