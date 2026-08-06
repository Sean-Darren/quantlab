"use client";

import { useCallback, useRef } from "react";
import { useSimulationStore } from "@/store/simulationStore";
import type { SimulationConfig, SimulationWsMessage } from "@/types/trading";
import { isSimulationTick } from "@/types/trading";

const WS_URL = process.env.NEXT_PUBLIC_WS_URL;

export function useSimulationWebSocket() {
  const wsRef = useRef<WebSocket | null>(null);

  const { reset, setStatus, setConfig, appendTick, setCompleted } =
    useSimulationStore();

  const stop = useCallback(() => {
    wsRef.current?.close();
    wsRef.current = null;
    setStatus("idle");
  }, [setStatus]);

  const start = useCallback(
    (config: SimulationConfig) => {
      stop();
      reset();
      setConfig(config);
      setStatus("connecting");

      if (!WS_URL) {
        setStatus("idle");
        console.error("Missing NEXT_PUBLIC_WS_URL environment variable");
        return;
      }

      const ws = new WebSocket(WS_URL);

      ws.onopen = () => {
        setStatus("running");

        ws.send(
          JSON.stringify({
            ticker: config.ticker,
            start_date: config.start_date,
            end_date: config.end_date,
            strategy: config.strategy,
            speed: config.speed,
            sentiment_every: config.sentiment_every ?? 5,
          }),
        );

        ws.onmessage = (ev) => {
          const msg = JSON.parse(ev.data) as SimulationWsMessage;
          if (isSimulationTick(msg)) {
            appendTick(msg);
            return;
          }

          if ("status" in msg && msg.status === "COMPLETED") {
            setCompleted(msg.session_id);
            ws.close();
            return;
          }

          if ("error" in msg) {
            setStatus("error", msg.error);
            ws.close();
          }
        };
        ws.onerror = () => setStatus("error", "WebSocket connection failed");

        ws.onclose = () => {
          wsRef.current = null;
        };
      };
    },
    [appendTick, reset, setCompleted, setConfig, setStatus, stop],
  );
}
