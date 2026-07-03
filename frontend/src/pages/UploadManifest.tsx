import { useState } from "react";
import { uploadManifest, uploadPreviewManifest, updateShipmentPrice, getShipments, type ManifestPreview } from "../api";
import { DropZone } from "../components/ui";

export default function UploadManifest() {
  const [preview, setPreview] = useState<(ManifestPreview & { _file?: File }) | null>(null);
  const [prices, setPrices] = useState<Record<string, string>>({});
  const [loading, setLoading] = useState(false);
  const [saved, setSaved] = useState<(ManifestPreview & { id: string; resolved_orphans: number }) | null>(null);
  const [error, setError] = useState("");

  async function handleFile(file: File) {
    setError("");
    setSaved(null);
    setLoading(true);
    try {
      const data = await uploadPreviewManifest(file);
      setPreview({ ...data, _file: file });
      setPrices({});
    } catch (e: any) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  async function confirmSave() {
    if (!preview?._file) return;
    setLoading(true);
    setError("");
    try {
      const result = await uploadManifest(preview._file);
      for (const [shipmentNo, price] of Object.entries(prices)) {
        if (!price.trim()) continue;
        const shipments = await getShipments();
        const ship = shipments.find((s) => s.shipment_no === shipmentNo);
        if (ship) await updateShipmentPrice(ship.id, price.trim());
      }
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
        <h1 className="text-2xl font-semibold">Upload Manifest</h1>
        <p className="text-slate-400 mt-1">Parse and preview before saving to the database.</p>
      </div>

      <DropZone label="Drop manifest PDF here" onFile={handleFile} />

      {loading && <p className="text-slate-400 text-sm">Processing…</p>}
      {error && <p className="text-red-400 text-sm">{error}</p>}

      {saved && (
        <div className="rounded-lg border border-emerald-500/30 bg-emerald-500/10 p-4 text-emerald-200 text-sm">
          Manifest {saved.manifest_ext_id} saved — {saved.parsed_row_count} shipments
          {saved.resolved_orphans > 0 && ` (${saved.resolved_orphans} orphan payments resolved)`}
          {saved.parse_warning && <span className="block text-amber-300 mt-1">{saved.parse_warning}</span>}
        </div>
      )}

      {preview && (
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-lg font-medium">
                Preview — Manifest {preview.manifest_ext_id}
              </h2>
              <p className="text-sm text-slate-400">
                {preview.parsed_row_count} rows · Date {preview.manifest_date}
                {preview.parse_warning && (
                  <span className="text-amber-400 ml-2">{preview.parse_warning}</span>
                )}
              </p>
            </div>
            <button
              onClick={confirmSave}
              className="px-4 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white text-sm font-medium"
            >
              Confirm & Save
            </button>
          </div>

          <div className="overflow-x-auto rounded-xl border border-slate-800">
            <table className="w-full text-sm">
              <thead className="bg-slate-900 text-slate-400 text-left">
                <tr>
                  <th className="px-4 py-3">Shipment No</th>
                  <th className="px-4 py-3">Receiver</th>
                  <th className="px-4 py-3">City</th>
                  <th className="px-4 py-3">Weight</th>
                  <th className="px-4 py-3">Price (TND)</th>
                </tr>
              </thead>
              <tbody>
                {preview.rows.map((row) => (
                  <tr key={row.shipment_no} className="border-t border-slate-800">
                    <td className="px-4 py-2 font-mono tabular-nums">{row.shipment_no}</td>
                    <td className="px-4 py-2">{row.receiver_name}</td>
                    <td className="px-4 py-2">{row.destination_city}</td>
                    <td className="px-4 py-2 tabular-nums">{row.weight_kg} Kg</td>
                    <td className="px-4 py-2">
                      <input
                        type="text"
                        placeholder="Not set"
                        className="w-24 px-2 py-1 rounded bg-slate-800 border border-slate-700 text-sm tabular-nums"
                        value={prices[row.shipment_no] || ""}
                        onChange={(e) =>
                          setPrices((p) => ({ ...p, [row.shipment_no]: e.target.value }))
                        }
                      />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="text-xs text-slate-500">
            Prices can be entered after save from the Shipments page.
          </p>
        </div>
      )}
    </div>
  );
}
