import type { Prediction, Signal } from "../types";

type Props = {
  signals: Signal[];
  predictions: Prediction[];
};

export function SignalTable({ signals, predictions }: Props) {
  return (
    <div className="grid gap-4 lg:grid-cols-2">
      <div className="rounded-2xl bg-white/4 p-4">
        <div className="mb-3 text-sm font-medium text-white">Latest Signals</div>
        <div className="space-y-3">
          {signals.map((signal) => (
            <div key={signal.id} className="rounded-2xl border border-white/8 bg-white/4 p-3">
              <div className="flex items-center justify-between">
                <span className="font-medium text-white">
                  {signal.symbol} {signal.timeframe}
                </span>
                <span className={signal.signal_type === "buy" ? "text-mint" : "text-coral"}>
                  {signal.signal_type.toUpperCase()}
                </span>
              </div>
              <div className="mt-2 text-sm text-slate-400">
                Confidence {(signal.confidence * 100).toFixed(1)}%
              </div>
            </div>
          ))}
        </div>
      </div>
      <div className="rounded-2xl bg-white/4 p-4">
        <div className="mb-3 text-sm font-medium text-white">AI Decisions</div>
        <div className="space-y-3">
          {predictions.map((prediction) => (
            <div key={prediction.id} className="rounded-2xl border border-white/8 bg-white/4 p-3">
              <div className="flex items-center justify-between">
                <span className="font-medium text-white">{prediction.label.toUpperCase()}</span>
                <span className="text-cyan">{(prediction.probability * 100).toFixed(1)}%</span>
              </div>
              <div className="mt-2 text-sm text-slate-400">
                Confidence {(prediction.confidence * 100).toFixed(1)}%
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

