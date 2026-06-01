import { Activity, Bot, CandlestickChart, ShieldAlert, Wallet } from "lucide-react";
import { useEffect, useState } from "react";
import { BrokerPositionsTable } from "./components/BrokerPositionsTable";
import { OpenTradesTable } from "./components/OpenTradesTable";
import { OpportunityTable } from "./components/OpportunityTable";
import { Panel } from "./components/Panel";
import { SignalTable } from "./components/SignalTable";
import { StatCard } from "./components/StatCard";
import { StatusPill } from "./components/StatusPill";
import { TradingViewPanel } from "./components/TradingViewPanel";
import { useWebSocket } from "./hooks/useWebSocket";
import { api, wsChannelUrl } from "./lib/api";
import type { BrokerPosition, Opportunity, SummaryResponse, Tick, Trade, TradeSyncResponse } from "./types";

const fallbackSummary: SummaryResponse = {
  bot_status: "loading",
  connection: { mt5_connected: false, paper_trading: true },
  account: { balance: 0, equity: 0, profit: 0 },
  risk: { daily_pnl: 0, consecutive_losses: 0, shutdown_triggered: false },
  open_trades: [],
  latest_signals: [],
  latest_predictions: [],
};

export default function App() {
  const [summary, setSummary] = useState<SummaryResponse>(fallbackSummary);
  const [trades, setTrades] = useState<Trade[]>([]);
  const [positions, setPositions] = useState<BrokerPosition[]>([]);
  const [opportunities, setOpportunities] = useState<Opportunity[]>([]);
  const [watchlist, setWatchlist] = useState<string[]>(["EURUSD"]);
  const [symbol, setSymbol] = useState("EURUSD");
  const [timeframe] = useState("M15");
  const [loadingTrade, setLoadingTrade] = useState(false);
  const [loadingBestTrade, setLoadingBestTrade] = useState(false);
  const [syncing, setSyncing] = useState(false);
  const [testingTelegram, setTestingTelegram] = useState(false);
  const [closingTradeId, setClosingTradeId] = useState<string | null>(null);
  const [statusMessage, setStatusMessage] = useState<string>("Connecting to backend...");
  const [lastSync, setLastSync] = useState<TradeSyncResponse | null>(null);
  const { data: tickPayload, connected } = useWebSocket<{ type: string; data: Tick }>(wsChannelUrl("ticks"));

  useEffect(() => {
    const load = async () => {
      try {
        const [summaryResponse, tradeResponse, brokerPositions, opportunityResponse, symbolResponse] = await Promise.all([
          api.getSummary(),
          api.getTrades(),
          api.getBrokerPositions(),
          api.getOpportunities(timeframe),
          api.getSymbols(),
        ]);
        setSummary(summaryResponse);
        setTrades(tradeResponse);
        setPositions(brokerPositions);
        setOpportunities(opportunityResponse);
        setWatchlist(symbolResponse);
        if (opportunityResponse.length && !opportunityResponse.some((item) => item.symbol === symbol)) {
          setSymbol(opportunityResponse[0].symbol);
        }
        setStatusMessage("Backend connected.");
      } catch (error) {
        const message = error instanceof Error ? error.message : "Unknown dashboard error";
        setStatusMessage(`Backend request failed: ${message}`);
      }
    };

    void load();
    const timer = window.setInterval(() => void load(), 10000);
    return () => window.clearInterval(timer);
  }, [symbol, timeframe]);

  const latestTick = tickPayload?.data;

  const handleAutoTrade = async () => {
    setLoadingTrade(true);
    try {
      const trade = await api.autoTrade(symbol, timeframe);
      setTrades((current) => [trade, ...current]);
      setStatusMessage(`Auto trade submitted for ${trade.symbol} ${trade.side.toUpperCase()}.`);
      const [summaryResponse, brokerPositions, opportunityResponse] = await Promise.all([
        api.getSummary(),
        api.getBrokerPositions(),
        api.getOpportunities(timeframe),
      ]);
      setSummary(summaryResponse);
      setPositions(brokerPositions);
      setOpportunities(opportunityResponse);
    } catch (error) {
      const message = error instanceof Error ? error.message : "Unknown auto-trade error";
      setStatusMessage(`Auto trade failed: ${message}`);
    } finally {
      setLoadingTrade(false);
    }
  };

  const handleAutoBestTrade = async () => {
    setLoadingBestTrade(true);
    try {
      const trade = await api.autoBestTrade(timeframe);
      setTrades((current) => [trade, ...current]);
      setSymbol(trade.symbol);
      const [summaryResponse, brokerPositions, opportunityResponse] = await Promise.all([
        api.getSummary(),
        api.getBrokerPositions(),
        api.getOpportunities(timeframe),
      ]);
      setSummary(summaryResponse);
      setPositions(brokerPositions);
      setOpportunities(opportunityResponse);
      setStatusMessage(`Best-ranked trade submitted for ${trade.symbol} ${trade.side.toUpperCase()}.`);
    } catch (error) {
      const message = error instanceof Error ? error.message : "Unknown best-trade error";
      setStatusMessage(`Best-ranked trade failed: ${message}`);
    } finally {
      setLoadingBestTrade(false);
    }
  };

  const handleSyncTrades = async () => {
    setSyncing(true);
    try {
      const result = await api.syncTrades();
      setLastSync(result);
      const [summaryResponse, tradeResponse, brokerPositions, opportunityResponse] = await Promise.all([
        api.getSummary(),
        api.getTrades(),
        api.getBrokerPositions(),
        api.getOpportunities(timeframe),
      ]);
      setSummary(summaryResponse);
      setTrades(tradeResponse);
      setPositions(brokerPositions);
      setOpportunities(opportunityResponse);
      setStatusMessage(
        `Sync complete. synced=${result.synced} updated=${result.updated} closed=${result.closed} partial=${result.partial}`,
      );
    } catch (error) {
      const message = error instanceof Error ? error.message : "Unknown sync error";
      setStatusMessage(`Trade sync failed: ${message}`);
    } finally {
      setSyncing(false);
    }
  };

  const handleCloseTrade = async (tradeId: string) => {
    setClosingTradeId(tradeId);
    try {
      const trade = await api.closeTrade(tradeId);
      setTrades((current) => current.map((item) => (item.id === trade.id ? trade : item)));
      const [summaryResponse, brokerPositions, opportunityResponse] = await Promise.all([
        api.getSummary(),
        api.getBrokerPositions(),
        api.getOpportunities(timeframe),
      ]);
      setSummary(summaryResponse);
      setPositions(brokerPositions);
      setOpportunities(opportunityResponse);
      setStatusMessage(`Trade ${trade.symbol} ${trade.side.toUpperCase()} closed.`);
    } catch (error) {
      const message = error instanceof Error ? error.message : "Unknown close error";
      setStatusMessage(`Close failed: ${message}`);
    } finally {
      setClosingTradeId(null);
    }
  };

  const handleTelegramTest = async () => {
    setTestingTelegram(true);
    try {
      const result = await api.sendTelegramTest();
      setStatusMessage(result.delivered ? "Telegram test sent." : "Telegram is not configured yet.");
    } catch (error) {
      const message = error instanceof Error ? error.message : "Unknown Telegram test error";
      setStatusMessage(`Telegram test failed: ${message}`);
    } finally {
      setTestingTelegram(false);
    }
  };

  return (
    <div className="mx-auto flex min-h-screen max-w-7xl flex-col gap-6 px-4 py-6 md:px-6 lg:px-8">
      <header className="rounded-[2rem] border border-white/8 bg-white/5 p-6 shadow-glow backdrop-blur">
        <div className="flex flex-col gap-5 lg:flex-row lg:items-center lg:justify-between">
          <div>
            <div className="mb-3 flex flex-wrap items-center gap-3">
              <StatusPill
                label={summary.bot_status === "running" ? "Bot Running" : summary.bot_status}
                tone={summary.bot_status === "running" ? "green" : "amber"}
              />
              <StatusPill
                label={summary.connection.paper_trading ? "Paper Mode" : "Live Mode"}
                tone={summary.connection.paper_trading ? "cyan" : "amber"}
              />
              <StatusPill
                label={connected ? "WebSocket Live" : "WebSocket Reconnecting"}
                tone={connected ? "green" : "red"}
              />
            </div>
            <h1 className="text-3xl font-semibold tracking-tight text-white">Sentinel FX Control Center</h1>
            <p className="mt-2 max-w-3xl text-sm text-slate-300">
              Multi-factor forex automation with AI trade gating, institutional risk controls, and a live operator dashboard.
            </p>
          </div>
          <button
            className="rounded-2xl border border-cyan/25 bg-cyan/10 px-5 py-3 text-sm font-medium text-cyan transition hover:bg-cyan/15 disabled:opacity-60"
            onClick={() => void handleAutoTrade()}
            disabled={loadingTrade}
          >
            {loadingTrade ? "Submitting..." : `Trade ${symbol}`}
          </button>
          <select
            className="rounded-2xl border border-white/12 bg-white/6 px-4 py-3 text-sm font-medium text-white outline-none"
            value={symbol}
            onChange={(event) => setSymbol(event.target.value)}
          >
            {watchlist.map((item) => (
              <option key={item} value={item} className="bg-steel text-white">
                {item}
              </option>
            ))}
          </select>
          <button
            className="rounded-2xl border border-mint/25 bg-mint/10 px-5 py-3 text-sm font-medium text-mint transition hover:bg-mint/15 disabled:opacity-60"
            onClick={() => void handleAutoBestTrade()}
            disabled={loadingBestTrade}
          >
            {loadingBestTrade ? "Scanning..." : "Trade Best Ranked Pair"}
          </button>
        </div>
        <div className="mt-4 flex flex-col gap-3 border-t border-white/8 pt-4 text-sm text-slate-300 md:flex-row md:items-center md:justify-between">
          <div>{statusMessage}</div>
          <div className="flex flex-wrap items-center gap-3">
            {lastSync ? (
              <span className="rounded-full border border-white/10 bg-white/5 px-3 py-1 text-xs text-slate-300">
                Last sync: {lastSync.closed} closed / {lastSync.partial} partial
              </span>
            ) : null}
            <button
              className="rounded-2xl border border-white/12 bg-white/6 px-4 py-2 text-sm font-medium text-white transition hover:bg-white/10 disabled:opacity-50"
              onClick={() => void handleSyncTrades()}
              disabled={syncing}
            >
              {syncing ? "Syncing..." : "Sync Trades"}
            </button>
          </div>
        </div>
      </header>

      <section className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        <StatCard label="Balance" value={`$${summary.account.balance.toFixed(2)}`} change="Broker account balance" icon={<Wallet size={18} />} />
        <StatCard label="Equity" value={`$${summary.account.equity.toFixed(2)}`} change={`Profit ${summary.account.profit.toFixed(2)}`} icon={<Activity size={18} />} />
        <StatCard label="Daily PnL" value={`$${summary.risk.daily_pnl.toFixed(2)}`} change={`Loss streak ${summary.risk.consecutive_losses}`} icon={<ShieldAlert size={18} />} />
        <StatCard
          label={`${symbol} Tick`}
          value={latestTick ? `${latestTick.bid.toFixed(5)} / ${latestTick.ask.toFixed(5)}` : "Waiting..."}
          change={latestTick ? `Spread ${latestTick.spread.toFixed(5)}` : "Streaming from backend"}
          icon={<CandlestickChart size={18} />}
        />
      </section>

      <div className="grid gap-6 xl:grid-cols-[1.4fr_1fr]">
        <Panel title="Market Visualization" subtitle="TradingView chart with multi-study overlay">
          <TradingViewPanel symbol={symbol} />
        </Panel>
        <Panel
          title="System Telemetry"
          subtitle="Execution posture and infrastructure state"
          action={<Bot className="text-cyan" size={18} />}
        >
          <div className="grid gap-3 sm:grid-cols-2">
            <div className="rounded-2xl bg-white/4 p-4">
              <div className="text-sm text-slate-400">MT5 Connectivity</div>
              <div className="mt-2 text-lg font-semibold text-white">
                {summary.connection.mt5_connected ? "Connected" : "Disconnected"}
              </div>
            </div>
            <div className="rounded-2xl bg-white/4 p-4">
              <div className="text-sm text-slate-400">Risk Lock</div>
              <div className="mt-2 text-lg font-semibold text-white">
                {summary.risk.shutdown_triggered ? "Engaged" : "Clear"}
              </div>
            </div>
            <div className="rounded-2xl bg-white/4 p-4">
              <div className="text-sm text-slate-400">Open Trades</div>
              <div className="mt-2 text-lg font-semibold text-white">{summary.open_trades.length}</div>
            </div>
            <div className="rounded-2xl bg-white/4 p-4">
              <div className="text-sm text-slate-400">Signal Queue</div>
              <div className="mt-2 text-lg font-semibold text-white">{summary.latest_signals.length}</div>
            </div>
          </div>
          <div className="mt-4">
            <button
              className="rounded-2xl border border-cyan/25 bg-cyan/10 px-4 py-2 text-sm font-medium text-cyan transition hover:bg-cyan/15 disabled:opacity-50"
              onClick={() => void handleTelegramTest()}
              disabled={testingTelegram}
            >
              {testingTelegram ? "Testing Telegram..." : "Send Telegram Test"}
            </button>
          </div>
        </Panel>
      </div>

      <Panel title="Watchlist Scanner" subtitle="AI-approved opportunities ranked across the configured forex pairs">
        <OpportunityTable opportunities={opportunities} selectedSymbol={symbol} onSelectSymbol={setSymbol} />
      </Panel>

      <Panel title="Execution Book" subtitle="Open and recent trades tracked by the backend">
        <OpenTradesTable trades={trades} onCloseTrade={handleCloseTrade} closingTradeId={closingTradeId} />
      </Panel>

      <Panel title="Broker Positions" subtitle="Direct MT5 open positions currently visible from the terminal">
        <BrokerPositionsTable positions={positions} />
      </Panel>

      <Panel title="Signal Intelligence" subtitle="Model-filtered trade opportunities and recent AI decisions">
        <SignalTable signals={summary.latest_signals} predictions={summary.latest_predictions} />
      </Panel>
    </div>
  );
}
