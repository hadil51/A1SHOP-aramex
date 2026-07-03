import { useEffect, useState } from "react";
import { useParams, Link } from "react-router-dom";
import { getAdvice } from "../api";
import { formatTnd } from "../components/ui";

export default function AdviceDetail() {
  const { id } = useParams();
  const [advice, setAdvice] = useState<any>(null);

  useEffect(() => {
    if (id) getAdvice(id).then(setAdvice);
  }, [id]);

  if (!advice) return <p className="text-slate-400">Loading…</p>;

  return (
    <div className="space-y-6 max-w-5xl">
      <div>
        <Link to="/advices" className="text-sm text-emerald-400 hover:underline">
          ← Back to advices
        </Link>
        <h1 className="text-2xl font-semibold mt-2">Payment Advice — {advice.advice_date}</h1>
        <p className="text-slate-400 mt-1 tabular-nums">
          Remittance: {formatTnd(advice.remittance_amount)} · Sum check:{" "}
          {advice.sum_check_passed ? "PASSED" : "FAILED"}
        </p>
      </div>

      <div className="overflow-x-auto rounded-xl border border-slate-800">
        <table className="w-full text-sm">
          <thead className="bg-slate-900 text-slate-400 text-left">
            <tr>
              <th className="px-4 py-3">Type</th>
              <th className="px-4 py-3">Reference</th>
              <th className="px-4 py-3">Amount</th>
              <th className="px-4 py-3">Description</th>
            </tr>
          </thead>
          <tbody>
            {advice.lines.map((line: any, i: number) => (
              <tr key={i} className="border-t border-slate-800">
                <td className="px-4 py-2">{line.line_type}</td>
                <td className="px-4 py-2 font-mono">{line.reference}</td>
                <td className="px-4 py-2 tabular-nums">{line.invoice_amount}</td>
                <td className="px-4 py-2 text-slate-400">{line.description}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
