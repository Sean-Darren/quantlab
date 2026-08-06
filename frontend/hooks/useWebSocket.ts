"use client";

import { useCallback, useRef, type MutableRefObject } from "react";
import { useSimulationStore } from "@/store/simulationStore";
import type { SimulationConfig, SimulationWsMessage } from "@/types/trading";
import { isSimulationTick } from "@/types/trading";

const WS_URL =
  process.env.NEXT_PUBLIC_WS_URL ?? "ws://localhost:8000/ws/simulate";

function closeSocket(wsRef: MutableRefObject<WebSocket | null>) {
  const existing = wsRef.current;
  if (!existing) return;
  existing.onclose = null;
  existing.onerror = null;
  existing.onmessage = null;
  existing.onopen = null;
  existing.close();
  wsRef.current = null;
}

export function useSimulationWebSocket() {
  const wsRef = useRef<WebSocket | null>(null);
  const { reset, setStatus, setConfig, appendTick, setCompleted } =
    useSimulationStore();

  const stop = useCallback(() => {
    closeSocket(wsRef);
    setStatus("idle");
  }, [setStatus]);

  const start = useCallback(
    (config: SimulationConfig) => {
      closeSocket(wsRef);
      reset();
      setConfig(config);
      setStatus("connecting");

      const ws = new WebSocket(WS_URL);
      wsRef.current = ws;

      ws.onopen = () => {
        if (wsRef.current !== ws) return;
        setStatus("running");
        ws.send(
          JSON.stringify({
            ticker: config.ticker,
            start_date: config.start_date,
            end_date: config.end_date,
            strategy: config.strategy,
            speed: config.speed,
            sentiment_every: config.sentiment_every ?? 50,
          }),
        );
      };

      ws.onmessage = (ev) => {
        if (wsRef.current !== ws) return;
        let msg: SimulationWsMessage;
        try {
          msg = JSON.parse(ev.data) as SimulationWsMessage;
        } catch {
          setStatus("error", "Invalid message from simulation server");
          return;
        }
        if (isSimulationTick(msg)) {
          appendTick(msg);
          return;
        }
        if ("status" in msg && msg.status === "COMPLETED") {
          setCompleted(msg.session_id);
          closeSocket(wsRef);
          return;
        }
        if ("error" in msg) {
          setStatus("error", msg.error);
          closeSocket(wsRef);
        }
      };

      ws.onerror = () => {
        if (wsRef.current !== ws) return;
        setStatus("error", "WebSocket connection failed");
      };
      ws.onclose = () => {
        if (wsRef.current === ws) wsRef.current = null;
      };
    },
    [appendTick, reset, setCompleted, setConfig, setStatus],
  );

  return { start, stop };
}
