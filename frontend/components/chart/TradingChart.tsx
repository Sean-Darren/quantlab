"use client";

import { useEffect, useRef } from "react";
import {
  createChart,
  type IChartApi,
  type ISeriesApi,
  type ISeriesMarkersPluginApi,
  type CandlestickData,
  type LineData,
  type SeriesMarker,
  type Time,
  ColorType,
  CandlestickSeries,
  LineSeries,
  createSeriesMarkers,
} from "lightweight-charts";
import { useSimulationStore } from "@/store/simulationStore";

function applyTicksToChart(
  ticks: ReturnType<typeof useSimulationStore.getState>["ticks"],
  candles: ISeriesApi<"Candlestick">,
  sma10: ISeriesApi<"Line">,
  sma30: ISeriesApi<"Line">,
  markersApi: ISeriesMarkersPluginApi<Time> | null,
  chart: IChartApi | null,
) {
  if (ticks.length === 0) return;

  const candleData: CandlestickData<Time>[] = ticks.map((t) => ({
    time: t.timestamp as Time,
    open: t.open,
    high: t.high,
    low: t.low,
    close: t.close,
  }));
  const line10: LineData<Time>[] = ticks.map((t) => ({
    time: t.timestamp as Time,
    value: t.indicators.sma_10,
  }));
  const line30: LineData<Time>[] = ticks.map((t) => ({
    time: t.timestamp as Time,
    value: t.indicators.sma_30,
  }));

  candles.setData(candleData);
  sma10.setData(line10);
  sma30.setData(line30);

  const markers: SeriesMarker<Time>[] = ticks
    .filter(
      (t) => t.execution.action === "BUY" || t.execution.action === "SELL",
    )
    .map((t) => ({
      time: t.timestamp as Time,
      position: t.execution.action === "BUY" ? "belowBar" : "aboveBar",
      color: t.execution.action === "BUY" ? "#3dd68c" : "#f07178",
      shape: t.execution.action === "BUY" ? "arrowUp" : "arrowDown",
      text: t.execution.action,
    }));
  markersApi?.setMarkers(markers);
  chart?.timeScale().fitContent();
}

export function TradingChart() {
  const containerRef = useRef<HTMLDivElement>(null);
  const chartRef = useRef<IChartApi | null>(null);
  const candleRef = useRef<ISeriesApi<"Candlestick"> | null>(null);
  const sma10Ref = useRef<ISeriesApi<"Line"> | null>(null);
  const sma30Ref = useRef<ISeriesApi<"Line"> | null>(null);
  const markersRef = useRef<ISeriesMarkersPluginApi<Time> | null>(null);
  const ticks = useSimulationStore((s) => s.ticks);

  useEffect(() => {
    if (!containerRef.current) return;
    const chart = createChart(containerRef.current, {
      layout: {
        background: { type: ColorType.Solid, color: "#14151a" },
        textColor: "#9a9ab0",
      },
      grid: {
        vertLines: { color: "rgba(255,255,255,0.06)" },
        horzLines: { color: "rgba(255,255,255,0.06)" },
      },
      width: containerRef.current.clientWidth,
      height: 420,
    });
    const candles = chart.addSeries(CandlestickSeries, {
      upColor: "#3dd68c",
      downColor: "#f07178",
      borderVisible: false,
      wickUpColor: "#3dd68c",
      wickDownColor: "#f07178",
    });
    const sma10 = chart.addSeries(LineSeries, {
      color: "#8689b1",
      lineWidth: 2,
    });
    const sma30 = chart.addSeries(LineSeries, {
      color: "#c8c9dc",
      lineWidth: 2,
    });

    chartRef.current = chart;
    candleRef.current = candles;
    sma10Ref.current = sma10;
    sma30Ref.current = sma30;
    markersRef.current = createSeriesMarkers(candles, []);

    const currentTicks = useSimulationStore.getState().ticks;
    applyTicksToChart(
      currentTicks,
      candles,
      sma10,
      sma30,
      markersRef.current,
      chart,
    );

    const ro = new ResizeObserver(() => {
      if (containerRef.current)
        chart.applyOptions({ width: containerRef.current.clientWidth });
    });
    ro.observe(containerRef.current);

    return () => {
      ro.disconnect();
      markersRef.current = null;
      chart.remove();
      chartRef.current = null;
      candleRef.current = null;
      sma10Ref.current = null;
      sma30Ref.current = null;
    };
  }, []);

  useEffect(() => {
    const candles = candleRef.current;
    const sma10 = sma10Ref.current;
    const sma30 = sma30Ref.current;
    if (!candles || !sma10 || !sma30 || ticks.length === 0) return;

    applyTicksToChart(
      ticks,
      candles,
      sma10,
      sma30,
      markersRef.current,
      chartRef.current,
    );
  }, [ticks]);

  return (
    <div
      ref={containerRef}
      className="min-h-[420px] w-full min-w-0 rounded-2xl border border-[var(--color-border)] bg-[var(--color-surface)]"
    />
  );
}
