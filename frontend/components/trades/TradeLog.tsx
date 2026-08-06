"use client";
import { motion, useReducedMotion } from "motion/react";
import { useSimulationStore } from "@/store/simulationStore";

export function TradeLog() {
  const trades = useSimulationStore((s) => s.trades);
  const reduce = useReducedMotion();

  return (
    <section className="rounded-2xl border border-border bg-surface p-4">
      <h2 className="text-sm font-semibold">Trade log</h2>
      <div className="mt-3 max-h-48 overflow-auto">
        <table className="w-full text-left text-sm">
          <thead className="text-muted">
            <tr>
              <th className="py-2">Date</th>
              <th>Action</th>
              <th>Shares</th>
              <th>Price</th>
              <th>Portfolio</th>
            </tr>
          </thead>
          <tbody>
            {trades.map((t) => (
              <motion.tr
                key={`${t.step_index}-${t.action}`}
                initial={reduce ? false : { opacity: 0 }}
                animate={{ opacity: 1 }}
                className="border-t border-[var(--color-border)]"
              >
                <td className="py-2 tabular-nums">{t.timestamp}</td>
                <td
                  style={{
                    color:
                      t.action === "BUY"
                        ? "var(--color-buy)"
                        : "var(--color-sell)",
                  }}
                >
                  {t.action}
                </td>
                <td className="tabular-nums">{t.shares.toFixed(2)}</td>
                <td className="tabular-nums">{t.price.toFixed(2)}</td>
                <td className="tabular-nums">{t.portfolio_value.toFixed(0)}</td>
              </motion.tr>
            ))}
          </tbody>
        </table>
        {trades.length === 0 && (
          <p className="py-6 text-center text-sm text-muted">
            No trades yet. Start a simulation.
          </p>
        )}
      </div>
    </section>
  );
}
