"use client";

import { useCallback, useEffect, useState } from "react";
import { fetchSessions, fetchSessionTrades } from "@/lib/api";
import { useSimulationStore } from "@/store/simulationStore";
import type {
  PersistedTrade,
  SimulationSession,
  TradeLogEntry,
} from "@/types/trading";

function mapPersistedTrades(rows: PersistedTrade[]): TradeLogEntry[] {
  return rows
    .filter((t) => t.action === "BUY" || t.action === "SELL")
    .map((t) => ({
      step_index: t.step_index,
      timestamp: t.trade_timestamp,
      action: t.action,
      shares: t.shares,
      price: t.price,
      portfolio_value: t.portfolio_value,
    }));
}

export function SessionHistory() {
  const status = useSimulationStore((s) => s.status);
  const activeSessionId = useSimulationStore((s) => s.sessionId);
  const setTradesFromHistory = useSimulationStore(
    (s) => s.setTradesFromHistory,
  );

  const [sessions, setSessions] = useState<SimulationSession[]>([]);
  const [loading, setLoading] = useState(true);
  const [loadingId, setLoadingId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadSessions = useCallback(async () => {
    setLoading(true);
    setError(null);

    try {
      const rows = await fetchSessions(20);
      setSessions(rows);
    } catch (e) {
      setError(e instanceof Error ? e.message : "failed to load a sessions");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadSessions();
  }, [loadSessions]);

  useEffect(() => {
    if (status == "completed") {
      void loadSessions();
    }
  }, [status, loadSessions]);

  const onSelect = async (session: SimulationSession) => {
    setLoadingId(session.id);
    setError(null);

    try {
      const rows = await fetchSessionTrades(session.id);
      setTradesFromHistory(mapPersistedTrades(rows));
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load trades.");
    } finally {
      setLoadingId(null);
    }
  };

  return (
    <section className="rounded-2xl border border-border bg-surface p-4">
      <div className="flex items-center justify-between gap-2">
        <h2 className="text-sm font-semibold">Session history</h2>
        <button
          type="button"
          onClick={() => void loadSessions()}
          className="text-xs text-muted hover:text-ink"
        >
          Refresh
        </button>
      </div>
      {error && (
        <p role="alert" className="mt-2 text-sm text-[#f07178]">
          {error}
        </p>
      )}
      {loading ? (
        <p className="mt-4 text-sm text-muted">Loading sessions…</p>
      ) : sessions.length === 0 ? (
        <p className="mt-4 text-sm text-muted">
          No saved sessions yet. Run a simulation with Supabase configured.
        </p>
      ) : (
        <div className="mt-3 max-h-56 overflow-auto">
          <table className="w-full text-left text-sm">
            <thead className="text-muted">
              <tr>
                <th className="py-2">Ticker</th>
                <th>Range</th>
                <th>Strategy</th>
                <th>Status</th>
                <th>Final</th>
              </tr>
            </thead>
            <tbody>
              {sessions.map((s) => {
                const selected = activeSessionId === s.id;
                return (
                  <tr
                    key={s.id}
                    onClick={() => void onSelect(s)}
                    className={`cursor-pointer border-t border-[var(--color-border)] hover:bg-white/5 ${
                      selected ? "bg-white/8" : ""
                    }`}
                  >
                    <td className="py-2 font-medium">{s.ticker}</td>
                    <td className="tabular-nums text-muted">
                      {s.start_date} → {s.end_date}
                    </td>
                    <td>{s.metadata?.strategy ?? "—"}</td>
                    <td>{s.status}</td>
                    <td className="tabular-nums">
                      {loadingId === s.id
                        ? "…"
                        : s.final_portfolio_value != null
                          ? s.final_portfolio_value.toFixed(0)
                          : "—"}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
