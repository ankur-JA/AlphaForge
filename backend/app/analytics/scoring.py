from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class ScoreWeights:
    quality: float = 0.30
    momentum: float = 0.25
    valuation: float = 0.15
    sector_rotation: float = 0.10
    risk: float = 0.15
    news: float = 0.05

    def __post_init__(self) -> None:
        if not np.isclose(sum(self.__dict__.values()), 1.0):
            raise ValueError("Score weights must sum to 1")


def composite_alpha(
    quality: float,
    momentum: float,
    valuation: float,
    sector_rotation: float,
    risk: float,
    news: float = 50,
    weights: ScoreWeights | None = None,
) -> float:
    weights = weights or ScoreWeights()
    values = np.clip([quality, momentum, valuation, sector_rotation, risk, news], 0, 100)
    coefficients = np.array(list(weights.__dict__.values()))
    return float(np.dot(values, coefficients))


def recommendation(score: float, current_weight: float, target_weight: float) -> str:
    delta = target_weight - current_weight
    if score >= 65 and delta > 0.005:
        return "BUY"
    if score < 40 or delta < -0.01:
        return "SELL"
    return "HOLD"
