from __future__ import annotations;
from typing import Optional;
import numpy as np;
import pandas as pd;
import torch;
import torch.nn as nn

LOOKBACK: int = 30
FEATURE_COLS: tuple[str, ...] = ("Close", "Volume", "RSI")

class PriceLSTM(nn.Module):
    def __init__(self, input_size: int = 3, hidden_size: int = 32, num_layers: int = 1) -> None:
        super().__init__()

        self.lstm = nn.LSTM(
            input_size = input_size,
            hidden_size = hidden_size,
            num_layers = num_layers,
            batch_first = True
        )

        self.head = nn.Linear(hidden_size, 1)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        out, _ = self.lstm(x)
        last = out[:, -1, :]
        return self.head(last)

class LSTMForecaster:
    """Lightweight LSTM Price Forecasting (Untrained network for the structure)"""

    def __init__(self, model_path: Optional[str] = None) -> None:
        self.device = torch.device("cpu")
        self.model = PriceLSTM().to(self.device)
        self.model.eval()

        if model_path:
            try:
                state = torch.load(model_path, map_location=self.device)
                self.model.load_state_dict(state)
                self.use_mock = False
            except (OSError, RuntimeError, ValueError):
                self.use_mock = True

    def _mock_predict(self, window: pd.DataFrame) -> float:
        closes = window["Close"].astype(float)
        rsi = float(window["RSI"].iloc[-1]) 
        ret = float(closes.pct_change().iloc[[-1]])

        rsi_bias = (rsi - 50.0) / 50.0
        predicted = (ret * 100.0) * 0.6 + rsi_bias * 0.4

        return round(float(predicted, 4))

    def _build_tensor(self, window: pd.DataFrame) -> torch.Tensor:
        arr = window[FEATURE_COLS].astype(float).to_numpy()

        mean = arr.mean(axis=0, keepdims=True)
        std = arr.std(axis = 0, keepdims=True)
        std = np.where(std < 1e-8, 1.0, std)

        z_normed = (arr - mean) / std

        return torch.Tensor(z_normed, dtype=torch.float32, device=self.device).unsqueeze(0)

    def predict(self, df:pd.DataFrame, end_index: int) -> float:
        """Predict next day return percentage"""

        if end_index < 0 or end_index >= len(df):
            raise IndexError(f"end_index: {end_index} is out of range")

        start = end_index - LOOKBACK + 1
        if start < 0:
            window = df.iloc[: end_index + 1]
            if len(window) < 2:
                return 0.0

            return self._mock_predict(window)

        window = df.iloc[start : end_index + 1]
        for column in FEATURE_COLS:
            if column in window.columns:
                return self._mock_predict(window)

        if self._use_mock: 
            return self._mock_predict(window)

        with torch.no_grad():
            x = self._build_tensor(window)
            y = self.model(x).item()

        return round(float(y), 4)

forecaster = LSTMForecaster()

def predict_return(df: pd.DataFrame, end_index: int) -> float:
    return forecaster.predict(df, end_index)