"""Deterministic parser for Aramex Manifest Report PDFs."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from io import BytesIO
from typing import BinaryIO

import pdfplumber

from .decimal_utils import to_decimal

ROW_START = re.compile(r"^(\d+)\s+(\d{11})\s+")
PHONE_PATTERN = re.compile(r"\b(216\d{8})\b")
WEIGHT_PCS = re.compile(r"([\d.]+)\s*Kg\s+(\d+)(?:\s+(.*))?", re.IGNORECASE)
HEADER_MANIFEST_ID = re.compile(r"Manifest ID\s+(\d+)", re.IGNORECASE)
HEADER_TOTAL_WEIGHT = re.compile(r"Total Weight\s+([\d.]+)", re.IGNORECASE)
HEADER_MANIFEST_DATE = re.compile(r"Manifest Date\s+(\d{1,2}/\d{1,2}/\d{4})", re.IGNORECASE)
HEADER_TOTAL_SHIPMENTS = re.compile(r"Total Shipments\s+(\d+)", re.IGNORECASE)
PRINTED_DATE = re.compile(r"Printed Date\s+(\d{2}/\d{2}/\d{4})", re.IGNORECASE)


@dataclass
class ManifestShipmentRow:
    row_id: int
    shipment_no: str
    shipper_reference: str | None
    receiver_name: str
    receiver_phone: str
    destination_city: str
    weight_kg: Decimal
    pcs: int


@dataclass
class ParsedManifest:
    manifest_ext_id: str
    manifest_date: date
    printed_date: date | None
    total_shipments_declared: int
    total_weight_declared: Decimal
    rows: list[ManifestShipmentRow] = field(default_factory=list)
    parse_warning: str | None = None

    @property
    def parsed_row_count(self) -> int:
        return len(self.rows)


def _parse_us_date(value: str) -> date:
    parts = value.strip().split("/")
    month, day, year = int(parts[0]), int(parts[1]), int(parts[2])
    return date(year, month, day)


def _extract_text(source: BinaryIO | bytes | str) -> str:
    if isinstance(source, str):
        with pdfplumber.open(source) as pdf:
            return "\n".join(page.extract_text() or "" for page in pdf.pages)
    if isinstance(source, bytes):
        source = BytesIO(source)
    with pdfplumber.open(source) as pdf:
        return "\n".join(page.extract_text() or "" for page in pdf.pages)


def _parse_header(text: str) -> dict:
    manifest_id = HEADER_MANIFEST_ID.search(text)
    manifest_date = HEADER_MANIFEST_DATE.search(text)
    total_shipments = HEADER_TOTAL_SHIPMENTS.search(text)
    total_weight = HEADER_TOTAL_WEIGHT.search(text)
    printed = PRINTED_DATE.search(text)

    if not all([manifest_id, manifest_date, total_shipments, total_weight]):
        raise ValueError("Failed to parse manifest header fields")

    return {
        "manifest_ext_id": manifest_id.group(1),
        "manifest_date": _parse_us_date(manifest_date.group(1)),
        "total_shipments_declared": int(total_shipments.group(1)),
        "total_weight_declared": to_decimal(total_weight.group(1)),
        "printed_date": _parse_us_date(printed.group(1)) if printed else None,
    }


def _collect_table_lines(text: str) -> list[str]:
    lines = text.splitlines()
    table_lines: list[str] = []
    in_table = False

    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue
        if "ID Shipment No" in stripped and "Receiver Telephone" in stripped:
            in_table = True
            continue
        if in_table:
            if stripped.startswith("Total Shipments:"):
                break
            if stripped.startswith("Approved by"):
                break
            table_lines.append(stripped)

    return table_lines


def _merge_wrapped_rows(table_lines: list[str]) -> list[str]:
    merged: list[str] = []
    for line in table_lines:
        if ROW_START.match(line):
            merged.append(line)
        elif merged:
            merged[-1] = f"{merged[-1]} {line}"
        else:
            merged.append(line)
    return merged


def _parse_row(line: str) -> ManifestShipmentRow:
    start = ROW_START.match(line)
    if not start:
        raise ValueError(f"Cannot parse manifest row: {line!r}")

    row_id = int(start.group(1))
    shipment_no = start.group(2)
    remainder = line[start.end() :].strip()

    weight_match = WEIGHT_PCS.search(remainder)
    if not weight_match:
        raise ValueError(f"Cannot parse weight/PCS in row: {line!r}")

    weight_kg = to_decimal(weight_match.group(1))
    pcs = int(weight_match.group(2))
    name_continuation = (weight_match.group(3) or "").strip()
    before_weight = remainder[: weight_match.start()].strip()

    phone_match = PHONE_PATTERN.search(before_weight)
    if not phone_match:
        raise ValueError(f"Cannot parse phone in row: {line!r}")

    receiver_phone = phone_match.group(1)
    before_phone = before_weight[: phone_match.start()].strip()
    after_phone = before_weight[phone_match.end() :].strip()

    shipper_reference = None
    receiver_name = before_phone
    if before_phone.startswith("- "):
        receiver_name = before_phone[2:].strip()
    elif " - " in before_phone:
        parts = before_phone.split(" - ", 1)
        shipper_reference = parts[0].strip() or None
        receiver_name = parts[1].strip() if len(parts) > 1 else before_phone

    if name_continuation:
        receiver_name = f"{receiver_name} {name_continuation}".strip()

    destination_city = after_phone.strip()

    return ManifestShipmentRow(
        row_id=row_id,
        shipment_no=shipment_no,
        shipper_reference=shipper_reference,
        receiver_name=receiver_name,
        receiver_phone=receiver_phone,
        destination_city=destination_city,
        weight_kg=weight_kg,
        pcs=pcs,
    )


def parse_manifest_pdf(source: BinaryIO | bytes | str) -> ParsedManifest:
    text = _extract_text(source)
    header = _parse_header(text)
    table_lines = _collect_table_lines(text)
    merged_lines = _merge_wrapped_rows(table_lines)

    rows: list[ManifestShipmentRow] = []
    for line in merged_lines:
        rows.append(_parse_row(line))

    parse_warning = None
    if header["total_shipments_declared"] != len(rows):
        parse_warning = (
            f"parse warning: row count mismatch "
            f"(declared {header['total_shipments_declared']}, parsed {len(rows)})"
        )

    return ParsedManifest(
        manifest_ext_id=header["manifest_ext_id"],
        manifest_date=header["manifest_date"],
        printed_date=header["printed_date"],
        total_shipments_declared=header["total_shipments_declared"],
        total_weight_declared=header["total_weight_declared"],
        rows=rows,
        parse_warning=parse_warning,
    )
