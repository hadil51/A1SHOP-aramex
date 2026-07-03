const STATUS_COLORS: Record<string, string> = {
  PAID: "bg-emerald-500/20 text-emerald-300 border-emerald-500/30",
  PENDING: "bg-slate-500/20 text-slate-300 border-slate-500/30",
  PAID_VARIANCE: "bg-amber-500/20 text-amber-300 border-amber-500/30",
  PAID_DUPLICATE_FLAG: "bg-red-500/20 text-red-300 border-red-500/30",
  RETURNED_NO_PAYMENT: "bg-violet-500/20 text-violet-300 border-violet-500/30",
};

const STATUS_LABELS: Record<string, string> = {
  RETURNED_NO_PAYMENT: "Returned — No Payment Expected",
};

export function StatusBadge({ status }: { status: string }) {
  const cls = STATUS_COLORS[status] || STATUS_COLORS.PENDING;
  const label = STATUS_LABELS[status] || status.replace(/_/g, " ");
  return (
    <span className={`inline-flex px-2 py-0.5 rounded border text-xs font-medium ${cls}`}>
      {label}
    </span>
  );
}

export function KpiCard({
  label,
  value,
  sub,
  accent,
}: {
  label: string;
  value: string | number;
  sub?: string;
  accent?: string;
}) {
  return (
    <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-5">
      <p className="text-xs uppercase tracking-wider text-slate-500">{label}</p>
      <p className={`mt-2 text-2xl font-semibold tabular-nums ${accent || "text-white"}`}>{value}</p>
      {sub && <p className="mt-1 text-sm text-slate-400">{sub}</p>}
    </div>
  );
}

export function DropZone({
  label,
  onFile,
  accept = ".pdf",
}: {
  label: string;
  onFile: (file: File) => void;
  accept?: string;
}) {
  return (
    <label className="flex flex-col items-center justify-center w-full h-40 border-2 border-dashed border-slate-700 rounded-xl cursor-pointer hover:border-emerald-500/50 hover:bg-slate-900/40 transition-colors">
      <div className="flex flex-col items-center justify-center pt-5 pb-6">
        <p className="mb-2 text-sm text-slate-400">{label}</p>
        <p className="text-xs text-slate-500">PDF only — drag & drop or click</p>
      </div>
      <input
        type="file"
        className="hidden"
        accept={accept}
        onChange={(e) => {
          const f = e.target.files?.[0];
          if (f) onFile(f);
        }}
      />
    </label>
  );
}

export function formatTnd(value: string | null | undefined) {
  if (value == null) return "—";
  return `${value} TND`;
}
