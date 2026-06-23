from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class RiskAlert:
    severity: str
    rule: str
    symbol: str | None
    observed: float
    limit: float
    action: str


def monitor_risk(
    weights: dict[str, float],
    sectors: dict[str, str],
    prices: pd.DataFrame,
    entry_prices: dict[str, float],
    portfolio_var: float,
    portfolio_drawdown: float,
    max_stock_weight: float = 0.10,
    max_sector_weight: float = 0.25,
    max_var: float = 0.05,
    stop_loss: float = -0.15,
) -> list[RiskAlert]:
    alerts: list[RiskAlert] = []
    for symbol, weight in weights.items():
        if weight > max_stock_weight:
            alerts.append(
                RiskAlert("critical", "stock_weight", symbol, weight, max_stock_weight, "REDUCE")
            )
        if symbol in prices.columns and symbol in entry_prices:
            pnl = float(prices[symbol].iloc[-1] / entry_prices[symbol] - 1)
            if pnl <= stop_loss:
                alerts.append(RiskAlert("warning", "stop_loss", symbol, pnl, stop_loss, "REVIEW"))

    sector_weights: dict[str, float] = {}
    for symbol, weight in weights.items():
        sector = sectors.get(symbol, "UNKNOWN")
        sector_weights[sector] = sector_weights.get(sector, 0.0) + weight
    for sector, weight in sector_weights.items():
        if weight > max_sector_weight:
            alerts.append(
                RiskAlert("critical", "sector_weight", sector, weight, max_sector_weight, "REDUCE")
            )
    if portfolio_var > max_var:
        alerts.append(
            RiskAlert("critical", "portfolio_var", None, portfolio_var, max_var, "DE_RISK")
        )
    if portfolio_drawdown <= -0.10:
        alerts.append(
            RiskAlert(
                "critical" if portfolio_drawdown <= -0.20 else "warning",
                "drawdown",
                None,
                portfolio_drawdown,
                -0.10,
                "DE_RISK",
            )
        )
    return alerts
