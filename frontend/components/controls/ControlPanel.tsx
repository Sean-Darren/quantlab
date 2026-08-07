"use client";

import { useSimulationStore } from "@/store/simulationStore";
import { useSimulationWebSocket } from "@/hooks/useWebSocket";
import type { SimulationConfig } from "@/types/trading";
import { useSearchParams } from "next/navigation";
import { parseStrategyParam, STRATEGY_CATALOG } from "@/lib/strategies";

const DEFAULT_START = "2026-01-01";
const DEFAULT_END = "2026-03-01";

const strategies: SimulationConfig["strategy"][] = [
  "RL_HYBRID",
  "LSTM_ONLY",
  "SENTIMENT_ONLY",
  "BUY_HOLD",
];

export function ControlPanel() {
  const status = useSimulationStore((s) => s.status);
  const error = useSimulationStore((s) => s.error);
  const setStatus = useSimulationStore((s) => s.setStatus);

  const { start, stop } = useSimulationWebSocket();

  const searchParams = useSearchParams();

  const strategyFromURL =
    parseStrategyParam(searchParams.get("strategy")) ?? "RL_HYBRID";

  const onStart = () => {
    const ticker = (
      document.getElementById("ticker") as HTMLInputElement
    ).value.trim();
    const start_date = (
      document.getElementById("start_date") as HTMLInputElement
    ).value;
    const end_date = (document.getElementById("end_date") as HTMLInputElement)
      .value;
    const speed = Number(
      (document.getElementById("speed") as HTMLInputElement).value,
    );
    const strategy = (document.getElementById("strategy") as HTMLSelectElement)
      .value as SimulationConfig["strategy"];

    if (!ticker) {
      setStatus("error", "Enter a ticker symbol.");
      return;
    }
    if (!start_date || !end_date) {
      setStatus("error", "Select both start and end dates.");
      return;
    }
    if (start_date > end_date) {
      setStatus("error", "Start date must be before end date.");
      return;
    }
    if (!Number.isFinite(speed) || speed < 0.05) {
      setStatus("error", "Speed must be at least 0.05 seconds.");
      return;
    }

    start({
      ticker,
      start_date,
      end_date,
      speed,
      strategy,
      sentiment_every: 50,
    });
  };

  const running = status === "running" || status === "connecting";

  return (
    <section className="flex flex-col gap-3">
      <div className="grid gap-4 rounded-2xl border border-border bg-surface p-4 md:grid-cols-2 lg:grid-cols-6">
        <div>
          <label className="text-xs text-muted" htmlFor="ticker">
            Ticker
          </label>
          <input
            id="ticker"
            defaultValue="0700.HK"
            className="mt-1 w-full rounded-lg border border-border bg-canvas px-3 py-2 text-sm"
          />
        </div>
        <div>
          <label className="text-xs text-muted" htmlFor="start_date">
            Start
          </label>
          <input
            id="start_date"
            type="date"
            defaultValue={DEFAULT_START}
            className="mt-1 w-full rounded-lg border border-border bg-canvas px-3 py-2 text-sm"
          />
        </div>
        <div>
          <label className="text-xs text-muted" htmlFor="end_date">
            End
          </label>
          <input
            id="end_date"
            type="date"
            defaultValue={DEFAULT_END}
            className="mt-1 w-full rounded-lg border border-border bg-canvas px-3 py-2 text-sm"
          />
        </div>
        <div>
          <label className="text-xs text-muted" htmlFor="speed">
            Speed (s)
          </label>
          <input
            id="speed"
            type="number"
            min={0.05}
            max={1}
            step={0.05}
            defaultValue={0.15}
            className="mt-1 w-full rounded-lg border border-border bg-canvas px-3 py-2 text-sm"
          />
        </div>
        <div>
          <label className="text-xs text-muted" htmlFor="strategy">
            Strategy
          </label>
          <select
            id="strategy"
            defaultValue="RL_HYBRID"
            className="mt-1 w-full rounded-lg border border-border bg-canvas px-3 py-2 text-sm"
          >
            {STRATEGY_CATALOG.map((s) => (
              <option key={s.id} value={s.id}>
                {s.id}
              </option>
            ))}
          </select>
        </div>
        <div className="flex items-end gap-2">
          <button
            type="button"
            onClick={onStart}
            disabled={running}
            className="flex-1 rounded-full bg-accent py-2.5 text-sm font-semibold text-canvas disabled:opacity-50"
          >
            {running ? "Running…" : "Start"}
          </button>
          <button
            type="button"
            onClick={stop}
            disabled={!running}
            className="rounded-full border border-border px-4 py-2.5 text-sm disabled:opacity-40"
          >
            Stop
          </button>
        </div>
      </div>
      {error && (
        <p
          role="alert"
          className="rounded-xl border border-[#f07178]/40 bg-[#f07178]/10 px-4 py-2 text-sm text-[#f07178]"
        >
          {error}
        </p>
      )}
      {running && (
        <p className="text-sm text-muted">
          Connected — loading market data and AI signals. First candle may take
          a few seconds after download completes. Use at least ~2 months between
          start and end (SMA 30 needs enough trading days).
        </p>
      )}
    </section>
  );
}
