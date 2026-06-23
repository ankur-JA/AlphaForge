import pytest
from app.analytics.fundamentals import calculate_fundamentals


def test_calculates_quality_and_growth() -> None:
    result = calculate_fundamentals(
        {
            "shareholders_equity": 1000,
            "total_assets": 2000,
            "current_liabilities": 400,
            "total_debt": 200,
            "net_income": 200,
            "ebit": 300,
            "eps": 20,
            "revenue": 1800,
            "operating_cash_flow": 300,
            "capital_expenditure": 100,
            "pe_ratio": 25,
            "market_cap": 25000,
            "promoter_holding": 0.55,
            "earnings_yield": 0.04,
            "fcf_yield": 0.03,
        },
        {
            "net_income": 160,
            "eps": 16,
            "revenue": 1500,
            "operating_cash_flow": 240,
            "capital_expenditure": 80,
            "promoter_holding": 0.54,
        },
    )
    assert result.metrics["roe"] == pytest.approx(0.2)
    assert result.metrics["revenue_growth"] == pytest.approx(0.2)
    assert 0 <= result.quality_score <= 100
    assert 0 <= result.valuation_score <= 100
