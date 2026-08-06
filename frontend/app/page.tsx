import Image from "next/image";
import { HyperText } from "@/components/ui/hyper-text";
import { WordRotate } from "@/components/ui/word-rotate";
import { ControlPanel } from "@/components/controls/ControlPanel";

export default function Home() {
  return (
    <div className="flex min-h-screen min-w-0 flex-row bg-canvas">
      <main className="flex min-w-0 flex-1 flex-col gap-4 p-4 md:p-6">
        <header>
          <HyperText className="text-5xl tracking-tight text-ink">
            Simulation Workbench
          </HyperText>
          <WordRotate
            words={["Live backtest steam", "Reinforcement Learning Hybrid"]}
            className="text-lg text-muted"
          />
        </header>
        <ControlPanel />
        
      </main>
    </div>
  );
}
