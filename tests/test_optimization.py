import numpy as np
import pandas as pd
from app.analytics.optimization import PortfolioConstraints, optimize_portfolio


def test_optimizer_respects_stock_and_sector_caps() -> None:
    rng = np.random.default_rng(42)
    symbols = [f"S{i}" for i in range(12)]
    returns = pd.DataFrame(rng.normal(0.0005, 0.01, (300, 12)), columns=symbols)
    sectors = {symbol: f"sector-{i // 3}" for i, symbol in enumerate(symbols)}
    result = optimize_portfolio(
        returns,
        sectors=sectors,
        constraints=PortfolioConstraints(max_stock_weight=0.10, max_sector_weight=0.30),
    )
    assert max(result.weights.values()) <= 0.100001
    for sector in set(sectors.values()):
        assert sum(result.weights[s] for s in symbols if sectors[s] == sector) <= 0.300001
