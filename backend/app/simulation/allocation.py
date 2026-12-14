"""Cash-only adjusted-share accounting for daily target allocations."""
from dataclasses import asdict, dataclass
from math import isclose, isfinite, log

import gymnasium as gym
import numpy as np

TARGETS = (0.0, 0.25, 0.50, 0.75, 1.0)
POLICY_SCHEMA = "daily-allocation-v1"


@dataclass(frozen=True)
class Costs:
    # Model assumptions in bps of notional. Override to match a venue/broker.
    buy_fee_bps: float = 38.7
    sell_fee_bps: float = 38.7
    spread_bps: float = 10
    slippage_bps: float = 5
    fixed_fee: float = 0

    def __post_init__(self):
        if any(not isfinite(x) or x < 0 for x in asdict(self).values()):
            raise ValueError("Costs must be finite and nonnegative")
        if self.spread_bps / 2 + self.slippage_bps >= 10000 or max(self.buy_fee_bps, self.sell_fee_bps) >= 10000:
            raise ValueError("Invalid trading cost rate")


class Ledger:
    def __init__(self, cash: float, costs: Costs):
        self.cash = self.initial = self.equity = self.peak = cash
        self.shares = self.drawdown = 0.0
        self.costs = costs

    def portfolio_state(self, close):
        return (self.cash / self.equity, self.shares * close / self.equity,
                self.equity / self.initial - 1, self.drawdown)

    def advance(self, decision, session, opening, close, target, penalty):
        previous, prior_dd = self.equity, self.drawdown
        notional = self.shares * opening
        open_equity = self.cash + notional
        delta = 0.0
        fill = opening
        fees = 0.0
        spread = opening * self.costs.spread_bps / 20000
        slip = opening * self.costs.slippage_bps / 10000
        gap = 0.0 if target is None else target * open_equity - notional
        if not isclose(gap, 0, abs_tol=1e-10 * open_equity):
            sign = 1 if gap > 0 else -1
            fill = opening + sign * (spread + slip)
            fee_rate = (self.costs.buy_fee_bps if sign > 0 else self.costs.sell_fee_bps) / 10000
            # Solve for the target fraction of post-cost equity, in fractional shares.
            cost_per_share = spread + slip + fill * fee_rate
            desired = (gap - target * self.costs.fixed_fee) / (opening + sign * target * cost_per_share)
            if sign > 0:
                affordable = max(0.0, (self.cash - self.costs.fixed_fee) / (fill * (1 + fee_rate)))
                delta = min(max(desired, 0.0), affordable)
            else:
                delta = max(min(desired, 0.0), -self.shares)
            if delta:
                fees = abs(delta) * fill * fee_rate + self.costs.fixed_fee
                if self.cash - delta * fill - fees < -1e-8:
                    raise ValueError("Trade costs exceed available cash")
                self.cash = max(0.0, self.cash - delta * fill - fees)
                self.shares += delta
        self.equity = self.cash + self.shares * close
        self.peak = max(self.peak, self.equity)
        self.drawdown = 1 - self.equity / self.peak
        reward = log(self.equity / previous) - penalty * max(0.0, self.drawdown - prior_dd)
        return {"decision": decision, "session": session, "target": target,
                "side": "buy" if delta > 0 else "sell" if delta < 0 else "hold",
                "quantity": abs(delta), "reference": opening, "fill": fill if delta else None,
                "fees": fees, "spread_cost": abs(delta) * spread, "slippage_cost": abs(delta) * slip,
                "traded_value": abs(delta) * fill, "shares": self.shares, "cash": self.cash,
                "equity": self.equity, "drawdown": self.drawdown, "return": self.equity / previous - 1,
                "reward": reward}


class AllocationEnv(gym.Env):
    """Row zero is the decision close preceding the first scored session."""
    def __init__(self, rows, features, costs, penalty, initial_cash=100000.0):
        super().__init__()
        if len(rows) < 2 or len(features) != len(rows):
            raise ValueError("A decision and at least one later execution session are required")
        self.opens = rows.Open.to_numpy(float)
        self.closes = rows.Close.to_numpy(float)
        self.sessions = rows.index.strftime("%Y-%m-%d").tolist()
        self.features = features
        self.costs, self.penalty, self.initial_cash = costs, penalty, initial_cash
        self.action_space = gym.spaces.Discrete(len(TARGETS))
        self.observation_space = gym.spaces.Box(-np.inf, np.inf, (features.shape[1] + 4,), np.float32)

    def observation(self):
        state = self.ledger.portfolio_state(self.closes[self.i])
        return np.asarray([*self.features[self.i], *state], dtype=np.float32)

    def reset(self, *, seed=None, options=None):
        super().reset(seed=seed)
        self.i = 0
        self.ledger = Ledger(self.initial_cash, self.costs)
        return self.observation(), {}

    def step(self, action):
        target = TARGETS[int(action)]
        self.i += 1
        row = self.ledger.advance(self.sessions[self.i-1], self.sessions[self.i], self.opens[self.i],
                                  self.closes[self.i], target, self.penalty)
        return self.observation(), row["reward"], self.i == len(self.sessions)-1, False, row

