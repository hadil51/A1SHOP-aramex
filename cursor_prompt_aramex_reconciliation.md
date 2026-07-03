# Build Prompt for Cursor AI — Aramex Shipment & Payment Reconciliation System

## Context

Build a production-grade, single-user internal tool for an e-commerce client who ships via Aramex Tunisia. The client needs to reconcile, with **100% numerical precision**, every shipment they've handed to Aramex against every payment Aramex has actually sent back. This is a financial precision tool — no approximations, no floating point rounding errors, no silent failures. Every discrepancy must be surfaced to the user, never hidden or guessed at.

No authentication/security layer is needed — this is for personal/internal use by one client.

## Reference Fixtures (provided alongside this prompt)

Six real sample PDFs are provided as ground-truth fixtures. Before writing any of the rest of the app, **build the PDF parsers first and verify them against every one of these files** — print/log every extracted field for each file and manually confirm it's correct before moving on. Do not proceed to the database/API/frontend work until parsing is verified 100% correct on all six.

Place them in a `fixtures/` folder in the repo (they are safe to commit — no real financial secrets, account numbers are already masked by Aramex):

**Manifests:**
- `ManifestA4Customized.pdf` — Manifest ID 1288, 8 shipments, clean single-line rows. Baseline case.
- `ManifestA4Customized1.pdf` — Manifest ID 514, 8 shipments. **Contains the wrapped-row edge case**: row 3 ("nesrine ben ahmad") has a long receiver name that pushes `ID`, phone, city, weight, and PCS onto the next line in the raw PDF text. The parser MUST correctly extract this row as a single shipment (`Shipment No` = `46977737380`) — anchor extraction on the 11-digit `Shipment No` pattern, not on line position.
- `ManifestA4Customized2.pdf` — Manifest ID 436, 12 shipments, clean single-line rows. Extra volume/scale test case.

**Payment Advices:**
- `Aramex_-_Payment_Advice_1100025714_TN00.PDF` — Date 03.07.2026, 9 rows (1 fee + 8 shipment payments), Remitance Amount 516.620.
- `Aramex_-_Payment_Advice_1100025714_TN00__1_.PDF` — Date 01.07.2026, 12 rows (1 fee + 11 shipment payments), Remitance Amount 1051.620. Note the footer info (Beneficiary Account / Remitance Amount / Payment Date / Remitting Bank) renders on a **second page** in this file while the line-item table is on page 1 — parser must read across multiple pages and merge into one logical document.
- `Aramex_-_Payment_Advice_1100025714_TN00__2_.PDF` — Date 02.07.2026, 5 rows (1 fee + 4 shipment payments), Remitance Amount 334.620.

Use these three advices together to validate the **sum-check rule**: for each file, sum every row's `Invoice Amount` (including the negative fee row) and confirm it equals the footer `Remitance Amount` exactly. Also use all three together to validate **cross-advice duplicate-reference detection** (none of the references in these three particular files should collide with each other — confirm the parser correctly reports zero duplicates across this fixture set, as a negative test).

Cross-check: none of the `Shipment No` values in the three sample manifests (`469777...`, `514018...`, `514019...` prefixes) happen to match any `Reference` in the three sample advices — so in this fixture set every shipment payment row will legitimately come back as an **orphan** (no matching manifest uploaded yet) if only these files are loaded. That's expected and correct behavior for this fixture set, not a bug — it's actually a good test of the orphan-flagging path. Don't "fix" the fixtures to force matches.

---

## Tech Stack

- **Frontend**: React + TypeScript, Vite, TailwindCSS
- **Backend**: FastAPI (Python 3.11+)
- **Database**: Supabase (Postgres) — connection details to be provided separately
- **PDF Parsing**: `pdfplumber` (deterministic text/table extraction — do NOT use an LLM for parsing; the source PDFs have a fixed, stable template, and precision must be guaranteed and reproducible)
- **Numeric handling**: Use `Decimal` (Python) / integer-cents or fixed-precision numeric types everywhere — never native `float` for money. Same on the frontend: format/display via string-safe decimal libraries, never do float arithmetic on money values.
- **File storage**: Store the original uploaded PDFs in Supabase Storage for audit trail (every reconciliation decision must be traceable back to the source document).

---

## Core Domain Concepts

1. **Manifest Report** (uploaded by client, repeatable, accumulating history): the source-of-truth log of shipments handed to Aramex. Client can upload as many manifest PDFs as they want, at any time. Each row = one shipment.
2. **Payment Advice** (uploaded by client, arrives arbitrarily from Aramex by email): a record of a batch of payments Aramex made on a given date. Each row = either a payment for a specific shipment, or a fee/adjustment line.
3. **Reconciliation**: for every shipment ever logged, determine whether Aramex has paid for it yet, by matching on `Reference` (Payment Advice) == `Shipment No` (Manifest).

---

## PDF #1 — Manifest Report — Parsing Spec

Fixed layout, fields to extract:

**Header (document-level):**
- `Manifest ID` (e.g. "1288")
- `Manifest Date` (e.g. "6/25/2026", format M/D/YYYY)
- `Total Shipments` (int)
- `Total Weight` (decimal, Kg)
- `Printed Date` (bottom right, format MM/DD/YYYY)

**Per-row (table body):**
- `ID` (row index within this manifest, not globally unique — ignore or store for reference only)
- `Shipment No` — **numeric string, always 11 digits** in samples seen (e.g. `51401868044`). This is the **global unique key** for the shipment.
- `Shipper Reference` — usually empty, store if present
- `Receiver Ref - Name - Contact` — free text, format like `" - naziha - naziha"` (dash-separated, often just the name repeated twice — parse leniently, don't fail if format varies)
- `Receiver Telephone`
- `Destination City`
- `Shipment WGT` (e.g. "0.5 Kg" — parse decimal + unit)
- `PCS` (int)

**New required field (not in the PDF — added manually by the client in the UI after upload):**
- `price_dinars` — the price in TND the client is charging for this shipment. Editable, nullable initially, required before the app can compute payment variance for that shipment. Show a clear "price not set" indicator in the UI until filled in.

**Parsing robustness notes:**
- Row layout in the raw PDF text can wrap (see sample: a long receiver name causes the row's `ID`/phone/city/weight to appear on the line *after* the name — see `ManifestA4Customized1.pdf` row 3, "nesrine ben ahmad"). The parser must handle multi-line wrapped rows, anchored on the `Shipment No` (always 11 digits, always present, always a good anchor) rather than assuming fixed line positions.
- Total Shipments in the header must equal parsed row count — if mismatch, flag the whole manifest as "parse warning: row count mismatch" and require manual review before it's trusted, but still store what was parsed.

---

## PDF #2 — Aramex Payment Advice — Parsing Spec

Fixed layout, fields to extract:

**Header (document-level):**
- `Date` (top right, format DD.MM.YYYY) — this is the advice issue date
- `Your Account With Us` (account number)
- Beneficiary name/phone (static, can store but not critical)

**Per-row (table body):**
- `Document Number` — Aramex's internal transaction ID (10 digits, e.g. `2621202872`). Store but **do not use for matching**.
- `Reference` — **this is the join key.** Often rendered as two wrapped lines in the raw text (e.g. `"514021015" / "86"` → concatenate to `51402101586`). Strip whitespace/newlines when concatenating.
- `Payment Date` (DD.MM.YYYY)
- `Currency` (always "TND" — validate and flag if ever different)
- `Invoice Amount` (decimal — note this can be **negative** for fee lines)
- `Withholding Tax` (decimal)
- `Description` (free text, e.g. "CASH ON DELIVERY COLLECTION" or "TRFREVENUE2JULY26")

**Footer (document-level):**
- `Beneficiary Bank`
- `Beneficiary Account` (masked, e.g. `1****0000002742505`)
- `Remitance Amount` (decimal, TND — **this is the total the client should see as "money actually received in this advice"**, display prominently)
- `Payment Date` (document-level, DD.MM.YYYY)
- `Remitting Bank`

**Row classification rule (deterministic, no LLM needed):**
```
if re.fullmatch(r"\d{9,12}", reference.strip()):
    line_type = "shipment_payment"   # matches against Manifest Shipment No
else:
    line_type = "adjustment"         # postal/transfer fee, e.g. "TRFREV30JUN26"
```
Adjustment lines are stored and shown to the client (e.g. "Postal fee: -2.380 TND on 01.07.2026") but never block or appear in the shipment-matching table.

**Sanity check**: sum of all row `Invoice Amount` values (including negative fee rows) should equal the footer's `Remitance Amount`. If it doesn't reconcile exactly (to 3 decimal places), flag the whole advice with a visible warning banner — this is a strong precision guarantee the client will want.

---

## Matching / Reconciliation Logic

For every `shipment_payment`-type row across all uploaded Payment Advices:

1. **Normal match**: look up `Reference` against `shipments.shipment_no`.
   - Found → mark shipment as **PAID**, link the payment line to the shipment (`matched_shipment_id`), record `invoice_amount`, `payment_date`, and which advice it came from.
   - Not found → mark as **ORPHAN PAYMENT** (`is_orphan = true`, `matched_shipment_id = null`). Surface a visible alert: "Payment received for unknown shipment 51402101586 — no matching manifest entry yet." Store it regardless.

2. **Auto re-link orphans**: every time a new Manifest is uploaded, re-run matching against all currently-orphaned payment lines. If a `Shipment No` in the new manifest matches an orphan's `Reference`, link it automatically and clear the orphan flag. Notify the client this happened (e.g. a small "resolved" toast/log entry).

3. **Duplicate reference detection**: if the same `Reference` value appears as a `shipment_payment` row in **two or more different Payment Advices**, do not silently sum or silently pick one. Flag **all** occurrences with `is_duplicate = true` and show a hard warning banner: "Reference 51402101586 was paid in two separate advices — please verify manually." Do not auto-resolve this.

4. **Shipment status derivation** (computed, not stored redundantly if possible — or stored + recomputed on every relevant write):
   - `PENDING` — no matching payment line found yet.
   - `PAID` — matched payment line(s) found, no duplicate/variance issues.
   - `PAID_VARIANCE` — matched, but `invoice_amount != price_dinars` (client-entered price). Show both numbers and the delta.
   - `PAID_DUPLICATE_FLAG` — matched but reference appears more than once across advices.
   - `PRICE_MISSING` — no `price_dinars` set yet, so variance can't be computed even if paid (this can combine with PAID as a secondary indicator, not a blocker).

All amount comparisons use `Decimal` with 3 decimal places (TND has millime precision, e.g. `45.000`).

---

## Database Schema (Supabase / Postgres)

```sql
create table manifests (
  id uuid primary key default gen_random_uuid(),
  manifest_ext_id text not null,        -- "Manifest ID" from PDF, not globally unique across time
  manifest_date date not null,
  printed_date date,
  total_shipments_declared int,
  total_weight_declared numeric(10,3),
  parsed_row_count int,
  parse_warning text,                    -- e.g. row count mismatch
  source_filename text,
  source_pdf_storage_path text,
  uploaded_at timestamptz not null default now()
);

create table shipments (
  id uuid primary key default gen_random_uuid(),
  manifest_id uuid references manifests(id) not null,
  shipment_no text not null unique,      -- global reconciliation key
  shipper_reference text,
  receiver_name text,
  receiver_phone text,
  destination_city text,
  weight_kg numeric(10,3),
  pcs int,
  price_dinars numeric(12,3),            -- manually entered by client, nullable
  created_at timestamptz not null default now()
);

create table payment_advices (
  id uuid primary key default gen_random_uuid(),
  advice_date date not null,
  account_number text,
  beneficiary_bank text,
  beneficiary_account_masked text,
  remittance_amount numeric(12,3) not null,
  remitting_bank text,
  sum_check_passed boolean,              -- rows sum vs remittance_amount
  source_filename text,
  source_pdf_storage_path text,
  uploaded_at timestamptz not null default now()
);

create table payment_lines (
  id uuid primary key default gen_random_uuid(),
  payment_advice_id uuid references payment_advices(id) not null,
  document_number text not null,
  reference text not null,
  line_type text not null check (line_type in ('shipment_payment','adjustment')),
  payment_date date,
  currency text default 'TND',
  invoice_amount numeric(12,3) not null,
  withholding_tax numeric(12,3) default 0,
  description text,
  matched_shipment_id uuid references shipments(id),
  is_orphan boolean default false,
  is_duplicate boolean default false,
  created_at timestamptz not null default now()
);

create index idx_payment_lines_reference on payment_lines(reference);
create index idx_shipments_shipment_no on shipments(shipment_no);
```

---

## Backend (FastAPI) — Required Endpoints

- `POST /manifests/upload` — accept PDF, parse, store file in Supabase Storage, insert `manifests` + `shipments` rows, run orphan re-link pass, return parsed summary + any warnings.
- `POST /payment-advices/upload` — accept PDF, parse, store file, insert `payment_advices` + `payment_lines`, run matching pass (including duplicate detection), return parsed summary + warnings.
- `GET /shipments` — list all shipments with computed status, filterable by status/city/manifest/date range.
- `PATCH /shipments/{id}/price` — set/update `price_dinars`, triggers status/variance recompute.
- `GET /reconciliation/summary` — dashboard totals: total shipments, paid count, pending count, total expected (sum price_dinars), total received (sum matched invoice_amount), variance total, orphan count, duplicate count.
- `GET /payment-advices/{id}` — detail view including all its lines and whether sum-check passed.
- `GET /alerts` — unified feed of: orphan payments, duplicate references, parse warnings, sum-check failures — anything requiring manual client attention.

All monetary calculations server-side using `Decimal`. Never trust client-side float math for anything persisted.

---

## Frontend — Screens

Modern, clean, **financial-grade** design — think banking dashboard, not generic admin template. High information density done cleanly: monospace or tabular-nums for all monetary/numeric columns, clear color coding (green = paid & matched, amber = variance, red = duplicate/error, gray = pending), no ambiguity anywhere.

1. **Dashboard** — top-line KPIs (total shipments, paid, pending, total TND expected vs received, active alerts count), recent uploads, alert feed.
2. **Upload Manifest** — drag/drop PDF, show parsed preview before confirming save (so client can catch parse issues), inline editable `price_dinars` field per row right there in the preview.
3. **Upload Payment Advice** — drag/drop PDF, show parsed preview with line classification (shipment payment vs adjustment) before confirming, show the sum-check result clearly.
4. **Shipments (Reconciliation Table)** — the core view. Every shipment ever logged, sortable/filterable by status, city, manifest, date. Columns: Shipment No, Destination, Price (TND), Paid Amount (TND), Variance, Status badge, Payment Date, source Advice link.
5. **Payment Advices History** — list of all uploaded advices with their Remittance Amount, date, sum-check status, link through to matched shipments.
6. **Alerts** — dedicated page listing every orphan payment, duplicate reference, and parse/sum warning, each with a "mark reviewed" action (soft-dismiss, not delete — keep audit trail).

---

## Non-Negotiable Precision Requirements

- Every monetary value stored and computed as `Decimal`/fixed-point, never `float`.
- Every parsed value must be traceable to its source PDF (keep the file).
- No silent auto-resolution of duplicates or ambiguous matches — always surface to the human.
- Sum-check (advice rows vs footer Remittance Amount) enforced on every upload.
- Manifest row count vs declared Total Shipments enforced on every upload.
- Global uniqueness of `Shipment No` enforced at the DB level (unique constraint) — if a second manifest ever declares a `Shipment No` that already exists, reject that single row (not the whole manifest) and flag it for manual review rather than silently overwriting.

---

## Out of Scope (explicitly, per client)

- No authentication, no multi-user permissions, no rate limiting — single internal user.
- No LLM in the parsing/matching pipeline — deterministic parsing only, for reproducibility and precision guarantees.
- No support for other couriers or other currencies — TND/Aramex only, for now.
