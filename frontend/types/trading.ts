export interface IndicatorsPayload {
  rsi: number;
  sma_10: number;
  sma_30: number;
}

export interface AiSignalsPayload {
  predicted_return_pct: number;
  sentiment_score: number;
}

export interface ExecutionPayload {
  action: "HOLD" | "BUY" | "SELL";
  shares: number;
  price: number;
  cash: number;
  portfolio_value: number;
}

export interface SimulationTick {
  step_index: number;
  total_steps: number;
  progress_pct: number;
  timestamp: string;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
  indicators: IndicatorsPayload;
  ai_signals: AiSignalsPayload;
  execution: ExecutionPayload;
}

export interface SimulationConfig {
  ticker: string;
  start_date: string;
  end_date: string;
  strategy: "RL_HYBRID" | "LSTM_ONLY" | "SENTIMENT_ONLY" | "BUY_HOLD";
  speed: number;
  sentiment_every?: number;
}

export type WsStatus =
  | "idle"
  | "connecting"
  | "running"
  | "completed"
  | "error";

export interface SimulationCompletedMessage {
  status: "COMPLETED";
  session_id: string | null;
}

export interface SimulationErrorMessage {
  error: string;
}

export type SimulationWsMessage =
  | SimulationTick
  | SimulationCompletedMessage
  | SimulationErrorMessage;

export function isSimulationTick(
  msg: SimulationWsMessage,
): msg is SimulationTick {
  return "step_index" in msg && "execution" in msg;
}

export interface ChartMarker {
  time: string;
  position: "belowBar" | "aboveBar";
  color: string;
  shape: "arrowUp" | "arrowDown";
  text: string;
}

export interface TradeLogEntry {
  step_index: number;
  timestamp: string;
  action: "BUY" | "SELL";
  shares: number;
  price: number;
  portfolio_value: number;
}

export interface SimulationSession {
  id: string;
  ticker: string;
  start_date: string;
  end_date: string;
  speed: number;
  status: string;
  initial_cash: number;
  final_portfolio_value: number | null;
  completed_at: string | null;
  created_at?: string | null;
  metadata?: { strategy?: string } | null;
}

export interface PersistedTrade {
  id?: string;
  session_id: string;
  step_index: number;
  trade_timestamp: string;
  action: "BUY" | "SELL";
  shares: number;
  price: number;
  cash: number;
  portfolio_value: number;
  commission?: number;
}
