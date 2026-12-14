import math
import unittest

import numpy as np
import pandas as pd

from app.ai.policy_evaluation import gate, metrics
from app.simulation.allocation import AllocationEnv, Costs, Ledger


class ExecutionTest(unittest.TestCase):
    def test_gap_sale(self):
        costs = Costs(buy_fee_bps=0, sell_fee_bps=0, spread_bps=800/98,
                      slippage_bps=600/98, fixed_fee=1)
        rows = pd.DataFrame({"Open": [100., 98.], "Close": [100., 103.]},
                            index=pd.to_datetime(["2024-01-08", "2024-01-09"]))
        env = AllocationEnv(rows, np.zeros((2, 1)), costs, 0.5, initial_cash=1000)
        env.reset()
        env.ledger.cash, env.ledger.shares = 0, 10
        _, reward, done, _, trade = env.step(0)
        self.assertTrue(done)
        self.assertEqual(trade["decision"], "2024-01-08")
        self.assertAlmostEqual(trade["fill"], 97.90)
        self.assertAlmostEqual(trade["equity"], 978)
        self.assertAlmostEqual(trade["drawdown"], 0.022)
        self.assertAlmostEqual(reward, math.log(0.978) - 0.5 * 0.022)

    def test_partial_trim_repeat_and_full_buy(self):
        ledger = Ledger(100000, Costs())
        full = ledger.advance("a", "b", 100, 100, 1, 1)
        self.assertGreaterEqual(ledger.cash, 0)
        self.assertAlmostEqual(ledger.cash, 0)
        self.assertLess(full["equity"], 100000)
        trim = ledger.advance("b", "c", 100, 100, 0.25, 1)
        self.assertAlmostEqual(trim["shares"] * 100 / trim["equity"], 0.25)
        hold = ledger.advance("c", "d", 100, 100, 0.25, 1)
        self.assertEqual((hold["side"], hold["fees"], hold["reward"]), ("hold", 0, 0))

    def test_threshold_boundaries(self):
        bench = {"sharpe": 0.65}
        score = {"sharpe": 0.85, "net_return": 0.03}
        self.assertEqual(gate(score, bench, 0.03, 0.20)[0], "accepted")
        self.assertEqual(gate(score, bench, 0.04, 0.20)[0], "unaccepted")
        self.assertEqual(gate({**score, "net_return": 0}, bench, 0, 0.20)[0], "unaccepted")
        ledger = Ledger(100000, Costs())
        history = [ledger.advance("a", "b", 100, 100, None, 0)] * 3
        self.assertEqual(gate(metrics(history), bench, 0, 0.20)[0], "insufficient_evidence")

