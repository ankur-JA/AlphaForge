from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class TechnicalResult:
    features: dict[str, float]
    momentum_score: float
    risk_score: float


def calculate_technicals(
    bars: pd.DataFrame, benchmark_close: pd.Series | None = None
) -> TechnicalResult:
    required = {"high", "low", "close", "volume"}
    missing = required - set(bars.columns)
    if missing:
        raise ValueError(f"Missing price columns: {sorted(missing)}")
    if len(bars) < 200:
        raise ValueError("At least 200 bars are required")

    close = bars["close"].astype(float)
    high = bars["high"].astype(float)
    low = bars["low"].astype(float)
    volume = bars["volume"].astype(float)
    sma50 = close.rolling(50).mean()
    sma200 = close.rolling(200).mean()
    ema20 = close.ewm(span=20, adjust=False).mean()
    rsi14 = _rsi(close, 14)
    ema12 = close.ewm(span=12, adjust=False).mean()
    ema26 = close.ewm(span=26, adjust=False).mean()
    macd = ema12 - ema26
    macd_signal = macd.ewm(span=9, adjust=False).mean()
    atr14 = _atr(high, low, close, 14)
    adx14 = _adx(high, low, close, 14)
    rel_strength = _relative_strength(close, benchmark_close)
    price = close.iloc[-1]
    annual_vol = close.pct_change().tail(63).std() * np.sqrt(252)
    downside_vol = close.pct_change().tail(63).clip(upper=0).std() * np.sqrt(252)
    volume_ratio = volume.iloc[-20:].mean() / max(volume.iloc[-60:].mean(), 1)

    features = {
        "close": price,
        "sma_50": sma50.iloc[-1],
        "sma_200": sma200.iloc[-1],
        "ema_20": ema20.iloc[-1],
        "rsi_14": rsi14.iloc[-1],
        "macd": macd.iloc[-1],
        "macd_signal": macd_signal.iloc[-1],
        "atr_14": atr14.iloc[-1],
        "atr_pct": atr14.iloc[-1] / price,
        "adx_14": adx14.iloc[-1],
        "volume_ratio": volume_ratio,
        "relative_strength_63d": rel_strength,
        "return_21d": price / close.iloc[-22] - 1,
        "return_63d": price / close.iloc[-64] - 1,
        "return_126d": price / close.iloc[-127] - 1,
        "annual_volatility": annual_vol,
        "downside_volatility": downside_vol,
    }
    momentum_components = [
        _binary(price > sma50.iloc[-1]),
        _binary(sma50.iloc[-1] > sma200.iloc[-1]),
        _scale(features["return_21d"], -0.10, 0.15),
        _scale(features["return_63d"], -0.15, 0.30),
        _scale(features["return_126d"], -0.20, 0.50),
        _scale(rel_strength, -0.15, 0.25),
        _scale(adx14.iloc[-1], 10, 35),
        _scale(volume_ratio, 0.6, 1.8),
        _scale(-abs(rsi14.iloc[-1] - 60), -40, 0),
        _binary(macd.iloc[-1] > macd_signal.iloc[-1]),
    ]
    risk_components = [
        _scale(-annual_vol, -0.60, -0.12),
        _scale(-features["atr_pct"], -0.08, -0.01),
        _scale(-downside_vol, -0.45, -0.08),
    ]
    return TechnicalResult(
        features={key: float(value) for key, value in features.items()},
        momentum_score=float(np.nanmean(momentum_components) * 100),
        risk_score=float(np.nanmean(risk_components) * 100),
    )


def volume_profile(bars: pd.DataFrame, bins: int = 20) -> list[dict[str, float]]:
    typical = (bars["high"] + bars["low"] + bars["close"]) / 3
    categories = pd.cut(typical, bins=bins)
    profile = bars.assign(bucket=categories).groupby("bucket", observed=True)["volume"].sum()
    return [
        {"price": float(interval.mid), "volume": float(value)}
        for interval, value in profile.items()
    ]


def _rsi(close: pd.Series, period: int) -> pd.Series:
    delta = close.diff()
    gain = delta.clip(lower=0).ewm(alpha=1 / period, adjust=False).mean()
    loss = -delta.clip(upper=0).ewm(alpha=1 / period, adjust=False).mean()
    return 100 - (100 / (1 + gain / loss.replace(0, np.nan)))


def _atr(high: pd.Series, low: pd.Series, close: pd.Series, period: int) -> pd.Series:
    true_range = pd.concat(
        [high - low, (high - close.shift()).abs(), (low - close.shift()).abs()], axis=1
    ).max(axis=1)
    return true_range.ewm(alpha=1 / period, adjust=False).mean()


def _adx(high: pd.Series, low: pd.Series, close: pd.Series, period: int) -> pd.Series:
    up = high.diff()
    down = -low.diff()
    plus_dm = up.where((up > down) & (up > 0), 0.0)
    minus_dm = down.where((down > up) & (down > 0), 0.0)
    atr = _atr(high, low, close, period)
    plus_di = 100 * plus_dm.ewm(alpha=1 / period, adjust=False).mean() / atr
    minus_di = 100 * minus_dm.ewm(alpha=1 / period, adjust=False).mean() / atr
    dx = 100 * (plus_di - minus_di).abs() / (plus_di + minus_di).replace(0, np.nan)
    return dx.ewm(alpha=1 / period, adjust=False).mean()


def _relative_strength(close: pd.Series, benchmark: pd.Series | None) -> float:
    stock_return = close.iloc[-1] / close.iloc[-64] - 1
    if benchmark is None or len(benchmark.dropna()) < 64:
        return float(stock_return)
    benchmark = benchmark.dropna()
    return float(stock_return - (benchmark.iloc[-1] / benchmark.iloc[-64] - 1))


def _binary(condition: bool | np.bool_) -> float:
    return 1.0 if condition else 0.0


def _scale(value: float, low: float, high: float) -> float:
    return float(np.clip((value - low) / (high - low), 0, 1))
