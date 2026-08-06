"use client";
import { useMemo } from "react";
import { useSimulationStore } from "@/store/simulationStore";

const INITIAL = 100_000;

export function PerformanceMetrics() {
  const ticks = useSimulationStore((s) => s.ticks);
  const stats = useMemo(() => {
    if (ticks.length === 0) {
      return { pnl: null, winRate: null, maxDd: null, sharpe: null };
    }

    const values = ticks.map((t) => t.execution.portfolio_value);
    const last = values.at(-1)!;
    const pnl = ((last - INITIAL) / INITIAL) * 100;
    let peak = INITIAL;
    let maxDd = 0;

    for (const v of values) {
      peak = Math.max(peak, v);

      if (peak > 0) {
        maxDd = Math.max(maxDd, (peak - v) / peak);
      }
    }

    const sells = ticks.filter((t) => t.execution.action === "SELL");
    const wins = sells.length;
    const winRate = sells.length ? (wins / sells.length) * 100 : null;

    return {
      pnl,
      winRate,
      maxDd: maxDd * 100,
      sharpe: null,
    };
  }, [ticks]);

  const fmt = (n: number | null, suffix = "") =>
    n === null ? "—" : `${n.toFixed(2)}${suffix}`;

  return (
    <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
      {[
        ["Total PnL", fmt(stats.pnl, "%")],
        ["Win rate", fmt(stats.winRate, "%")],
        ["Max drawdown", fmt(stats.maxDd, "%")],
        ["Sharpe", "—"],
      ].map(([label, val]) => (
        <div
          key={label}
          className="rounded-2xl border border-[var(--color-border)] bg-[var(--color-surface)] p-4"
        >
          <p className="text-xs text-[var(--color-muted)]">{label}</p>
          <p className="mt-1 text-xl font-semibold tabular-nums">{val}</p>
        </div>
      ))}
    </div>
  );
}
