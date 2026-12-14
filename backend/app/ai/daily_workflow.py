"""Point-in-time features and expanding-window LSTM forecasts for one instrument."""
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from ta.momentum import RSIIndicator
from torch.utils.data import DataLoader, TensorDataset

from app.ai.lstm_model import LOOKBACK, PriceLSTM
from app.data.evaluation_bars import validate_bars

FEATURE_SCHEMA = "daily-close-v1"
QUANT = ["return_1", "return_5", "range_fraction", "relative_volume", "rsi_fraction",
         "sma10_distance", "sma30_distance", "volatility_20", "trend"]
FEATURES = [*QUANT, "forecast"]
UNITS = {"returns_distances_range_and_forecast": "decimal fraction", "volatility_20": "daily return std",
         "relative_volume": "ratio to trailing 20-session mean", "rsi_fraction": "RSI / 100",
         "trend": "sign of SMA10 minus SMA30"}


def quantitative_features(bars: pd.DataFrame) -> pd.DataFrame:
    close = bars.Close
    daily = close.pct_change(fill_method=None)
    fast, slow = close.rolling(10).mean(), close.rolling(30).mean()
    volume_mean = bars.Volume.rolling(20).mean()
    return pd.DataFrame({
        "return_1": daily, "return_5": close.pct_change(5, fill_method=None),
        "range_fraction": (bars.High - bars.Low) / close,
        "relative_volume": bars.Volume / volume_mean.replace(0, np.nan),
        "rsi_fraction": RSIIndicator(close, window=14).rsi() / 100,
        "sma10_distance": close / fast - 1, "sma30_distance": close / slow - 1,
        "volatility_20": daily.rolling(20).std(), "trend": np.sign(fast - slow),
    })


def research_signal() -> dict:
    """There is no point-in-time news archive for this evaluation."""
    return {"news_status": "unavailable", "sentiment_score": None}


def forecast_labels(bars: pd.DataFrame) -> pd.Series:
    return bars.Open.shift(-2) / bars.Open.shift(-1) - 1


def daily_records(ticker: str, bars: pd.DataFrame, start: pd.Timestamp, end: pd.Timestamp,
                  directory: Path, progress, seed: int = 17) -> pd.DataFrame:
    """A fit at the last close before each block predicts that close's next-open order."""
    bars = validate_bars(bars)
    quant = quantitative_features(bars)
    index = bars.index
    first = start - pd.DateOffset(years=4)
    if index[0] > first or quant.loc[:first].dropna().shape[0] < LOOKBACK:
        raise ValueError("Need four preceding years and indicator/LSTM warm-up")
    if index[-1] < end - pd.Timedelta(days=7) or not len(bars.loc[start:end]):
        raise ValueError("Missing holdout coverage")
    boundaries = [start - pd.DateOffset(months=m) for m in range(42, -1, -6)]
    cuts = [int(index.searchsorted(boundary)) - 1 for boundary in boundaries]
    if any(c < LOOKBACK for c in cuts) or len(set(cuts)) != len(cuts):
        raise ValueError("Incomplete forecast blocks")
    x = quant[QUANT].to_numpy(np.float32)
    windows = np.lib.stride_tricks.sliding_window_view(x, LOOKBACK, axis=0).transpose(0, 2, 1)
    y = forecast_labels(bars).to_numpy(np.float32)
    positions = np.arange(LOOKBACK - 1, len(index))
    records = quant.copy()
    records["forecast"] = np.nan
    records["fit_cutoff"] = ""
    for block, (cut, stop) in enumerate(zip(cuts, [*cuts[1:], len(index)])):
        cutoff = index[cut].date().isoformat()
        progress(f"Training {ticker} forecast through {cutoff}")
        # At close i, the latest known target is for close i-2.
        eligible = (positions >= index.searchsorted(first)) & (positions + 2 <= cut)
        train_x = windows[eligible]
        train_y = y[positions[eligible]]
        pred_x = windows[cut - LOOKBACK + 1:stop - LOOKBACK + 1]
        if len(train_y) < 30 or not np.isfinite(train_x).all() or not np.isfinite(pred_x).all():
            raise ValueError(f"Insufficient complete feature windows through {cutoff}")
        mean = train_x.mean(axis=(0, 1))
        scale = train_x.std(axis=(0, 1)).clip(1e-6)
        target_mean, target_scale = float(train_y.mean()), max(float(train_y.std()), 1e-6)
        torch.manual_seed(seed)
        model = PriceLSTM(input_size=len(QUANT))
        optimizer = torch.optim.Adam(model.parameters(), lr=0.002)
        dataset = TensorDataset(torch.from_numpy((train_x - mean) / scale),
                                torch.from_numpy((train_y - target_mean) / target_scale))
        batches = DataLoader(dataset, batch_size=64, shuffle=True,
                             generator=torch.Generator().manual_seed(seed))
        model.train()
        for _ in range(8):
            for features, target in batches:
                optimizer.zero_grad()
                loss = torch.nn.functional.smooth_l1_loss(model(features).squeeze(-1), target)
                loss.backward()
                optimizer.step()
        model.eval()
        with torch.no_grad():
            prediction = model(torch.from_numpy((pred_x - mean) / scale)).flatten().numpy()
        records.loc[index[cut:stop], "forecast"] = prediction * target_scale + target_mean
        records.loc[index[cut:stop], "fit_cutoff"] = cutoff
        if block == len(cuts) - 1:
            torch.save({"model": model.state_dict(), "mean": torch.tensor(mean),
                        "scale": torch.tensor(scale), "target_mean": target_mean,
                        "target_scale": target_scale, "features": QUANT, "schema": FEATURE_SCHEMA,
                        "ticker": ticker, "fit_cutoff": cutoff}, directory / "forecaster.pt")
    result = records.iloc[cuts[0]:].join(bars[["Open", "Close"]])
    result["as_of"] = result.index.strftime("%Y-%m-%d")
    result["ticker"] = ticker
    result["schema"] = FEATURE_SCHEMA
    for field, value in research_signal().items():
        result[field] = value
    return result

