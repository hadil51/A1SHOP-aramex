"""Verify PDF parsers against all fixture files."""
from __future__ import annotations

import json
import sys
from collections import Counter
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

from app.parsers.manifest import parse_manifest_pdf
from app.parsers.payment_advice import parse_payment_advice_pdf

FIXTURES = Path(__file__).resolve().parent.parent / "fixtures"

EXPECTED = {
    "ManifestA4Customized.pdf": {"manifest_id": "1288", "rows": 8},
    "ManifestA4Customized1.pdf": {"manifest_id": "436", "rows": 12},
    "ManifestA4Customized2.pdf": {"manifest_id": "514", "rows": 8, "wrapped_shipment": "46977737380"},
    "Aramex_-_Payment_Advice_1100025714_TN00.PDF": {"date": "2026-07-03", "rows": 9, "remittance": "516.620"},
    "Aramex_-_Payment_Advice_1100025714_TN00__1_.PDF": {"date": "2026-07-02", "rows": 5, "remittance": "334.620"},
    "Aramex_-_Payment_Advice_1100025714_TN00__2_.PDF": {"date": "2026-07-01", "rows": 12, "remittance": "1051.620"},
}


def _serialize(obj):
    if isinstance(obj, Decimal):
        return str(obj)
    if hasattr(obj, "isoformat"):
        return obj.isoformat()
    if hasattr(obj, "__dict__"):
        return {k: _serialize(v) for k, v in obj.__dict__.items()}
    if isinstance(obj, list):
        return [_serialize(i) for i in obj]
    return obj


def main() -> int:
    errors: list[str] = []
    all_shipment_refs: list[str] = []

    print("=" * 80)
    print("MANIFEST PARSING")
    print("=" * 80)

    for name, exp in EXPECTED.items():
        if not name.startswith("Manifest"):
            continue
        path = FIXTURES / name
        result = parse_manifest_pdf(str(path))
        print(f"\n--- {name} ---")
        print(json.dumps(_serialize(result), indent=2))

        if result.manifest_ext_id != exp["manifest_id"]:
            errors.append(f"{name}: manifest_id expected {exp['manifest_id']}, got {result.manifest_ext_id}")
        if result.parsed_row_count != exp["rows"]:
            errors.append(f"{name}: row count expected {exp['rows']}, got {result.parsed_row_count}")
        if result.parse_warning:
            errors.append(f"{name}: unexpected warning {result.parse_warning}")

        if "wrapped_shipment" in exp:
            found = any(r.shipment_no == exp["wrapped_shipment"] for r in result.rows)
            if not found:
                errors.append(f"{name}: wrapped shipment {exp['wrapped_shipment']} not found")
            else:
                row = next(r for r in result.rows if r.shipment_no == exp["wrapped_shipment"])
                if "nesrine" not in row.receiver_name.lower():
                    errors.append(f"{name}: wrapped row receiver name incorrect: {row.receiver_name}")

    print("\n" + "=" * 80)
    print("PAYMENT ADVICE PARSING")
    print("=" * 80)

    for name, exp in EXPECTED.items():
        if not name.startswith("Aramex"):
            continue
        path = FIXTURES / name
        result = parse_payment_advice_pdf(str(path))
        print(f"\n--- {name} ---")
        print(json.dumps(_serialize(result), indent=2))

        if result.advice_date.isoformat() != exp["date"]:
            errors.append(f"{name}: date expected {exp['date']}, got {result.advice_date}")
        if len(result.lines) != exp["rows"]:
            errors.append(f"{name}: row count expected {exp['rows']}, got {len(result.lines)}")
        if str(result.remittance_amount) != exp["remittance"]:
            errors.append(f"{name}: remittance expected {exp['remittance']}, got {result.remittance_amount}")
        if not result.sum_check_passed:
            errors.append(f"{name}: sum check failed")

        for line in result.lines:
            if line.line_type == "shipment_payment":
                all_shipment_refs.append(line.reference)

    dupes = [ref for ref, count in Counter(all_shipment_refs).items() if count > 1]
    print("\n" + "=" * 80)
    print(f"CROSS-ADVICE DUPLICATE REFERENCES: {dupes or 'none (expected)'}")
    print("=" * 80)

    if dupes:
        errors.append(f"Unexpected duplicate references across fixtures: {dupes}")

    if errors:
        print("\nFAILED:")
        for e in errors:
            print(f"  - {e}")
        return 1

    print("\nALL PARSER CHECKS PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
