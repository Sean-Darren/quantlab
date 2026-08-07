import { create } from "zustand";
import type {
  SimulationConfig,
  SimulationTick,
  TradeLogEntry,
  WsStatus,
} from "@/types/trading";

interface SimulationState {
  status: WsStatus;
  error: string | null;
  config: SimulationConfig | null;
  ticks: SimulationTick[];
  trades: TradeLogEntry[];
  sessionId: string | null;
  reset: () => void;
  setStatus: (status: WsStatus, error?: string | null) => void;
  setConfig: (config: SimulationConfig) => void;
  appendTick: (tick: SimulationTick) => void;
  setCompleted: (sessionId: string | null) => void;
  setTradesFromHistory: (trades: TradeLogEntry[]) => void;
}

export const useSimulationStore = create<SimulationState>((set) => ({
  status: "idle",
  error: null,
  config: null,
  ticks: [],
  trades: [],
  sessionId: null,
  reset: () =>
    set({
      status: "idle",
      error: null,
      ticks: [],
      trades: [],
      sessionId: null,
    }),
  setStatus: (status, error = null) => set({ status, error }),
  setConfig: (config) => set({ config }),
  appendTick: (tick) =>
    set((s) => {
      const trades = [...s.trades];
      const action = tick.execution.action;
      if (action === "BUY" || action === "SELL") {
        trades.push({
          step_index: tick.step_index,
          timestamp: tick.timestamp,
          action,
          shares: tick.execution.shares,
          price: tick.execution.price,
          portfolio_value: tick.execution.portfolio_value,
        });
      }
      return { ticks: [...s.ticks, tick], trades };
    }),
  setCompleted: (sessionId) => set({ status: "completed", sessionId }),
  setTradesFromHistory: (trades, sessionId?: string | null) =>
    set({
      trades,
      ...(sessionId !== undefined ? { sessionId } : {}),
    }),
}));
