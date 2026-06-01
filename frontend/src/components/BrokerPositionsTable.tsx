import type { BrokerPosition } from "../types";

type Props = {
  positions: BrokerPosition[];
};

export function BrokerPositionsTable({ positions }: Props) {
  if (!positions.length) {
    return <div className="rounded-2xl bg-white/4 p-4 text-sm text-slate-400">No broker positions are currently open.</div>;
  }

  return (
    <div className="overflow-x-auto">
      <table className="min-w-full text-left text-sm">
        <thead className="text-slate-400">
          <tr>
            <th className="pb-3">Ticket</th>
            <th className="pb-3">Symbol</th>
            <th className="pb-3">Side</th>
            <th className="pb-3">Volume</th>
            <th className="pb-3">Open</th>
            <th className="pb-3">Current</th>
            <th className="pb-3">P/L</th>
            <th className="pb-3">SL / TP</th>
          </tr>
        </thead>
        <tbody>
          {positions.map((position) => (
            <tr key={position.ticket} className="border-t border-white/6 text-slate-100">
              <td className="py-3">{position.ticket}</td>
              <td className="py-3">{position.symbol}</td>
              <td className={position.type === 0 ? "py-3 text-mint" : "py-3 text-coral"}>
                {position.type === 0 ? "BUY" : "SELL"}
              </td>
              <td className="py-3">{position.volume.toFixed(2)}</td>
              <td className="py-3">{position.price_open.toFixed(5)}</td>
              <td className="py-3">{position.price_current.toFixed(5)}</td>
              <td className={position.profit >= 0 ? "py-3 text-mint" : "py-3 text-coral"}>{position.profit.toFixed(2)}</td>
              <td className="py-3">
                {position.sl.toFixed(5)} / {position.tp.toFixed(5)}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
