from __future__ import annotations
from typing import Any, Optional, SupportsFloat
import gymnasium as gym
import numpy as np
from gymnasium import spaces

try:
    from stable_baselines3 import PPO
except ImportError:
    PPO = None

class TradingEnv(gym.Env[np.ndarray, int]):
    HK_COMMISSION_RATE: float = 0.0025
    HK_STAMP_DUTY_RATE: float = 0.0013 
    HK_TRADING_FEE: float = 0.00005
    HK_TRADING_TARIFF: float = 0.00002

    MAX_DRAWDOWN_PENALTY_THRESHOLD: float = 0.15
    BUY_EQUITY_FRACTION: float = 0.10

    HK_TOTAL_BUY_COST: float = HK_COMMISSION_RATE + HK_STAMP_DUTY_RATE + HK_TRADING_FEE + HK_TRADING_TARIFF
    HK_TOTAL_SELL_COST: float = HK_COMMISSION_RATE + HK_STAMP_DUTY_RATE + HK_TRADING_FEE + HK_TRADING_TARIFF


    metadata = {"render_modes": []}

    def __init__(self, closes: np.ndarray, features: np.ndarray, initial_cash: float = 10_000.0) -> None:
        super().__init__()
        assert len(closes) == len(features)

        self.closes = closes.astype(np.float64)
        self.features = features.astype(np.float64)
        self.initial_cash = float(initial_cash)
        self.n_steps = len(closes)

        self.action_space = spaces.Discrete(3)
        self.observation_space = spaces.Box(
            low=-np.inf, high=np.inf, shape=(8,), dtype=np.float32
        )

        self._step_idx: int = 0
        self.cash: float = self.initial_cash
        self.position: float = 0.0
        self.peak_value: float = self.initial_cash

    def _portfolio_value(self, price: float) -> float:
        return self.cash + self.position * price

    def _get_obs(self) -> np.ndarray:
        price = float(self.closes[self._step_idx])
        rsi, sma10, sma30, pred, sent = self.features[self._step_idx]

        obs = np.array([self.cash, self.position, price, rsi, sma10, sma30, pred, sent], dtype=np.float32)
        return obs

    def reset(self, *, seed: Optional[int] = None, options: Optional[dict[str,Any]] = None) -> tuple[np.ndarray, dict[str, Any]]:
        super().reset(seed=seed)
        self._step_idx = 0
        self.cash = self.initial_cash
        self.position = 0.0
        self.peak_value = self.initial_cash
        return self._get_obs(), {}

    def _calculate_HK_cost(self, trade_value: float, is_buy: bool) -> float:
        rate = self.BU

    def step(self, action: int) -> tuple[np.ndarray, SupportsFloat, bool, bool, dict[str, Any]]:
        price = float(self.closes[self._step_idx])
        prev_value = self._portfolio_value(price)
        commission = 0.0
        executed = "HOLD"
        shares_delta = 0.0

        #Buy (10% of eq)
        if action == 1:
            budget = prev_value * self.BUY_EQUITY_FRACTION

            if budget > 0 and price > 0:
                shares = budget / price
                cost = shares * price
                fee = cost * self.HK_TOTAL_BUY_COST

                total = cost + fee

                if total <= self.cash:
                    self.cash -= total
                    self.position += shares
                    commission = fee
                    shares_delta = shares
                    executed = "BUY"

        #Sell All Shares
        elif action == 2 and self.position > 0:
            proceeds = self.position * price
            fee = proceeds * self.HK_TOTAL_SELL_COST
            self.cash += proceeds - fee
            shares_delta = -self.position
            self.position = 0.0
            commission = fee
            executed = "SELL"

        new_value = self._portfolio_value(price)
        self.peak_value = max(self.peak_value, new_value)

        drawdown = 0.0 if self.peak_value <= 0 else (self.peak_value - new_value) / self.peak_value

        reward = (new_value - prev_value) / self.initial_cash
        reward -= commission / self.initial_cash

        if drawdown > self.MAX_DRAWDOWN_PENALTY_THRESHOLD:
            reward -= (drawdown - self.MAX_DRAWDOWN_PENALTY_THRESHOLD)

        self._step_idx += 1
        terminated = self

        terminated = self._step_idx >= self.n_steps - 1
        truncated = False

        if not terminated:
            obs = self._get_obs()
        else:
            self._step_idx = self.n_steps - 1
            obs = self._get_obs()

        info = {
            "action": executed,
            "shares": abs(shares_delta),
            "price": price,
            "cash": self.cash,
            "portfolio_value": new_value,
            "commission": commission,
            "drawdown": drawdown,
        }

        return obs, float(reward), terminated, truncated, info


class RLPortfolioManager:
    def __init__(self, model_path: Optional[str] = None) -> None:
        self.model: Any = None
        if model_path and PPO is not None:
            try:
                self.model = PPO.load(model_path)
            except (OSError, ValueError, AttributeError):
                self.model = None

    def decide(
        self,
        cash: float,
        position: float,
        close: float,
        rsi: float,
        sma_10: float,
        sma_30: float,
        predicted_return_pct: float,
        sentiment_score: float,
    ) -> int:
        obs = np.array()

        obs = np.array(
            [cash, position, close, rsi, sma_10, sma_30, predicted_return_pct, sentiment_score],
            dtype=np.float32,
        )
        if self.model is not None:
            action, _ = self.model.predict(obs, deterministic=True)
            return int(action)

        if position > 0 and (predicted_return_pct < -0.5 or sentiment_score < -0.3):
            return 2  
        if position == 0 and predicted_return_pct > 0.3 and sentiment_score > 0.1:
            return 1  
        if position == 0 and predicted_return_pct > 0.8:
            return 1
        return 0  

ACTION_LABELS: dict[int, str] = {0: "HOLD", 1: "BUY", 2: "SELL"}
rl_manager = RLPortfolioManager()

