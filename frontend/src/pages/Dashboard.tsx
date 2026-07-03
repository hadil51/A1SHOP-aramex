import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { getAlerts, getSummary, type Alert, type Summary } from "../api";
import { KpiCard } from "../components/ui";

export default function Dashboard() {
  const [summary, setSummary] = useState<Summary | null>(null);
  const [alerts, setAlerts] = useState<Alert[]>([]);

  useEffect(() => {
    getSummary().then(setSummary);
    getAlerts().then(setAlerts);
  }, []);

  const activeAlerts = alerts.filter((a) => !a.reviewed).slice(0, 8);

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-semibold text-white">Reconciliation Dashboard</h1>
        <p className="text-slate-400 mt-1">Aramex Tunisia — shipment vs payment precision</p>
      </div>

      {summary && (
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          <KpiCard label="Total Shipments" value={summary.total_shipments} />
          <KpiCard label="Paid" value={summary.paid_count} accent="text-emerald-400" />
          <KpiCard label="Pending" value={summary.pending_count} accent="text-slate-400" />
          <KpiCard label="Returned" value={summary.returned_count} accent="text-violet-400" />
          <KpiCard
            label="Active Alerts"
            value={summary.alert_count}
            accent={summary.alert_count > 0 ? "text-amber-400" : "text-emerald-400"}
          />
          <KpiCard label="Expected (TND)" value={summary.total_expected} sub="Sum of entered prices" />
          <KpiCard label="Received (TND)" value={summary.total_received} sub="Matched payments" accent="text-emerald-400" />
          <KpiCard
            label="Variance (TND)"
            value={summary.variance_total}
            accent={summary.variance_total !== "0.000" ? "text-amber-400" : "text-emerald-400"}
          />
          <KpiCard label="Orphans" value={summary.orphan_count} accent={summary.orphan_count > 0 ? "text-amber-400" : undefined} />
        </div>
      )}

      <div className="rounded-xl border border-slate-800 bg-slate-900/40 p-6">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-lg font-medium">Recent Alerts</h2>
          <Link to="/alerts" className="text-sm text-emerald-400 hover:underline">
            View all
          </Link>
        </div>
        {activeAlerts.length === 0 ? (
          <p className="text-slate-500 text-sm">No active alerts — all clear.</p>
        ) : (
          <ul className="space-y-3">
            {activeAlerts.map((a) => (
              <li
                key={a.id}
                className={`text-sm px-4 py-3 rounded-lg border ${
                  a.severity === "error"
                    ? "border-red-500/30 bg-red-500/10 text-red-200"
                    : "border-amber-500/30 bg-amber-500/10 text-amber-200"
                }`}
              >
                {a.message}
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  );
}
