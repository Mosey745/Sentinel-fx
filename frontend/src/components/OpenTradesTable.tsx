import type { Trade } from "../types";

type Props = {
  trades: Trade[];
  onCloseTrade: (tradeId: string) => Promise<void>;
  closingTradeId?: string | null;
};

export function OpenTradesTable({ trades, onCloseTrade, closingTradeId }: Props) {
  if (!trades.length) {
    return <div className="rounded-2xl bg-white/4 p-4 text-sm text-slate-400">No trades have been recorded yet.</div>;
  }

  return (
    <div className="overflow-x-auto">
      <table className="min-w-full text-left text-sm">
        <thead className="text-slate-400">
          <tr>
            <th className="pb-3">Symbol</th>
            <th className="pb-3">Side</th>
            <th className="pb-3">Status</th>
            <th className="pb-3">Mode</th>
            <th className="pb-3">Qty</th>
            <th className="pb-3">Entry</th>
            <th className="pb-3">Exit</th>
            <th className="pb-3">SL</th>
            <th className="pb-3">TP</th>
            <th className="pb-3">P/L</th>
            <th className="pb-3">AI</th>
            <th className="pb-3 text-right">Action</th>
          </tr>
        </thead>
        <tbody>
          {trades.map((trade) => (
            <tr key={trade.id} className="border-t border-white/6 text-slate-100">
              <td className="py-3">{trade.symbol}</td>
              <td className={trade.side === "buy" ? "py-3 text-mint" : "py-3 text-coral"}>{trade.side.toUpperCase()}</td>
              <td className="py-3">{trade.status.toUpperCase()}</td>
              <td className="py-3">{trade.mode.toUpperCase()}</td>
              <td className="py-3">{trade.quantity.toFixed(2)}</td>
              <td className="py-3">{trade.entry_price.toFixed(5)}</td>
              <td className="py-3">{trade.exit_price ? trade.exit_price.toFixed(5) : "-"}</td>
              <td className="py-3">{trade.stop_loss.toFixed(5)}</td>
              <td className="py-3">{trade.take_profit.toFixed(5)}</td>
              <td className={trade.pnl !== undefined && trade.pnl !== null && trade.pnl >= 0 ? "py-3 text-mint" : "py-3 text-coral"}>
                {trade.pnl !== undefined && trade.pnl !== null ? trade.pnl.toFixed(2) : "-"}
              </td>
              <td className="py-3">{trade.ai_confidence ? `${(trade.ai_confidence * 100).toFixed(0)}%` : "-"}</td>
              <td className="py-3 text-right">
                {trade.status === "open" || trade.status === "partial" ? (
                  <button
                    className="rounded-xl border border-coral/30 bg-coral/10 px-3 py-2 text-xs font-medium text-coral transition hover:bg-coral/15 disabled:opacity-50"
                    onClick={() => void onCloseTrade(trade.id)}
                    disabled={closingTradeId === trade.id}
                  >
                    {closingTradeId === trade.id ? "Closing..." : "Close"}
                  </button>
                ) : (
                  <span className="text-slate-500">Closed</span>
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
