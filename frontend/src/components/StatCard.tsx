import type { ReactNode } from "react";

type StatCardProps = {
  label: string;
  value: string;
  change?: string;
  icon: ReactNode;
};

export function StatCard({ label, value, change, icon }: StatCardProps) {
  return (
    <div className="rounded-3xl border border-white/8 bg-white/5 p-4">
      <div className="flex items-center justify-between">
        <span className="text-sm text-slate-400">{label}</span>
        <div className="text-cyan">{icon}</div>
      </div>
      <div className="mt-3 text-2xl font-semibold text-white">{value}</div>
      {change ? <div className="mt-1 text-sm text-slate-400">{change}</div> : null}
    </div>
  );
}

