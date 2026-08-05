import yfinance as yf
import pandas as pd
import ta
from ta.momentum import RSIIndicator
from ta.trend import SMAIndicator
from ta.volatility import AverageTrueRange, BollingerBands
import numpy as np
from typing import TypedDict

class IndicatorsPayload(TypedDict):
    rsi: float
    sma_10: float
    sma_30: float

class MarketStepPayload(TypedDict):
    step_index: int
    total_steps: int
    progress_pct: float
    timestamp: str
    open: float
    high: float
    low: float
    close: float
    volume: int
    indicators: IndicatorsPayload

def normalize_ticker(ticker: str) -> str:
    t = ticker.strip().upper()

    if t.isdigit() and "." not in t:
        return f"{t}.HK"
    return t

def build_market_data_matrix(ticker: str, start_date: str, end_date: str) -> pd.DataFrame:

    df = yf.download(ticker, start = start_date, end = end_date)

    if (df.empty):
        raise ValueError(f"No data returned for ticket {ticker}. Please re-check the ticker, start date, and end date")

    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)

    df.ffill(inplace=True)

    closeSeries = df["Close"].squeeze()
    highSeries = df["High"].squeeze()
    lowSeries = df["Low"].squeeze()

    df["RSI"] = RSIIndicator(close = closeSeries, window=14).rsi()

    df["SMA_10"] = SMAIndicator(close = closeSeries, window = 10).sma_indicator()
    df["SMA_30"] = SMAIndicator(close = closeSeries, window = 30).sma_indicator()

    bb = BollingerBands(close = closeSeries, window = 20, window_dev = 2)
    df["BBL"] = bb.bollinger_lband()
    df["BBM"] = bb.bollinger_mavg()
    df["BBU"] = bb.bollinger_hband()

    df["ATR"] = AverageTrueRange(high = highSeries, low = lowSeries, close = closeSeries, window = 14).average_true_range()

    df.dropna(inplace=True)

    return df

def get_single_market_step(df: pd.DataFrame, stepIndex: int) -> MarketStepPayload:

    totalSteps = len(df)
    row = df.iloc[stepIndex]

    progressPCT = round(((stepIndex + 1) / totalSteps) * 100, 2)

    return {
        "step_index": stepIndex,
        "total_steps": totalSteps,
        "progress_pct": progressPCT,
        "timestamp": row.name.strftime("%Y-%m-%d"),
        "open": float(row["Open"]),
        "high": float(row["High"]),
        "low": float(row["Low"]),
        "close": float(row["Close"]),
        "volume": int(row["Volume"]),
        "indicators": {
            "rsi": round(float(row["RSI"]), 2),
            "sma_10": round(float(row["SMA_10"]), 2),
            "sma_30": round(float(row["SMA_30"]), 2),
        }
  }

# Simulation
if __name__ == "__main__":
    test_ticker = "0700.HK"
    data_matrix = build_market_data_matrix(
        test_ticker, start_date="2025-01-01", end_date="2026-01-01"
    )

    print(data_matrix[["Close", "RSI", "SMA_10"]].head())

    sample_payload = get_single_market_step(data_matrix, stepIndex=0)
    print(sample_payload)

    
    