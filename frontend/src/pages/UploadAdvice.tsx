import { useState } from "react";
import { uploadAdvice, uploadPreviewAdvice, type PaymentAdvicePreview } from "../api";
import { DropZone } from "../components/ui";

export default function UploadAdvice() {
  const [preview, setPreview] = useState<(PaymentAdvicePreview & { _file?: File }) | null>(null);
  const [loading, setLoading] = useState(false);
  const [saved, setSaved] = useState<(PaymentAdvicePreview & { id: string; matched_count: number; orphan_count: number }) | null>(null);
  const [error, setError] = useState("");

  async function handleFile(file: File) {
    setError("");
    setSaved(null);
    setLoading(true);
    try {
      const data = await uploadPreviewAdvice(file);
      setPreview({ ...data, _file: file });
    } catch (e: any) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  async function confirmSave() {
    if (!preview?._file) return;
    setLoading(true);
    try {
      const result = await uploadAdvice(preview._file);
      setSaved(result);
      setPreview(null);
    } catch (e: any) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="space-y-6 max-w-5xl">
      <div>
        <h1 className="text-2xl font-semibold">Upload Payment Advice</h1>
        <p className="text-slate-400 mt-1">Review parsed lines and sum-check before saving.</p>
      </div>

      <DropZone label="Drop payment advice PDF here" onFile={handleFile} />

      {loading && <p className="text-slate-400 text-sm">Processing…</p>}
      {error && <p className="text-red-400 text-sm">{error}</p>}

      {saved && (
        <div className="rounded-lg border border-emerald-500/30 bg-emerald-500/10 p-4 text-emerald-200 text-sm">
          Advice saved — Remittance {saved.remittance_amount} TND · {saved.matched_count} matched,{" "}
          {saved.orphan_count} orphans
        </div>
      )}

      {preview && (
        <div className="space-y-4">
          <div className="flex items-center justify-between flex-wrap gap-4">
            <div>
              <h2 className="text-lg font-medium">Preview — {preview.advice_date}</h2>
              <p className="text-sm text-slate-400">
                Remittance:{" "}
                <span className="text-white font-semibold tabular-nums">
                  {preview.remittance_amount} TND
                </span>
              </p>
            </div>
            <div className="flex items-center gap-3">
              <span
                className={`px-3 py-1 rounded-full text-xs font-medium ${
                  preview.sum_check_passed
                    ? "bg-emerald-500/20 text-emerald-300"
                    : "bg-red-500/20 text-red-300"
                }`}
              >
                Sum check: {preview.sum_check_passed ? "PASSED" : "FAILED"}
              </span>
              <button
                onClick={confirmSave}
                className="px-4 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white text-sm font-medium"
              >
                Confirm & Save
              </button>
            </div>
          </div>

          {preview.parse_warning && (
            <p className="text-amber-400 text-sm">{preview.parse_warning}</p>
          )}

          <div className="overflow-x-auto rounded-xl border border-slate-800">
            <table className="w-full text-sm">
              <thead className="bg-slate-900 text-slate-400 text-left">
                <tr>
                  <th className="px-4 py-3">Type</th>
                  <th className="px-4 py-3">Reference</th>
                  <th className="px-4 py-3">Amount</th>
                  <th className="px-4 py-3">Date</th>
                  <th className="px-4 py-3">Description</th>
                </tr>
              </thead>
              <tbody>
                {preview.lines.map((line, i) => (
                  <tr key={i} className="border-t border-slate-800">
                    <td className="px-4 py-2">
                      <span
                        className={`text-xs px-2 py-0.5 rounded ${
                          line.line_type === "shipment_payment"
                            ? "bg-emerald-500/20 text-emerald-300"
                            : "bg-slate-600/30 text-slate-400"
                        }`}
                      >
                        {line.line_type === "shipment_payment" ? "Payment" : "Adjustment"}
                      </span>
                    </td>
                    <td className="px-4 py-2 font-mono">{line.reference}</td>
                    <td className="px-4 py-2 tabular-nums">{line.invoice_amount}</td>
                    <td className="px-4 py-2">{line.payment_date}</td>
                    <td className="px-4 py-2 text-slate-400">{line.description}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
