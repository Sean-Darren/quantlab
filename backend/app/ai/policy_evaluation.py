"""Walk-forward model selection and one frozen holdout evaluation."""
import json
from dataclasses import asdict
from math import isclose, sqrt
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from stable_baselines3 import PPO

from app.ai.daily_workflow import FEATURES, FEATURE_SCHEMA, UNITS, daily_records, forecast_labels
from app.data.evaluation_bars import load_history, snapshot_bytes
from app.simulation.allocation import AllocationEnv, Costs, Ledger, POLICY_SCHEMA, TARGETS

INITIAL = 100000.0
SEED = 17
PENALTIES = (0.25, 1.0)


def metrics(ledger):
    returns = np.array([row["return"] for row in ledger])
    std = returns.std(ddof=1) if len(returns) > 1 else 0
    return {"net_return": ledger[-1]["equity"] / INITIAL - 1,
            "sharpe": float(sqrt(252) * returns.mean() / std) if std > 1e-12 else None,
            "max_drawdown": max(row["drawdown"] for row in ledger),
            "turnover": sum(row["traded_value"] for row in ledger) / INITIAL,
            **{k: sum(row[k] for row in ledger) for k in ("fees", "spread_cost", "slippage_cost")}}


def gate(policy, benchmark, minimum_return, minimum_advantage):
    if policy["sharpe"] is None or benchmark["sharpe"] is None:
        return "insufficient_evidence", None
    advantage = policy["sharpe"] - benchmark["sharpe"]
    result = policy["net_return"]
    return_ok = result > 0 if minimum_return == 0 else (
        result >= minimum_return or isclose(result, minimum_return, rel_tol=0, abs_tol=1e-12))
    sharpe_ok = advantage >= minimum_advantage or isclose(advantage, minimum_advantage, rel_tol=0, abs_tol=1e-12)
    return ("accepted" if return_ok and sharpe_ok else "unaccepted"), advantage


def scaled_features(rows, mean, scale):
    return np.clip((rows[FEATURES].to_numpy() - mean) / scale, -10, 10).astype(np.float32)


def train(rows, penalty, costs):
    values = rows[FEATURES].to_numpy()
    mean, scale = values.mean(axis=0), values.std(axis=0).clip(1e-6)
    env = AllocationEnv(rows, scaled_features(rows, mean, scale), costs, penalty)
    model = PPO("MlpPolicy", env, seed=SEED, device="cpu", n_steps=128, batch_size=64,
                n_epochs=4, policy_kwargs={"net_arch": [32, 32]}, verbose=0)
    model.learn(total_timesteps=max(512, 4 * len(rows)))
    return model, mean, scale


def load_policy(directory, ticker):
    metadata = json.loads((directory / "policy_schema.json").read_text())
    if (metadata["ticker"] != ticker or metadata["schema"] != POLICY_SCHEMA
            or metadata["features"] != FEATURES or metadata["feature_schema"] != FEATURE_SCHEMA):
        raise ValueError("Policy ticker or feature schema is incompatible")
    model = PPO.load(directory / "policy", device="cpu")
    if model.action_space.n != len(TARGETS) or model.observation_space.shape != (len(FEATURES) + 4,):
        raise ValueError("Policy observation/action spaces are incompatible")
    return model, np.array(metadata["mean"]), np.array(metadata["scale"])


def replay(rows, model, mean, scale, penalty, costs):
    env = AllocationEnv(rows, scaled_features(rows, mean, scale), costs, penalty)
    obs, _ = env.reset()
    benchmark = Ledger(INITIAL, costs)
    strategy_log, benchmark_log = [], []
    for step in range(1, len(rows)):
        action, _ = model.predict(obs, deterministic=True)
        obs, _, _, _, trade = env.step(action)
        strategy_log.append(trade)
        benchmark_log.append(benchmark.advance(trade["decision"], trade["session"], env.opens[step],
                                               env.closes[step], 1.0 if step == 1 else None, 0))
    return strategy_log, benchmark_log


def evaluate(config, directory: Path, progress, history_loader=load_history):
    """Caller supplies a private run directory. Publish only the completed result."""
    ticker = config["ticker"]
    start = pd.Timestamp(config["start_date"])
    end = pd.Timestamp(config["end_date"])
    costs = Costs(**config["costs"])
    torch.set_num_threads(1)
    progress("Checking daily history and holdout coverage")
    bars, source = history_loader(ticker, start.date(), end.date())
    (directory / "bars.csv").write_bytes(snapshot_bytes(bars))
    records = daily_records(ticker, bars, start, end, directory, progress, SEED)
    records.to_csv(directory / "daily_records.csv")
    labels = forecast_labels(bars)
    scores = {p: [] for p in PENALTIES}
    folds = []
    for fold in range(4):
        begin = start - pd.DateOffset(months=24 - 6 * fold)
        finish = start - pd.DateOffset(months=18 - 6 * fold)
        a, b = records.index.searchsorted([begin, finish])
        if a < 2 or b - a < 2:
            raise ValueError("Insufficient walk-forward validation coverage")
        training, validation = records.iloc[:a], records.iloc[a-1:b]
        # The last two decisions in this slice may lack an outcome inside the fold.
        decisions = validation.index[:-2]
        actual = labels.loc[decisions]
        fold_report = {"start": str(records.index[a].date()), "end": str(records.index[b-1].date()),
                       "forecast_mae": float((validation.loc[decisions, "forecast"] - actual).abs().mean()),
                       "zero_forecast_mae": float(actual.abs().mean()), "candidates": []}
        for penalty in PENALTIES:
            progress(f"Validation fold {fold + 1}/4, drawdown weight {penalty:g}")
            model, mean, scale = train(training, penalty, costs)
            log, baseline = replay(validation, model, mean, scale, penalty, costs)
            summary = metrics(log)
            scores[penalty].append(summary["sharpe"])
            fold_report["candidates"].append({"drawdown_weight": penalty, **summary})
        fold_report["benchmark"] = metrics(baseline)
        folds.append(fold_report)
    # Rank by number of defined folds, then by mean defined validation Sharpe.
    def rank(p):
        defined = [s for s in scores[p] if s is not None]
        return len(defined), np.mean(defined) if defined else 0
    winner = max(PENALTIES, key=rank)
    first = records.index.searchsorted(start)
    training, holdout = records.iloc[:first], records.iloc[first-1:]
    progress("Fitting final policy on pre-holdout history")
    model, mean, scale = train(training, winner, costs)
    model.save(directory / "policy")
    schema = {"ticker": ticker, "schema": POLICY_SCHEMA, "feature_schema": FEATURE_SCHEMA,
              "features": FEATURES, "mean": mean.tolist(), "scale": scale.tolist()}
    (directory / "policy_schema.json").write_text(json.dumps(schema))
    model, mean, scale = load_policy(directory, ticker)
    progress("Scoring frozen policy and fully invested buy-and-hold")
    log, baseline = replay(holdout, model, mean, scale, winner, costs)
    summary, benchmark = metrics(log), metrics(baseline)
    status, advantage = gate(summary, benchmark, config["minimum_return"], config["minimum_advantage"])
    report = {"config": config, "source": source, "status": status, "sharpe_advantage": advantage,
              "policy": summary, "benchmark": benchmark, "folds": folds, "sessions": len(log),
              "first_session": log[0]["session"], "last_session": log[-1]["session"],
              "seed": SEED, "drawdown_weight": winner, "initial_cash": INITIAL,
              "policy_schema": POLICY_SCHEMA, "feature_schema": FEATURE_SCHEMA, "units": UNITS,
              "features": FEATURES, "mean": mean.tolist(), "scale": scale.tolist(),
              "training_cutoff": str(training.index[-1].date()), "execution_costs": asdict(costs)}
    for name, rows in (("policy_ledger", log), ("benchmark_ledger", baseline)):
        pd.DataFrame(rows).to_csv(directory / f"{name}.csv", index=False)
    return report

