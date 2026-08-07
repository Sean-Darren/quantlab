const API_BASE = process.env.NEXT_PUBLIC_API_URL;

import type { PersistedTrade, SimulationSession } from "@/types/trading";

export async function fetchSessions(limit = 20): Promise<SimulationSession[]> {
  const r = await fetch(`${API_BASE}/api/sessions?limit=${limit}`);

  if (!r.ok) {
    throw new Error(await r.text());
  }

  const data = await r.json();

  return data.sessions ?? [];
}

export async function fetchSessionTrades(
  sessionId: string,
): Promise<PersistedTrade[]> {
  const r = await fetch(`${API_BASE}/api/sessions/${sessionId}/trades`);

  if (!r.ok) {
    throw new Error(await r.text());
  }

  const data = await r.json();

  return data.trades ?? [];
}
