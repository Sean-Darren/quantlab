"use client";

import { useSimulationStore } from "@/store/simulationStore";
import { useSimulationWebSocket } from "@/hooks/useWebSocket";
import type { SimulationConfig } from "@/types/trading";

const strategies: SimulationConfig["strategy"][] = [
  "RL_HYBRID",
  "LSTM_ONLY",
  "SENTIMENT_ONLY",
  "BUY_HOLD",
];

export function ControlPanel() {
  const status = useSimulationStore((s) => s.status);

  const { start, stop } = useSimulationWebSocket();

  const onStart = () => {
    const ticker = (document.getElementById("ticker") as HTMLInputElement)
      .value;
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

    start({
      ticker,
      start_date,
      end_date,
      speed,
      strategy,
      sentiment_every: 5,
    });
  };

  const running = status === "running" || status === "connecting";

  return (
    <section className="grid gap-4 rounded-2xl border border-border bg-surface p-4 md:grid-cols-2 lg:grid-cols-6">
      <div>
        <label className="text-xs text-muted" htmlFor="ticker">
          Ticker
        </label>
        <input
          id="ticker"
          defaultValue="0000.HK"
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
          {strategies.map((s) => (
            <option key={s} value={s}>
              {s}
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
    </section>
  );
}
