import Link from "next/link";
import { STRATEGY_CATALOG } from "@/lib/strategies";

export default function StrategiesPage() {
  return (
    <main className="flex min-w-0 flex-1 flex-col gap-6 p-4 md:p-6">
      <header>
        <h1 className="text-lg font-semibold tracking-tight text-ink">
          Strategies
        </h1>
        <p className="mt-1 text-sm text-muted">
          Pick a strategy, then run it on Simulate with the same ticker and
          dates.
        </p>
      </header>

      <ul className="grid gap-4 sm:grid-cols-2">
        {STRATEGY_CATALOG.map((s) => (
          <li
            key={s.id}
            className="flex flex-col gap-3 rounded-2xl border border-border bg-surface p-4"
          >
            <div>
              <h2 className="text-base font-semibold text-ink">{s.title}</h2>
              <p className="mt-1 text-xs font-medium text-muted">{s.id}</p>
              <p className="mt-2 text-sm text-muted">{s.summary}</p>
            </div>
            <Link
              href={`/simulate?strategy=${s.id}`}
              className="mt-auto inline-flex w-fit rounded-full bg-accent px-4 py-2 text-sm font-semibold text-canvas"
            >
              Run on Simulate
            </Link>
          </li>
        ))}
      </ul>
    </main>
  );
}
