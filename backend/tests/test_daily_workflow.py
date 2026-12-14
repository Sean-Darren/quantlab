import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd
import torch

from app.ai.daily_workflow import FEATURES, daily_records, forecast_labels
from app.data.evaluation_bars import validate_bars


def bars_fixture():
    index = pd.bdate_range("2019-09-01", "2024-01-31")
    rng = np.random.default_rng(204)
    close = 100 * np.exp(rng.normal(0.0003, 0.01, len(index)).cumsum())
    opening = close * np.exp(rng.normal(0, 0.001, len(index)))
    return pd.DataFrame({"Open": opening, "High": np.maximum(opening, close) * 1.02,
                         "Low": np.minimum(opening, close) * 0.98, "Close": close,
                         "Volume": rng.integers(10000, 90000, len(index))}, index=index)


class DailyRecordsTest(unittest.TestCase):
    def test_bad_history(self):
        bars = bars_fixture()
        with self.assertRaises(ValueError):
            validate_bars(pd.concat([bars, bars.tail(1)]))
        bars.iloc[-1, 0] = np.nan
        with self.assertRaises(ValueError):
            validate_bars(bars)

    def test_future_open_changes_label_only(self):
        torch.set_num_threads(1)
        bars = bars_fixture()
        start, end = pd.Timestamp("2024-01-01"), bars.index[-1]
        changed = bars.copy()
        first_test_open = bars.index.searchsorted(start)
        changed.iloc[first_test_open, 0] *= 1.001
        with tempfile.TemporaryDirectory() as tmp:
            def run(data):
                return daily_records("FIX", data, start, end, Path(tmp), lambda _: None)
            before, after = run(bars), run(changed)
        decision = bars.index[first_test_open - 2]
        self.assertNotEqual(forecast_labels(bars)[decision], forecast_labels(changed)[decision])
        pd.testing.assert_frame_equal(before.loc[:bars.index[first_test_open-1], FEATURES],
                                      after.loc[:bars.index[first_test_open-1], FEATURES])
        self.assertTrue((pd.to_datetime(before.fit_cutoff) <= before.index).all())
        self.assertEqual(before.fit_cutoff.nunique(), 8)
        self.assertTrue(before.sentiment_score.isna().all())
        self.assertTrue((before.news_status == "unavailable").all())

