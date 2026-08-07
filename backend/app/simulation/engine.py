from __future__ import annotations
from datetime import datetime, timezone
from typing import Literal, TypedDict

from app.ai.rl_agent import ACTION_LABELS, TradingEnv, rl_manager
from app.core.supabase_client import getSupabase

StrategyName = Literal["RL_HYBRID", "LSTM_ONLY", "SENTIMENT_ONLY", "BUY_HOLD"]
VALID_STRATEGIES: frozenset[str] = frozenset({"RL_HYBRID", "LSTM_ONLY", "SENTIMENT_ONLY", "BUY_HOLD"})

class ExecutionState(TypedDict):
    action: str
    shares: float
    price: float
    cash: float
    portfolio_value: float
    commission: float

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
        shares_delta = 0.0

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

                    commission = fee
                    shares_delta = shares
                    executed = "BUY"

        elif action_id == 2 and self.position > 0:
            proceeds = self.position * price
            fee = proceeds * self.sell_cost
            self.cash += proceeds - fee
            shares_delta = -self.position
            commission = fee
            self.position = 0.0
            executed = "SELL"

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

def normalize_strategy(raw: str) -> StrategyName:
    key = raw.strip().upper().replace("-", "_")
    if key in VALID_STRATEGIES:
        return key
    return "RL_HYBRID"

def _action_lstm_only(simulator: PortfolioSimulator, predicted_return_pct: float) -> int:
    if simulator.position > 0 and predicted_return_pct < -0.5:
        return 2

    if simulator.position == 0 and predicted_return_pct > 0.3:
        return 1

    if simulator.position == 0 and predicted_return_pct > 0.8:
        return 1

    return 0

def _action_sentiment_only(simulator: PortfolioSimulator, sentiment_score: float) -> int:
    if simulator.position > 0 and sentiment_score < -0.3:
        return 2

    if simulator.position == 0 and sentiment_score > 0.1:
        return 1

    return 0

def _action_buy_hold(simulator: PortfolioSimulator, step_index: int) -> int:
    if step_index == 0 and simulator.position == 0:
        return 1
    
    return 0

def decide_action_for_strategy(strategy: str, simulator: PortfolioSimulator, *, step_index: int, close: float, rsi: float, sma_10: float, sma_30: float, predicted_return_pct: float, sentiment_score: float) -> int:
    name = normalize_strategy(strategy)

    if name == "LSTM_ONLY":
        return _action_lstm_only(simulator, predicted_return_pct)

    if name == "SENTIMENT_ONLY":
        return _action_sentiment_only(simulator, sentiment_score)

    if name == "BUY_HOLD":
        return _action_buy_hold(simulator, step_index)

    return rl_manager.decide(
        cash=simulator.cash,
        position=simulator.position,
        close=close,
        rsi=rsi,
        sma_10=sma_10,
        sma_30=sma_30,
        predicted_return_pct=predicted_return_pct,
        sentiment_score=sentiment_score,
    )

# def decide_action(personal: PortfolioSimulator, close: float, rsi: float, sma_10: float, sma_30: float, predicted_return_pct: float, sentiment_score: float) -> int:
#     return rl_manager.decide(
#         cash = personal.cash,
#         position = personal.position,
#         close = close,
#         rsi = rsi, 
#         sma_10 = sma_10,
#         sma_30 = sma_30,
#         predicted_return_pct=predicted_return_pct,
#         sentiment_score = sentiment_score,
#     )

def create_session_sync(ticker: str, start_date: str, end_date: str, speed: float, strategy: str, initial_cash: float) -> str | None: 
    client = getSupabase()

    if client is None:
        print("no Supabase Client")
        return None

    try:
        result = (
            client.table("simulation_sessions")
            .insert(
                {
                    "ticker": ticker,
                    "start_date": start_date,
                    "end_date": end_date,
                    "speed": speed,
                    "status": "running",
                    "initial_cash": initial_cash,
                    "metadata": {"strategy": strategy},
                }
            )
            .execute()
        )

        rows = result.data or []
        if not rows:
            print("failed to create session")
            return None

        return str(rows[0]["id"])
    except Exception as e:
        print(f"supabase session create failed: {e}")
        return None
    

def log_trade_sync(session_id: str | None, step_index: int, trade_timestamp: str, execution: ExecutionState) -> None:
    """supabase insert log"""

    if execution["action"] == "HOLD":
        return

    client = getSupabase()
    if client is None or not session_id:
        print("either client is None or no session_id log")
        return

    try :
        client.table("trades").insert({
            "session_id": session_id,
            "step_index": step_index,
            "trade_timestamp": trade_timestamp,
            "action": execution["action"],
            "shares": execution["shares"],
            "price": execution["price"],
            "cash": execution["cash"],
            "portfolio_value": execution["portfolio_value"],
            "commission": execution["commission"],
        }).execute()
    except Exception as e:
        print(f"supabase trade insert failed: {e}")
        return None



def complete_session_sync(session_id: str | None, final_value: float) -> None:
    if not session_id:
        return

    client = getSupabase()
    if client is None:
        print("either client is None or no session_id log")
        return

    try:
        client.table("simulation_sessions").update(
            {
                "status": "completed",
                "final_portfolio_value": final_value,
                "completed_at": datetime.now(timezone.utc).isoformat(),
            }
        ).eq("id", session_id).execute()

    except Exception as e:
        print(f"supabase session completion failed: {e}")
        return None

def list_session_sync(limit: int = 20) -> list[dict]:
    client = getSupabase()

    if client is None:
        print("can't get the supabase")
        return []

    try:
        result = (
            client.table("simulation_sessions").select(
                "id, ticker, start_date, end_date, speed, status, "
                "initial_cash, final_portfolio_value, completed_at, metadata, created_at"
            ).order("created_at", desc=True).limit(max(1, min(limit, 100))).execute()
        )

        return list(result.data or [])

    except Exception as e:
        print(f"supabase list sessions failed: {e}")
        return []

def list_trades_for_session_sync(session_id: str) -> list[dict]:
    client = getSupabase()

    if client is None:
        print("can't get the supabase")
        return []

    try:
        result = (
            client.table("trades").select(
                "id, session_id, step_index, trade_timestamp, action, "
                "shares, price, cash, portfolio_value, commission"
            ).eq("session_id", session_id).order("step_index", desc=False).execute()
        )

        return list(result.data or [])

    except Exception as e:
        print(f"supabase list trades failed: {e}")
        return []