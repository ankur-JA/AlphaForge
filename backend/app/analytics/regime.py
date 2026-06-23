from dataclasses import dataclass
from enum import StrEnum

import numpy as np
import pandas as pd


class MarketRegime(StrEnum):
    BULL = "BULL"
    BEAR = "BEAR"
    SIDEWAYS = "SIDEWAYS"
    HIGH_VOLATILITY = "HIGH_VOLATILITY"


@dataclass(frozen=True)
class RegimeResult:
    regime: MarketRegime
    confidence: float
    equity_multiplier: float
    evidence: dict[str, float]


def detect_regime(index_close: pd.Series) -> RegimeResult:
    if len(index_close) < 200:
        raise ValueError("At least 200 observations are required")
    returns = index_close.pct_change().dropna()
    price = float(index_close.iloc[-1])
    sma50 = float(index_close.rolling(50).mean().iloc[-1])
    sma200 = float(index_close.rolling(200).mean().iloc[-1])
    vol20 = float(returns.tail(20).std() * np.sqrt(252))
    vol252 = float(returns.tail(252).std() * np.sqrt(252))
    momentum63 = float(price / index_close.iloc[-64] - 1)

    if vol20 > max(0.25, 1.5 * vol252):
        regime, confidence, multiplier = MarketRegime.HIGH_VOLATILITY, 0.8, 0.60
    elif price > sma200 and sma50 > sma200 and momentum63 > 0:
        regime, confidence, multiplier = MarketRegime.BULL, 0.8, 1.00
    elif price < sma200 and sma50 < sma200 and momentum63 < 0:
        regime, confidence, multiplier = MarketRegime.BEAR, 0.8, 0.45
    else:
        regime, confidence, multiplier = MarketRegime.SIDEWAYS, 0.6, 0.75
    return RegimeResult(
        regime,
        confidence,
        multiplier,
        {
            "price": price,
            "sma_50": sma50,
            "sma_200": sma200,
            "vol_20": vol20,
            "vol_252": vol252,
            "momentum_63d": momentum63,
        },
    )
