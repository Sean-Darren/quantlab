"use client";
import { useSimulationStore } from "@/store/simulationStore";

export function SentimentGauge() {
  const tick = useSimulationStore((s) => s.ticks.at(-1));
  const score = tick?.ai_signals.sentiment_score ?? 0;
  const pct = ((score + 1) / 2) * 100;
  return (
    <div className="rounded-2xl border border-[var(--color-border)] bg-[var(--color-surface)] p-4">
      <p className="text-xs text-[var(--color-muted)]">Sentiment</p>
      <p className="mt-2 text-2xl font-semibold tabular-nums">{score.toFixed(2)}</p>
      <div className="mt-3 h-2 rounded-full bg-[var(--color-canvas)]">
        <div
          className="h-full rounded-full bg-[var(--color-accent)] transition-[width] duration-[var(--dur-short)]"
          style={{ width: `${pct}%` }}
        />
      </div>
    </div>
  );
}