"""Daily adjusted-price research bars, shared by training, replay and the benchmark."""
from datetime import date
import hashlib

import numpy as np
import pandas as pd
import yfinance as yf

from app.data.data_matrix import normalize_ticker

COLUMNS = ["Open", "High", "Low", "Close", "Volume"]
PRICE_BASIS = "Yahoo auto_adjust OHLC (split/dividend adjusted); fractional adjusted shares"


def validate_bars(frame: pd.DataFrame) -> pd.DataFrame:
    if frame.empty or not set(COLUMNS).issubset(frame.columns):
        raise ValueError("Daily OHLCV history is unavailable")
    bars = frame.loc[:, COLUMNS].astype(float).copy()
    bars.index = pd.DatetimeIndex(bars.index).tz_localize(None).normalize()
    if bars.index.hasnans or bars.index.has_duplicates or not bars.index.is_monotonic_increasing:
        raise ValueError("Expected distinct, ordered daily sessions")
    prices = bars[COLUMNS[:4]]
    if not np.isfinite(bars.to_numpy()).all() or (prices <= 0).any().any() or (bars.Volume < 0).any():
        raise ValueError("Missing or invalid daily prices/volume; cannot simulate an opening fill")
    tolerance = 1e-10 * bars.Close
    if (bars.High + tolerance < prices.max(axis=1)).any() or (bars.Low - tolerance > prices.min(axis=1)).any():
        raise ValueError("OHLC prices are inconsistent")
    bars.index.name = "session"
    return bars


def snapshot_bytes(bars: pd.DataFrame) -> bytes:
    return bars.to_csv(date_format="%Y-%m-%d", float_format="%.17g", lineterminator="\n").encode()


def load_history(ticker: str, start: date, end: date) -> tuple[pd.DataFrame, dict]:
    first = pd.Timestamp(start) - pd.DateOffset(years=4, months=3)
    symbol = normalize_ticker(ticker)
    frame = yf.download(symbol, start=first.date(), end=end + pd.Timedelta(days=1),
                        auto_adjust=True, actions=False, progress=False, threads=False)
    if isinstance(frame.columns, pd.MultiIndex):
        frame = frame.xs(symbol, axis=1, level=-1) if symbol in frame.columns.get_level_values(-1) else pd.DataFrame()
    bars = validate_bars(frame)
    return bars, {"source": "yfinance", "ticker": symbol, "price_basis": PRICE_BASIS,
                  "sha256": hashlib.sha256(snapshot_bytes(bars)).hexdigest(),
                  "first_session": str(bars.index[0].date()), "last_session": str(bars.index[-1].date())}

