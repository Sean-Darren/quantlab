"use client";
import { useSimulationStore } from "@/store/simulationStore";

export function PredictionBadge() {
  const tick = useSimulationStore((s) => s.ticks.at(-1));
  const pred = tick?.ai_signals.predicted_return_pct ?? 0;
  const up = pred >= 0;
  return (
    <div className="rounded-2xl border border-border bg-surface p-4">
      <p className="text-xs text-muted">LSTM next-day</p>
      <p
        className="mt-2 text-2xl font-semibold tabular-nums"
        style={{ color: up ? "var(--color-buy)" : "var(--color-sell)" }}
      >
        {up ? "+" : ""}
        {pred.toFixed(2)}%
      </p>
    </div>
  );
}
