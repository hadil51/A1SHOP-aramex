import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { getAdvices } from "../api";

type AdviceRow = Awaited<ReturnType<typeof getAdvices>>[number];

export default function Advices() {
  const [advices, setAdvices] = useState<AdviceRow[]>([]);

  useEffect(() => {
    getAdvices().then(setAdvices);
  }, []);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">Payment Advices</h1>
        <p className="text-slate-400 mt-1">History of uploaded payment batches</p>
      </div>

      <div className="overflow-x-auto rounded-xl border border-slate-800">
        <table className="w-full text-sm">
          <thead className="bg-slate-900 text-slate-400 text-left">
            <tr>
              <th className="px-4 py-3">Date</th>
              <th className="px-4 py-3">Remittance</th>
              <th className="px-4 py-3">Lines</th>
              <th className="px-4 py-3">Matched</th>
              <th className="px-4 py-3">Sum Check</th>
              <th className="px-4 py-3">File</th>
            </tr>
          </thead>
          <tbody>
            {advices.map((a) => (
              <tr key={a.id} className="border-t border-slate-800 hover:bg-slate-900/40">
                <td className="px-4 py-3">{a.advice_date}</td>
                <td className="px-4 py-3 tabular-nums font-medium">{a.remittance_amount} TND</td>
                <td className="px-4 py-3">{a.line_count}</td>
                <td className="px-4 py-3">{a.matched_count}</td>
                <td className="px-4 py-3">
                  <span
                    className={`text-xs px-2 py-0.5 rounded ${
                      a.sum_check_passed ? "bg-emerald-500/20 text-emerald-300" : "bg-red-500/20 text-red-300"
                    }`}
                  >
                    {a.sum_check_passed ? "OK" : "FAIL"}
                  </span>
                </td>
                <td className="px-4 py-3">
                  <Link to={`/advices/${a.id}`} className="text-emerald-400 hover:underline text-xs">
                    {a.source_filename || "Details"}
                  </Link>
                </td>
              </tr>
            ))}
            {advices.length === 0 && (
              <tr>
                <td colSpan={6} className="px-4 py-8 text-center text-slate-500">
                  No payment advices uploaded yet.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
