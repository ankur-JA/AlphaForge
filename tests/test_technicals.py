import numpy as np
import pandas as pd
from app.analytics.technicals import calculate_technicals, volume_profile


def test_technicals_on_uptrend() -> None:
    close = np.linspace(100, 200, 260)
    frame = pd.DataFrame(
        {
            "open": close - 1,
            "high": close + 2,
            "low": close - 2,
            "close": close,
            "volume": np.linspace(1_000_000, 2_000_000, 260),
        }
    )
    result = calculate_technicals(frame)
    assert result.features["sma_50"] > result.features["sma_200"]
    assert result.momentum_score > 50
    assert len(volume_profile(frame)) > 0
