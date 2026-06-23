import pandas as pd
from app.analytics.risk import monitor_risk


def test_risk_monitor_detects_constraint_breaches() -> None:
    alerts = monitor_risk(
        {"A": 0.12, "B": 0.20},
        {"A": "BANK", "B": "BANK"},
        pd.DataFrame({"A": [100, 80], "B": [100, 101]}),
        {"A": 100, "B": 100},
        portfolio_var=0.06,
        portfolio_drawdown=-0.12,
    )
    rules = {alert.rule for alert in alerts}
    assert {"stock_weight", "sector_weight", "stop_loss", "portfolio_var", "drawdown"} <= rules
