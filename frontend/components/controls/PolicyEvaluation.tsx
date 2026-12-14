"use client";

import { FormEvent, useEffect, useRef, useState } from "react";

type Performance = {
  net_return: number; sharpe: number | null; max_drawdown: number; turnover: number;
  fees: number; spread_cost: number; slippage_cost: number;
};
type Report = {
  run_id: string; status: "accepted" | "unaccepted" | "insufficient_evidence";
  config: { ticker: string; minimum_return: number; minimum_advantage: number };
  first_session: string; last_session: string; sessions: number;
  sharpe_advantage: number | null; policy: Performance; benchmark: Performance;
  drawdown_weight: number;
  folds: { start: string; end: string; forecast_mae: number; zero_forecast_mae: number;
    candidates: (Performance & { drawdown_weight: number })[] }[];
};

const wsUrl = new URL(process.env.NEXT_PUBLIC_WS_URL ?? "ws://localhost:8000/ws/simulate");
wsUrl.pathname = wsUrl.pathname.replace(/\/ws\/simulate\/?$/, "/ws/evaluate");
const api = process.env.NEXT_PUBLIC_API_URL ?? wsUrl.origin.replace(/^ws/, "http");
const pct = (n: number) => (100 * n).toFixed(2) + "%";
const number = (n: number | null) => n === null ? "Undefined" : n.toFixed(2);
const statusText = { accepted: "Accepted", unaccepted: "Unaccepted", insufficient_evidence: "Insufficient evidence" };
const inputClass = "rounded-lg border border-border bg-canvas px-2 py-1 text-ink";

export function PolicyEvaluation() {
  const socket = useRef<WebSocket | null>(null);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [report, setReport] = useState<Report | null>(null);
  useEffect(() => () => {
    const current = socket.current;
    socket.current = null;
    current?.close();
  }, []);

  function start(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (socket.current) return;
    const data = new FormData(event.currentTarget);
    if (String(data.get("start_date")) > String(data.get("end_date"))) {
      setMessage("The start date must precede or equal the end date.");
      return;
    }
    setReport(null);
    setBusy(true);
    setMessage("Connecting…");
    const ws = new WebSocket(wsUrl.toString());
    socket.current = ws;
    let finished = false;
    ws.onopen = () => ws.send(JSON.stringify({
      ticker: String(data.get("ticker")).trim(),
      start_date: data.get("start_date"), end_date: data.get("end_date"),
      minimum_return: Number(data.get("minimum_return")) / 100,
      minimum_advantage: Number(data.get("minimum_advantage")),
      costs: Object.fromEntries(["buy_fee_bps", "sell_fee_bps", "spread_bps", "slippage_bps"].map(
        key => [key, Number(data.get(key))])),
    }));
    ws.onmessage = event => {
      if (socket.current !== ws) return;
      const msg = JSON.parse(event.data);
      if (msg.progress) setMessage(msg.progress);
      if (msg.result || msg.error) {
        finished = true;
        setMessage(msg.error ?? "");
        setReport(msg.result ?? null);
        ws.close();
      }
    };
    ws.onclose = () => {
      if (socket.current !== ws) return;
      socket.current = null;
      setBusy(false);
      if (!finished) setMessage("The evaluation connection closed before a result was received.");
    };
  }

  return (
    <details className="rounded-2xl border border-border bg-surface p-4">
      <summary className="cursor-pointer font-semibold">RL policy evaluation</summary>
      <form onSubmit={start} className="mt-4">
        <fieldset disabled={busy} className="grid gap-3 sm:grid-cols-3">
          <label className="grid gap-1">Ticker<input className={inputClass} name="ticker" required defaultValue="0700.HK" /></label>
          <label className="grid gap-1">Holdout start<input className={inputClass} type="date" name="start_date" required defaultValue="2024-01-01" /></label>
          <label className="grid gap-1">Holdout end<input className={inputClass} type="date" name="end_date" required defaultValue="2024-12-31" /></label>
          <label className="grid gap-1">Minimum net return (%)<input className={inputClass} type="number" name="minimum_return" min="0" step="any" defaultValue="0" required /></label>
          <label className="grid gap-1">Minimum Sharpe advantage<input className={inputClass} type="number" name="minimum_advantage" min="0" step="any" defaultValue="0.20" required /></label>
          <details className="sm:col-span-3">
            <summary className="cursor-pointer">Execution assumptions (basis points)</summary>
            <div className="mt-2 grid gap-3 sm:grid-cols-4">
              {([["buy_fee_bps", "Buy fee", 38.7], ["sell_fee_bps", "Sell fee", 38.7],
                ["spread_bps", "Full spread", 10], ["slippage_bps", "Slippage per side", 5]] as const).map(([name, label, value]) =>
                <label key={name} className="grid gap-1">{label}<input name={name} className={inputClass}
                  type="number" min="0" step="any" required defaultValue={value} /></label>)}
            </div>
          </details>
          <button type="submit" className="rounded-lg bg-accent px-4 py-2 font-semibold text-canvas disabled:opacity-50">
            {busy ? "Evaluating…" : "Evaluate policy"}
          </button>
        </fieldset>
      </form>
      {message && <p role="status" className="mt-3">{message}</p>}
      {report && <section aria-label="Evaluation result" className="mt-4 grid gap-3">
        <h3 className="font-semibold">{report.config.ticker} · {statusText[report.status]}</h3>
        <p>{report.first_session} to {report.last_session} · {report.sessions} sessions</p>
        <p>Net return {pct(report.policy.net_return)} (required {report.config.minimum_return === 0 ? "> 0%" : "≥ " + pct(report.config.minimum_return)}).
          {" "}Sharpe advantage {number(report.sharpe_advantage)} (required ≥ {number(report.config.minimum_advantage)}).</p>
        <table className="text-left text-sm"><thead><tr><th>Metric</th><th>RL policy</th><th>Buy and hold</th></tr></thead>
          <tbody>{([
            ["Net return", "net_return", pct], ["Annualized Sharpe", "sharpe", number], ["Maximum drawdown", "max_drawdown", pct],
            ["Turnover / initial equity", "turnover", number], ["Fees", "fees", number],
            ["Spread cost", "spread_cost", number], ["Slippage cost", "slippage_cost", number],
          ] as const).map(([label,key,format]) => <tr key={key}><th>{label}</th>{[report.policy, report.benchmark].map((s,i) =>
            <td key={i}>{s[key] === null ? "Undefined" : format(s[key])}</td>)}</tr>)}</tbody></table>
        <details><summary className="cursor-pointer">Walk-forward results</summary>
          <ul>{report.folds.map(fold => <li key={fold.start}>{fold.start} to {fold.end} · policy Sharpe {number(
            fold.candidates.find(c => c.drawdown_weight === report.drawdown_weight)?.sharpe ?? null
          )} · forecast MAE {pct(fold.forecast_mae)} (zero forecast {pct(fold.zero_forecast_mae)})</li>)}</ul>
        </details>
        <div className="flex flex-wrap gap-4">{[["result.json","Run report"],["policy_ledger.csv","Policy ledger"],
          ["benchmark_ledger.csv","Benchmark ledger"],["daily_records.csv","Daily signals"],["bars.csv","Price snapshot"]].map(
          ([file,label]) => <a key={file} className="underline" href={api + "/api/evaluations/" + report.run_id + "/" + file}>{label}</a>)}</div>
      </section>}
    </details>
  );
}

