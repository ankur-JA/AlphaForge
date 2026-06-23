from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class QualityCheck:
    name: str
    passed: bool
    details: str


def validate_price_bars(bars: pd.DataFrame) -> list[QualityCheck]:
    checks = [
        QualityCheck("non_empty", not bars.empty, f"rows={len(bars)}"),
        QualityCheck("unique_index", bars.index.is_unique, "timestamps must be unique"),
        QualityCheck(
            "sorted_index", bars.index.is_monotonic_increasing, "timestamps must be ascending"
        ),
        QualityCheck(
            "positive_prices",
            bool((bars[["open", "high", "low", "close"]] > 0).all().all()),
            "OHLC > 0",
        ),
        QualityCheck(
            "valid_ohlc",
            bool(
                (
                    (bars["high"] >= bars[["open", "close"]].max(axis=1))
                    & (bars["low"] <= bars[["open", "close"]].min(axis=1))
                ).all()
            ),
            "high/low envelope",
        ),
        QualityCheck("non_negative_volume", bool((bars["volume"] >= 0).all()), "volume >= 0"),
    ]
    return checks


def require_quality(checks: list[QualityCheck]) -> None:
    failed = [check for check in checks if not check.passed]
    if failed:
        raise ValueError("; ".join(f"{check.name}: {check.details}" for check in failed))
