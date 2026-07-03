# Aramex Shipment & Payment Reconciliation

Internal tool for reconciling Aramex Tunisia manifest shipments against payment advices with decimal precision.

## Quick Start

### 1. Backend

```bash
cd backend
pip install -r requirements.txt
# Or on Python 3.14: set PYO3_USE_ABI3_FORWARD_COMPATIBILITY=1 before pip install
uvicorn app.main:app --reload --port 8000
```

Uses SQLite by default (`aramex.db`). For **Supabase Postgres**:

1. Run `database/schema.sql` in the Supabase SQL editor
2. Create a Storage bucket named `pdfs` (or let the app create it on startup)
3. Copy `backend/.env.example` → `backend/.env` and set:

```
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your-service-role-key
DATABASE_URL=postgresql+psycopg://postgres.your-ref:YOUR_DB_PASSWORD@aws-0-region.pooler.supabase.com:6543/postgres
```

Get your DB password from Supabase → **Project Settings → Database**.

Verify Supabase connectivity: `python scripts/test_supabase.py`

### 2. Frontend

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173

### 3. Verify PDF Parsers

```bash
python scripts/verify_parsers.py
```

All six fixture PDFs in `fixtures/` must pass before trusting uploads.

## Features

- **Manifest parsing** — handles wrapped rows (long receiver names)
- **Payment advice parsing** — multi-page footer merge, sum-check validation
- **Reconciliation** — match on Reference == Shipment No, orphan detection, duplicate flagging
- **Alerts** — orphans, duplicates, parse warnings, sum-check failures
- **Audit trail** — original PDFs stored locally or in Supabase Storage

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| POST | `/manifests/preview` | Parse manifest without saving |
| POST | `/manifests/upload` | Parse, store, re-link orphans |
| POST | `/payment-advices/preview` | Parse advice without saving |
| POST | `/payment-advices/upload` | Parse, store, run matching |
| GET | `/shipments` | List shipments with status |
| PATCH | `/shipments/{id}/price` | Set price_dinars |
| GET | `/reconciliation/summary` | Dashboard KPIs |
| GET | `/payment-advices` | Advice history |
| GET | `/payment-advices/{id}` | Advice detail |
| GET | `/alerts` | Unified alert feed |
| POST | `/alerts/reviewed` | Soft-dismiss alert |
