import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  aramexTrackingUrl,
  getShipments,
  updateShipmentDelivery,
  updateShipmentPrice,
  type Shipment,
} from "../api";
import { StatusBadge, formatTnd } from "../components/ui";

export default function Shipments() {
  const [shipments, setShipments] = useState<Shipment[]>([]);
  const [statusFilter, setStatusFilter] = useState("");
  const [editing, setEditing] = useState<string | null>(null);
  const [priceInput, setPriceInput] = useState("");

  function load() {
    const params = statusFilter ? { status: statusFilter } : undefined;
    getShipments(params).then(setShipments);
  }

  useEffect(load, [statusFilter]);

  async function savePrice(id: string) {
    await updateShipmentPrice(id, priceInput);
    setEditing(null);
    load();
  }

  async function saveDelivery(id: string, value: string) {
    const delivery_status =
      value === "" ? null : (value as "delivered" | "returned_refused");
    await updateShipmentDelivery(id, delivery_status);
    load();
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between flex-wrap gap-4">
        <div>
          <h1 className="text-2xl font-semibold">Shipments</h1>
          <p className="text-slate-400 mt-1">Core reconciliation table</p>
        </div>
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="px-3 py-2 rounded-lg bg-slate-900 border border-slate-700 text-sm"
        >
          <option value="">All statuses</option>
          <option value="PENDING">Pending</option>
          <option value="PAID">Paid</option>
          <option value="PAID_VARIANCE">Paid Variance</option>
          <option value="PAID_DUPLICATE_FLAG">Duplicate Flag</option>
          <option value="RETURNED_NO_PAYMENT">Returned — No Payment Expected</option>
        </select>
      </div>

      <div className="overflow-x-auto rounded-xl border border-slate-800">
        <table className="w-full text-sm">
          <thead className="bg-slate-900 text-slate-400 text-left">
            <tr>
              <th className="px-4 py-3">Shipment No</th>
              <th className="px-4 py-3">Destination</th>
              <th className="px-4 py-3">Delivery</th>
              <th className="px-4 py-3">Price</th>
              <th className="px-4 py-3">Paid</th>
              <th className="px-4 py-3">Variance</th>
              <th className="px-4 py-3">Status</th>
              <th className="px-4 py-3">Payment Date</th>
              <th className="px-4 py-3">Advice</th>
            </tr>
          </thead>
          <tbody>
            {shipments.map((s) => (
              <tr key={s.id} className="border-t border-slate-800 hover:bg-slate-900/40">
                <td className="px-4 py-3">
                  <div className="flex items-center gap-2">
                    <span className="font-mono tabular-nums">{s.shipment_no}</span>
                    <a
                      href={aramexTrackingUrl(s.shipment_no)}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="text-slate-500 hover:text-emerald-400 text-xs"
                      title="Track on Aramex"
                    >
                      ↗
                    </a>
                  </div>
                </td>
                <td className="px-4 py-3">{s.destination_city}</td>
                <td className="px-4 py-3">
                  <select
                    value={s.delivery_status || ""}
                    onChange={(e) => saveDelivery(s.id, e.target.value)}
                    className="px-2 py-1 rounded bg-slate-800 border border-slate-700 text-xs min-w-[9rem]"
                  >
                    <option value="">Not checked</option>
                    <option value="delivered">Delivered</option>
                    <option value="returned_refused">Returned / Refused</option>
                  </select>
                </td>
                <td className="px-4 py-3 tabular-nums">
                  {editing === s.id ? (
                    <div className="flex gap-1">
                      <input
                        value={priceInput}
                        onChange={(e) => setPriceInput(e.target.value)}
                        className="w-20 px-2 py-1 rounded bg-slate-800 border border-slate-600 text-xs"
                      />
                      <button onClick={() => savePrice(s.id)} className="text-emerald-400 text-xs">
                        Save
                      </button>
                    </div>
                  ) : s.price_dinars ? (
                    formatTnd(s.price_dinars)
                  ) : (
                    <button
                      onClick={() => {
                        setEditing(s.id);
                        setPriceInput("");
                      }}
                      className="text-amber-400 text-xs underline"
                    >
                      Set price
                    </button>
                  )}
                </td>
                <td className="px-4 py-3 tabular-nums">{formatTnd(s.paid_amount)}</td>
                <td className="px-4 py-3 tabular-nums text-amber-400">{formatTnd(s.variance)}</td>
                <td className="px-4 py-3">
                  <StatusBadge status={s.status} />
                  {s.price_missing && s.status !== "PENDING" && s.status !== "RETURNED_NO_PAYMENT" && (
                    <span className="block text-xs text-slate-500 mt-1">price not set</span>
                  )}
                </td>
                <td className="px-4 py-3">{s.payment_date || "—"}</td>
                <td className="px-4 py-3">
                  {s.payment_advice_id ? (
                    <Link to={`/advices/${s.payment_advice_id}`} className="text-emerald-400 hover:underline text-xs">
                      View
                    </Link>
                  ) : (
                    "—"
                  )}
                </td>
              </tr>
            ))}
            {shipments.length === 0 && (
              <tr>
                <td colSpan={9} className="px-4 py-8 text-center text-slate-500">
                  No shipments yet — upload a manifest to get started.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
