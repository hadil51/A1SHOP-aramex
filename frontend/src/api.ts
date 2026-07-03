const API = "/api";

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API}${path}`, options);
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || "Request failed");
  }
  return res.json() as Promise<T>;
}

export type ManifestPreview = {
  manifest_ext_id: string;
  manifest_date: string;
  parsed_row_count: number;
  parse_warning: string | null;
  rows: Array<{
    shipment_no: string;
    receiver_name: string;
    destination_city: string;
    weight_kg: string;
  }>;
};

export type PaymentAdvicePreview = {
  advice_date: string;
  remittance_amount: string;
  sum_check_passed: boolean;
  parse_warning: string | null;
  lines: Array<{
    reference: string;
    line_type: string;
    invoice_amount: string;
    payment_date: string;
    description: string;
  }>;
};

export async function uploadPreviewManifest(file: File): Promise<ManifestPreview> {
  const form = new FormData();
  form.append("file", file);
  return request("/manifests/preview", { method: "POST", body: form });
}

export async function uploadManifest(file: File): Promise<ManifestPreview & { id: string; resolved_orphans: number }> {
  const form = new FormData();
  form.append("file", file);
  return request("/manifests/upload", { method: "POST", body: form });
}

export async function uploadPreviewAdvice(file: File): Promise<PaymentAdvicePreview> {
  const form = new FormData();
  form.append("file", file);
  return request("/payment-advices/preview", { method: "POST", body: form });
}

export async function uploadAdvice(file: File): Promise<PaymentAdvicePreview & { id: string; matched_count: number; orphan_count: number }> {
  const form = new FormData();
  form.append("file", file);
  return request("/payment-advices/upload", { method: "POST", body: form });
}

export async function getShipments(params?: Record<string, string>): Promise<Shipment[]> {
  const qs = params ? "?" + new URLSearchParams(params).toString() : "";
  return request(`/shipments${qs}`);
}

export async function updateShipmentPrice(id: string, price_dinars: string) {
  return request(`/shipments/${id}/price`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ price_dinars }),
  });
}

export async function updateShipmentDelivery(
  id: string,
  delivery_status: "delivered" | "returned_refused" | null
) {
  return request(`/shipments/${id}/delivery-status`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ delivery_status }),
  });
}

export function aramexTrackingUrl(shipmentNo: string) {
  return `https://www.aramex.com/track/results?ShipmentNumber=${shipmentNo}`;
}

export async function getSummary(): Promise<Summary> {
  return request("/reconciliation/summary");
}

export async function getAdvices(): Promise<Array<{
  id: string;
  advice_date: string;
  remittance_amount: string;
  sum_check_passed: boolean;
  source_filename: string | null;
  line_count: number;
  matched_count: number;
}>> {
  return request("/payment-advices");
}

export async function getAdvice(id: string): Promise<PaymentAdvicePreview & { id: string; lines: PaymentAdvicePreview["lines"] }> {
  return request(`/payment-advices/${id}`);
}

export async function getAlerts(): Promise<Alert[]> {
  return request("/alerts");
}

export async function markReviewed(alert_key: string) {
  return request("/alerts/reviewed", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ alert_key }),
  });
}

export type Shipment = {
  id: string;
  shipment_no: string;
  receiver_name: string | null;
  destination_city: string | null;
  price_dinars: string | null;
  paid_amount: string | null;
  variance: string | null;
  status: string;
  delivery_status: string | null;
  delivery_status_label: string | null;
  payment_date: string | null;
  payment_advice_id: string | null;
  manifest_ext_id: string | null;
  manifest_date: string | null;
  price_missing: boolean;
};

export type Summary = {
  total_shipments: number;
  paid_count: number;
  pending_count: number;
  returned_count: number;
  total_expected: string;
  total_received: string;
  variance_total: string;
  orphan_count: number;
  duplicate_count: number;
  alert_count: number;
};

export type Alert = {
  id: string;
  alert_type: string;
  severity: string;
  message: string;
  created_at: string | null;
  reviewed: boolean;
  metadata: Record<string, string>;
};
