import { PolicyEvaluation } from "@/components/controls/PolicyEvaluation";
import { HyperText } from "@/components/ui/hyper-text";
import { WordRotate } from "@/components/ui/word-rotate";
import { ControlPanel } from "@/components/controls/ControlPanel";
import { TradingChart } from "@/components/chart/TradingChart";
import { SentimentGauge } from "@/components/ai/SentimentGauge";
import { PredictionBadge } from "@/components/ai/PredictionBadge";
import { PerformanceMetrics } from "@/components/metrics/PerformanceMetrics";
import { TradeLog } from "@/components/trades/TradeLog";
import { SessionHistory } from "@/components/history/SessionHistory";

const DEFAULT_ROTATE_WORDS = [
  "Live backtest stream",
  "RL hybrid execution",
  "LSTM + sentiment signals",
];

type SimulationWorkbenchProps = {
  title?: string;
  rotateWords?: string[];
};

export function SimulationWorkbench({
  title = "Simulation Workbench",
  rotateWords = DEFAULT_ROTATE_WORDS,
}: SimulationWorkbenchProps) {
  return (
    <main className="flex min-w-0 flex-1 flex-col gap-4 p-4 md:p-6">
      <header>
        <HyperText className="text-5xl tracking-tight text-ink">
          {title}
        </HyperText>
        <WordRotate words={rotateWords} className="text-lg text-muted" />
      </header>
      <PolicyEvaluation />
      <ControlPanel />
      <TradingChart />
      <div className="grid gap-4 md:grid-cols-2">
        <SentimentGauge />
        <PredictionBadge />
      </div>
      <PerformanceMetrics />
      <TradeLog />
      <SessionHistory />
    </main>
  );
}
