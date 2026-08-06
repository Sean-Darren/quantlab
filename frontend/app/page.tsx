import Image from "next/image";
import { HyperText } from "@/components/ui/hyper-text";
import { WordRotate } from "@/components/ui/word-rotate";
import { ControlPanel } from "@/components/controls/ControlPanel";
import { TradingChart } from "@/components/chart/TradingChart";
import { SentimentGauge } from "@/components/ai/SentimentGauge";
import { PredictionBadge } from "@/components/ai/PredictionBadge";
import { PerformanceMetrics } from "@/components/metrics/PerfomanceMetrics";
import { TradeLog } from "@/components/trades/TradeLog";

export default function Home() {
  return (
    <div className="flex min-h-screen min-w-0 flex-row bg-canvas">
      <main className="flex min-w-0 flex-1 flex-col gap-4 p-4 md:p-6">
        <header>
          <HyperText className="text-5xl tracking-tight text-ink">
            Simulation Workbench
          </HyperText>
          <WordRotate
            words={[
              "AI Strategy Backtesting",
              "Real-Time Market Simulations",
              "Algorithmic Testing Engine",
              "AI-Powered Strategy Validation",
              "Risk-Free Market Backtesting",
              "Data-Driven Trading Insights",
            ]}
            className="text-lg text-muted"
          />
        </header>
        <ControlPanel />
        <TradingChart />
        <div className="grid gap-4 md:grid-cols-2">
          <SentimentGauge />
          <PredictionBadge />
        </div>
        <PerformanceMetrics />
        <TradeLog />
      </main>
    </div>
  );
}
