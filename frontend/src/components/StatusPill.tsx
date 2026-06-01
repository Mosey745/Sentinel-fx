type StatusPillProps = {
  label: string;
  tone: "green" | "cyan" | "amber" | "red" | "slate";
};

const toneMap: Record<StatusPillProps["tone"], string> = {
  green: "bg-mint/15 text-mint ring-mint/30",
  cyan: "bg-cyan/15 text-cyan ring-cyan/30",
  amber: "bg-amber/15 text-amber ring-amber/30",
  red: "bg-coral/15 text-coral ring-coral/30",
  slate: "bg-white/5 text-slate-300 ring-white/10",
};

export function StatusPill({ label, tone }: StatusPillProps) {
  return <span className={`rounded-full px-3 py-1 text-xs font-medium ring-1 ${toneMap[tone]}`}>{label}</span>;
}

