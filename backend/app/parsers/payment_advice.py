"""Deterministic parser for Aramex Payment Advice PDFs."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from io import BytesIO
from typing import BinaryIO

import pdfplumber

from .decimal_utils import to_decimal

DATA_LINE = re.compile(
    r"^(\d{10})\s+(\d{2}\.\d{2}\.\d{4})\s+(TND)\s+([-]?\d+\.\d{3})\s+(\d+\.\d{3})(?:\s+(.*))?$"
)
ADVICE_DATE = re.compile(r"Date\s*\n?\s*(\d{2}\.\d{2}\.\d{4})", re.IGNORECASE)
ACCOUNT_NUMBER = re.compile(r"Your Account With Us:\s*(\d+)", re.IGNORECASE)
BENEFICIARY_BANK = re.compile(r"Beneficiary Bank\s*:\s*(.+?)(?:\n|$)", re.IGNORECASE)
BENEFICIARY_ACCOUNT = re.compile(r"Beneficiary Account:(.+?)(?:\(|$)", re.IGNORECASE)
REMITTANCE_AMOUNT = re.compile(r"Remitance Amount\s*:\s*TND\s*([\d.]+)", re.IGNORECASE)
FOOTER_PAYMENT_DATE = re.compile(r"Payment Date\s*:\s*(\d{2}\.\d{2}\.\d{4})", re.IGNORECASE)
REMITTING_BANK = re.compile(r"Remitting Bank\s*:\s*(.+?)(?:\n|$)", re.IGNORECASE)
REF_PREFIX = re.compile(r"^(\d{9,12}|\S+)\s*(?:CASH ON DELIVERY)?$")
REF_SUFFIX = re.compile(r"^(\d{1,3})\s+COLLECTION$")
ADJ_SUFFIX = re.compile(r"^([A-Z0-9]+)$")


@dataclass
class PaymentAdviceLine:
    document_number: str
    reference: str
    line_type: str
    payment_date: date
    currency: str
    invoice_amount: Decimal
    withholding_tax: Decimal
    description: str


@dataclass
class ParsedPaymentAdvice:
    advice_date: date
    account_number: str | None
    beneficiary_bank: str | None
    beneficiary_account_masked: str | None
    remittance_amount: Decimal
    footer_payment_date: date | None
    remitting_bank: str | None
    lines: list[PaymentAdviceLine] = field(default_factory=list)
    sum_check_passed: bool = False
    parse_warning: str | None = None


def _parse_eu_date(value: str) -> date:
    day, month, year = value.strip().split(".")
    return date(int(year), int(month), int(day))


def _extract_text(source: BinaryIO | bytes | str) -> str:
    if isinstance(source, str):
        with pdfplumber.open(source) as pdf:
            return "\n".join(page.extract_text() or "" for page in pdf.pages)
    if isinstance(source, bytes):
        source = BytesIO(source)
    with pdfplumber.open(source) as pdf:
        return "\n".join(page.extract_text() or "" for page in pdf.pages)


def _classify_line_type(reference: str) -> str:
    if re.fullmatch(r"\d{9,12}", reference.strip()):
        return "shipment_payment"
    return "adjustment"


def _parse_lines(all_lines: list[str]) -> list[PaymentAdviceLine]:
    parsed: list[PaymentAdviceLine] = []

    for i, line in enumerate(all_lines):
        data_match = DATA_LINE.match(line.strip())
        if not data_match:
            continue

        document_number = data_match.group(1)
        payment_date = _parse_eu_date(data_match.group(2))
        currency = data_match.group(3)
        invoice_amount = to_decimal(data_match.group(4))
        withholding_tax = to_decimal(data_match.group(5))
        inline_desc = (data_match.group(6) or "").strip()

        ref_prefix = ""
        desc_hint = ""
        if i > 0 and not DATA_LINE.match(all_lines[i - 1].strip()):
            prev = all_lines[i - 1].strip()
            if "CASH ON DELIVERY" in prev:
                ref_prefix = prev.split()[0]
                desc_hint = "CASH ON DELIVERY"
            else:
                ref_prefix = prev.split()[0] if prev.split() else prev

        ref_suffix = ""
        desc_suffix = ""
        if i + 1 < len(all_lines) and not DATA_LINE.match(all_lines[i + 1].strip()):
            nxt = all_lines[i + 1].strip()
            coll_match = REF_SUFFIX.match(nxt)
            if coll_match:
                ref_suffix = coll_match.group(1)
                desc_suffix = "COLLECTION"
            elif ADJ_SUFFIX.match(nxt) and "COLLECTION" not in nxt:
                ref_suffix = nxt

        reference = f"{ref_prefix}{ref_suffix}".strip()
        if desc_hint and desc_suffix:
            description = f"{desc_hint} {desc_suffix}"
        elif inline_desc:
            description = inline_desc
        else:
            description = desc_hint or desc_suffix or ""

        parsed.append(
            PaymentAdviceLine(
                document_number=document_number,
                reference=reference,
                line_type=_classify_line_type(reference),
                payment_date=payment_date,
                currency=currency,
                invoice_amount=invoice_amount,
                withholding_tax=withholding_tax,
                description=description,
            )
        )

    return parsed


def parse_payment_advice_pdf(source: BinaryIO | bytes | str) -> ParsedPaymentAdvice:
    text = _extract_text(source)
    all_lines = [ln.strip() for ln in text.splitlines() if ln.strip()]

    date_match = ADVICE_DATE.search(text)
    if not date_match:
        raise ValueError("Failed to parse payment advice date")

    remittance_match = REMITTANCE_AMOUNT.search(text)
    if not remittance_match:
        raise ValueError("Failed to parse remittance amount")

    account_match = ACCOUNT_NUMBER.search(text)
    bank_match = BENEFICIARY_BANK.search(text)
    acct_match = BENEFICIARY_ACCOUNT.search(text)
    footer_date_match = FOOTER_PAYMENT_DATE.search(text)
    remitting_match = REMITTING_BANK.search(text)

    remittance_amount = to_decimal(remittance_match.group(1))
    lines = _parse_lines(all_lines)

    row_sum = sum((line.invoice_amount for line in lines), Decimal("0"))
    sum_check_passed = row_sum == remittance_amount

    parse_warning = None
    if not sum_check_passed:
        parse_warning = (
            f"parse warning: sum check failed "
            f"(rows sum {row_sum}, remittance {remittance_amount})"
        )

    non_tnd = [ln for ln in lines if ln.currency != "TND"]
    if non_tnd:
        parse_warning = (parse_warning or "") + " Non-TND currency detected."

    return ParsedPaymentAdvice(
        advice_date=_parse_eu_date(date_match.group(1)),
        account_number=account_match.group(1) if account_match else None,
        beneficiary_bank=bank_match.group(1).strip() if bank_match else None,
        beneficiary_account_masked=acct_match.group(1).strip() if acct_match else None,
        remittance_amount=remittance_amount,
        footer_payment_date=_parse_eu_date(footer_date_match.group(1))
        if footer_date_match
        else None,
        remitting_bank=remitting_match.group(1).strip() if remitting_match else None,
        lines=lines,
        sum_check_passed=sum_check_passed,
        parse_warning=parse_warning,
    )
