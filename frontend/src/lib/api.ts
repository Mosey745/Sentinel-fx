import type { BrokerPosition, Opportunity, SummaryResponse, Trade, TradeSyncResponse } from "../types";

const CONFIGURED_API_BASE = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000/api/v1";
const CONFIGURED_WS_BASE = import.meta.env.VITE_WS_BASE_URL ?? "ws://localhost:8000/ws";
const OPERATOR_API_KEY = import.meta.env.VITE_OPERATOR_API_KEY ?? "";

function isLoopbackHost(hostname: string): boolean {
  return hostname === "localhost" || hostname === "127.0.0.1" || hostname === "::1";
}

function resolveApiBase(): string {
  const configured = new URL(CONFIGURED_API_BASE);
  if (typeof window === "undefined" || isLoopbackHost(window.location.hostname) || !isLoopbackHost(configured.hostname)) {
    return CONFIGURED_API_BASE;
  }
  configured.hostname = window.location.hostname;
  return configured.toString().replace(/\/$/, "");
}

function resolveWsBase(): string {
  const configured = new URL(CONFIGURED_WS_BASE);
  if (typeof window === "undefined" || isLoopbackHost(window.location.hostname) || !isLoopbackHost(configured.hostname)) {
    return CONFIGURED_WS_BASE;
  }
  configured.hostname = window.location.hostname;
  configured.protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
  return configured.toString().replace(/\/$/, "");
}

const API_BASE = resolveApiBase();
const WS_BASE = resolveWsBase();

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...(OPERATOR_API_KEY ? { "X-API-Key": OPERATOR_API_KEY } : {}),
      ...init?.headers,
    },
    ...init,
  });

  if (!response.ok) {
    const detail = await response.text();
    throw new Error(detail || `Request failed with ${response.status}`);
  }

  return response.json() as Promise<T>;
}

export const api = {
  getSummary: () => request<SummaryResponse>("/system/summary"),
  sendTelegramTest: () => request<{ delivered: boolean }>("/system/telegram-test", { method: "POST" }),
  getSymbols: () => request<string[]>("/market/symbols"),
  getOpportunities: (timeframe = "M15") => request<Opportunity[]>(`/analysis/scan?timeframe=${encodeURIComponent(timeframe)}`),
  getTrades: () => request<Trade[]>("/trades"),
  getBrokerPositions: () => request<BrokerPosition[]>("/trades/broker/positions"),
  syncTrades: () => request<TradeSyncResponse>("/trades/sync", { method: "POST" }),
  closeTrade: (tradeId: string, reason = "dashboard_close") =>
    request<Trade>(`/trades/${tradeId}/close`, {
      method: "POST",
      body: JSON.stringify({ reason }),
    }),
  autoTrade: (symbol: string, timeframe: string) =>
    request<Trade>(`/trades/auto?symbol=${encodeURIComponent(symbol)}&timeframe=${encodeURIComponent(timeframe)}`, {
      method: "POST",
    }),
  autoBestTrade: (timeframe: string) =>
    request<Trade>(`/trades/auto-best?timeframe=${encodeURIComponent(timeframe)}`, {
      method: "POST",
    }),
};

export function wsChannelUrl(channel: string): string {
  const url = new URL(`${WS_BASE}/${channel}`);
  if (OPERATOR_API_KEY) {
    url.searchParams.set("api_key", OPERATOR_API_KEY);
  }
  return url.toString();
}
