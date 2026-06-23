from dataclasses import dataclass
from datetime import UTC, datetime

from app.analytics.scoring import recommendation


@dataclass(frozen=True)
class DailyRecommendation:
    symbol: str
    action: str
    score: float
    current_weight: float
    target_weight: float
    confidence: float
    rationale: str
    generated_at: datetime


def generate_recommendation(
    symbol: str,
    score: float,
    current_weight: float,
    target_weight: float,
    features: dict[str, float],
) -> DailyRecommendation:
    action = recommendation(score, current_weight, target_weight)
    evidence = [
        f"quality={features.get('quality', 50):.1f}",
        f"momentum={features.get('momentum', 50):.1f}",
        f"valuation={features.get('valuation', 50):.1f}",
        f"risk={features.get('risk', 50):.1f}",
    ]
    confidence = min(100.0, abs(score - 50) * 2)
    rationale = (
        f"{action}: composite alpha {score:.1f}; "
        f"weight {current_weight:.1%} → {target_weight:.1%}; "
        + ", ".join(evidence)
        + ". Subject to liquidity, tax, and portfolio risk checks."
    )
    return DailyRecommendation(
        symbol,
        action,
        score,
        current_weight,
        target_weight,
        confidence,
        rationale,
        datetime.now(UTC),
    )
