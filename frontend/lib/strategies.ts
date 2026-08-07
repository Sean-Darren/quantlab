import type { SimulationConfig } from "@/types/trading";

export type StrategyId = SimulationConfig["strategy"];

export const STRATEGY_CATALOG: {
  id: StrategyId;
  title: string;
  summary: string;
}[] = [
  {
    id: "RL_HYBRID",
    title: "RL Hybrid",
    summary:
      "Combines LSTM predicted return and sentiment with a rule-based RL policy for BUY / HOLD / SELL.",
  },
  {
    id: "LSTM_ONLY",
    title: "LSTM Only",
    summary:
      "Trades from predicted return only — buy when the forecast is bullish, sell when it turns negative.",
  },
  {
    id: "SENTIMENT_ONLY",
    title: "Sentiment Only",
    summary:
      "Uses Bedrock/mock sentiment scores; ignores LSTM for the action decision.",
  },
  {
    id: "BUY_HOLD",
    title: "Buy & Hold",
    summary:
      "Buys once at the first bar, then holds for the rest of the backtest window.",
  },
];

export function parseStrategyParam(
  value: string | null | undefined,
): StrategyId | null {
  if (!value) {
    return null;
  }

  const key = value.trim().toUpperCase().replace(/-/g, "_");
  const match = STRATEGY_CATALOG.find((s) => s.id === key);
  return match?.id ?? null;
}
