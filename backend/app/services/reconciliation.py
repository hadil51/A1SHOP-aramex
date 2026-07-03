from __future__ import annotations

import uuid
from decimal import Decimal
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..models import PaymentAdvice, PaymentLine, Shipment
from ..parsers.decimal_utils import to_decimal


async def match_payment_lines(session: AsyncSession) -> tuple[int, int, int]:
    """Run matching and duplicate detection. Returns (matched, orphan, duplicate)."""
    result = await session.execute(
        select(PaymentLine).where(PaymentLine.line_type == "shipment_payment")
    )
    lines = result.scalars().all()

    shipment_result = await session.execute(select(Shipment))
    shipments = {s.shipment_no: s for s in shipment_result.scalars().all()}

    ref_counts: dict[str, list[PaymentLine]] = {}
    for line in lines:
        ref_counts.setdefault(line.reference, []).append(line)

    duplicate_refs = {ref for ref, group in ref_counts.items() if len(group) > 1}

    matched = orphan = duplicate = 0
    for line in lines:
        line.is_duplicate = line.reference in duplicate_refs
        if line.is_duplicate:
            duplicate += 1

        shipment = shipments.get(line.reference)
        if shipment:
            line.matched_shipment_id = shipment.id
            line.is_orphan = False
            matched += 1
        else:
            line.matched_shipment_id = None
            line.is_orphan = True
            orphan += 1

    await session.flush()
    return matched, orphan, duplicate


async def relink_orphans(session: AsyncSession, new_shipment_nos: set[str]) -> int:
    if not new_shipment_nos:
        return 0

    result = await session.execute(
        select(PaymentLine).where(
            PaymentLine.line_type == "shipment_payment",
            PaymentLine.is_orphan.is_(True),
            PaymentLine.reference.in_(new_shipment_nos),
        )
    )
    orphan_lines = result.scalars().all()
    if not orphan_lines:
        return 0

    shipment_result = await session.execute(
        select(Shipment).where(Shipment.shipment_no.in_(new_shipment_nos))
    )
    shipments = {s.shipment_no: s for s in shipment_result.scalars().all()}

    resolved = 0
    for line in orphan_lines:
        shipment = shipments.get(line.reference)
        if shipment:
            line.matched_shipment_id = shipment.id
            line.is_orphan = False
            resolved += 1

    await session.flush()
    await match_payment_lines(session)
    return resolved


def derive_shipment_status(
    shipment: Shipment,
    payment_lines: list[PaymentLine],
) -> tuple[str, Decimal | None, Decimal | None, bool]:
    """Returns (status, paid_amount, variance, price_missing)."""
    price_missing = shipment.price_dinars is None

    if shipment.delivery_status == "returned_refused":
        return "RETURNED_NO_PAYMENT", None, None, price_missing

    active_lines = [pl for pl in payment_lines if pl.line_type == "shipment_payment"]

    if not active_lines:
        return "PENDING", None, None, price_missing

    if any(pl.is_duplicate for pl in active_lines):
        paid = active_lines[0].invoice_amount
        paid_dec = to_decimal(str(paid))
        if price_missing:
            return "PAID_DUPLICATE_FLAG", paid_dec, None, True
        price = to_decimal(str(shipment.price_dinars))
        variance = paid_dec - price
        if variance != Decimal("0"):
            return "PAID_DUPLICATE_FLAG", paid_dec, variance, False
        return "PAID_DUPLICATE_FLAG", paid_dec, Decimal("0"), False

    paid = active_lines[0].invoice_amount
    paid_dec = to_decimal(str(paid))

    if price_missing:
        return "PAID", paid_dec, None, True

    price = to_decimal(str(shipment.price_dinars))
    variance = paid_dec - price
    if variance != Decimal("0"):
        return "PAID_VARIANCE", paid_dec, variance, False
    return "PAID", paid_dec, Decimal("0"), False
