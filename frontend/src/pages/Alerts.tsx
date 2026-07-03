import { useEffect, useState } from "react";
import { getAlerts, markReviewed, type Alert } from "../api";

export default function Alerts() {
  const [alerts, setAlerts] = useState<Alert[]>([]);

  function load() {
    getAlerts().then(setAlerts);
  }

  useEffect(load, []);

  async function handleReview(id: string) {
    await markReviewed(id);
    load();
  }

  const active = alerts.filter((a) => !a.reviewed);
  const reviewed = alerts.filter((a) => a.reviewed);

  return (
    <div className="space-y-6 max-w-3xl">
      <div>
        <h1 className="text-2xl font-semibold">Alerts</h1>
        <p className="text-slate-400 mt-1">Items requiring manual attention</p>
      </div>

      <section className="space-y-3">
        <h2 className="text-sm uppercase tracking-wider text-slate-500">Active ({active.length})</h2>
        {active.length === 0 ? (
          <p className="text-slate-500 text-sm">No active alerts.</p>
        ) : (
          active.map((a) => (
            <div
              key={a.id}
              className={`flex items-start justify-between gap-4 p-4 rounded-xl border ${
                a.severity === "error"
                  ? "border-red-500/30 bg-red-500/10"
                  : "border-amber-500/30 bg-amber-500/10"
              }`}
            >
              <div>
                <p className="text-xs uppercase text-slate-500 mb-1">{a.alert_type.replace(/_/g, " ")}</p>
                <p className="text-sm">{a.message}</p>
              </div>
              <button
                onClick={() => handleReview(a.id)}
                className="shrink-0 text-xs px-3 py-1 rounded bg-slate-800 hover:bg-slate-700 border border-slate-600"
              >
                Mark reviewed
              </button>
            </div>
          ))
        )}
      </section>

      {reviewed.length > 0 && (
        <section className="space-y-3 opacity-60">
          <h2 className="text-sm uppercase tracking-wider text-slate-500">Reviewed ({reviewed.length})</h2>
          {reviewed.map((a) => (
            <div key={a.id} className="p-4 rounded-xl border border-slate-800 text-sm text-slate-400">
              {a.message}
            </div>
          ))}
        </section>
      )}
    </div>
  );
}
