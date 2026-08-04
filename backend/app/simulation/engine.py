from __future__ import annotations
from typing import TypedDict
from uuid import UUID

from app.ai.rl_agent import ACTION_LABELS, TradingEnv, rl_manager
from app.core.supabase_client import getSupabase

class ExecutionState(TypedDict):
    action: str
    shares: float
    price: float
    cash: float
    portfolio_value: float
    comission: float

class PortfolioSimulator:
    """Applies Reinforcement Learning action with HK cost"""

    def __init__(self, initial_cash: float = 100_000.0) -> None:
        self.cash = float(initial_cash)
        self.position = 0.0
        self.peak_value = float(initial_cash)
        self.buy_cost = TradingEnv.HK_TOTAL_BUY_COST
        self.sell_cost = TradingEnv.HK_TOTAL_SELL_COST
        self.buy_fraction = TradingEnv.BUY_EQUITY_FRACTION

    def portfolio_value(self, price: float) -> float:
        return self.cash + self.position * price

    def apply_action(self, action_id: int, price: float) -> ExecutionState:
        prev_value = self.portfolio_value(price)
        commission = 0.0
        executed = "HOLD"
        shared_delta = 0.0

        if action_id == 1:
            budget = prev_value * self.buy_fraction

            if budget > 0 and price > 0:
                shares = budget / price
                cost = shares * price
                fee = cost * self.buy_cost
                total = cost + fee

                if total <= self.cash:
                    self.cash -= total
                    self.position += shares

                    comission = fee
                    shares_delta = shares
                    executed = "BUY"

            elif action_id == 2 and self.position > 0:
                proceeds = self.position * price
                fee = proceeds * self.sell_cost
                self.cash += proceeds - fee
                shares_delta = -self.position
                comission = fee
                self.position = 0.0
                execcuted = "SELL"

            value = self.portfolio_value(price)
            self.peak_value = max(self.peak_value, value)

            return {
                "action": executed,
                "shares": round(abs(shares_delta), 6),
                "price": round(price, 6),
                "cash": round(self.cash, 2),
                "portfolio_value": round(value, 2),
                "commission": round(commission, 6),
            }

