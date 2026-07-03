"""Upload all fixture PDFs and print reconciliation summary."""
from __future__ import annotations

import json
import sys
import urllib.request
from pathlib import Path

BASE = "http://127.0.0.1:8000"
FIXTURES = Path(__file__).resolve().parent.parent / "fixtures"


def upload(path: Path, endpoint: str) -> dict:
    boundary = "----seedbound"
    data = path.read_bytes()
    body = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="file"; filename="{path.name}"\r\n'
        f"Content-Type: application/pdf\r\n\r\n"
    ).encode() + data + f"\r\n--{boundary}--\r\n".encode()
    req = urllib.request.Request(
        f"{BASE}{endpoint}",
        data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
    )
    return json.loads(urllib.request.urlopen(req, timeout=120).read())


def main() -> int:
    manifests = sorted(FIXTURES.glob("Manifest*.pdf"))
    advices = sorted(FIXTURES.glob("Aramex*.PDF"))

    print("Uploading manifests...")
    for p in manifests:
        r = upload(p, "/manifests/upload")
        print(f"  {p.name}: {r['parsed_row_count']} rows, orphans resolved={r.get('resolved_orphans', 0)}")

    print("Uploading payment advices...")
    for p in advices:
        r = upload(p, "/payment-advices/upload")
        print(
            f"  {p.name}: remittance={r['remittance_amount']} TND, "
            f"matched={r['matched_count']}, orphans={r['orphan_count']}, sum_ok={r['sum_check_passed']}"
        )

    summary = json.loads(urllib.request.urlopen(f"{BASE}/reconciliation/summary").read())
    print("\n=== RECONCILIATION SUMMARY ===")
    print(json.dumps(summary, indent=2))

    alerts = json.loads(urllib.request.urlopen(f"{BASE}/alerts").read())
    active = [a for a in alerts if not a["reviewed"]]
    print(f"\nActive alerts: {len(active)}")
    for a in active[:5]:
        print(f"  [{a['severity']}] {a['message']}")
    if len(active) > 5:
        print(f"  ... and {len(active) - 5} more")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
