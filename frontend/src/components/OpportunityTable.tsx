import type { Opportunity } from "../types";

type Props = {
  opportunities: Opportunity[];
  selectedSymbol: string;
  onSelectSymbol: (symbol: string) => void;
};

export function OpportunityTable({ opportunities, selectedSymbol, onSelectSymbol }: Props) {
  if (!opportunities.length) {
    return <div className="rounded-lg bg-white/4 p-4 text-sm text-slate-400">No AI-approved opportunities across the watchlist right now.</div>;
  }

  return (
    <div className="overflow-x-auto">
      <table className="min-w-full text-left text-sm">
        <thead className="text-slate-400">
          <tr>
            <th className="pb-3">Rank</th>
            <th className="pb-3">Pair</th>
            <th className="pb-3">Signal</th>
            <th className="pb-3">Score</th>
            <th className="pb-3">AI Prob.</th>
            <th className="pb-3">Trend</th>
            <th className="pb-3">Entry</th>
            <th className="pb-3">SL / TP</th>
          </tr>
        </thead>
        <tbody>
          {opportunities.map((item, index) => (
            <tr
              key={`${item.symbol}-${item.timeframe}`}
              className={`border-t border-white/6 text-slate-100 ${item.symbol === selectedSymbol ? "bg-cyan/8" : ""}`}
            >
              <td className="py-3">{index + 1}</td>
              <td className="py-3">
                <button className="font-semibold text-cyan hover:text-white" onClick={() => onSelectSymbol(item.symbol)}>
                  {item.symbol}
                </button>
              </td>
              <td className={item.signal === "buy" ? "py-3 text-mint" : "py-3 text-coral"}>{item.signal.toUpperCase()}</td>
              <td className="py-3">{(item.rank_score * 100).toFixed(1)}%</td>
              <td className="py-3">{(item.ai_probability * 100).toFixed(1)}%</td>
              <td className="py-3">{item.trend}</td>
              <td className="py-3">{item.entry_price.toFixed(5)}</td>
              <td className="py-3">
                {item.stop_loss.toFixed(5)} / {item.take_profit.toFixed(5)}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
