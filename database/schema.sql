-- Supabase / Postgres schema for Aramex Reconciliation

create table if not exists manifests (
  id uuid primary key default gen_random_uuid(),
  manifest_ext_id text not null,
  manifest_date date not null,
  printed_date date,
  total_shipments_declared int,
  total_weight_declared numeric(10,3),
  parsed_row_count int,
  parse_warning text,
  source_filename text,
  source_pdf_storage_path text,
  uploaded_at timestamptz not null default now()
);

create table if not exists shipments (
  id uuid primary key default gen_random_uuid(),
  manifest_id uuid references manifests(id) not null,
  shipment_no text not null unique,
  shipper_reference text,
  receiver_name text,
  receiver_phone text,
  destination_city text,
  weight_kg numeric(10,3),
  pcs int,
  price_dinars numeric(12,3),
  delivery_status text check (delivery_status in ('delivered', 'returned_refused')),
  created_at timestamptz not null default now()
);

create table if not exists payment_advices (
  id uuid primary key default gen_random_uuid(),
  advice_date date not null,
  account_number text,
  beneficiary_bank text,
  beneficiary_account_masked text,
  remittance_amount numeric(12,3) not null,
  remitting_bank text,
  sum_check_passed boolean,
  source_filename text,
  source_pdf_storage_path text,
  uploaded_at timestamptz not null default now()
);

create table if not exists payment_lines (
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

create table if not exists reviewed_alerts (
  id uuid primary key default gen_random_uuid(),
  alert_key text not null unique,
  reviewed_at timestamptz not null default now()
);

create index if not exists idx_payment_lines_reference on payment_lines(reference);
create index if not exists idx_shipments_shipment_no on shipments(shipment_no);
