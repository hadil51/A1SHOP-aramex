from __future__ import annotations

from decimal import Decimal
from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from ..database import get_db
from ..models import Manifest, PaymentAdvice, PaymentLine, ReviewedAlert, Shipment
from ..parsers.decimal_utils import decimal_to_str, to_decimal
from ..parsers.manifest import parse_manifest_pdf
from ..parsers.payment_advice import parse_payment_advice_pdf
from ..schemas import (
    AlertItem,
    ManifestPreviewResponse,
    ManifestShipmentPreview,
    ManifestUploadResponse,
    MarkReviewedRequest,
    PaymentAdviceDetail,
    PaymentAdvicePreviewResponse,
    PaymentAdviceSummary,
    PaymentAdviceUploadResponse,
    PaymentLinePreview,
    ReconciliationSummary,
    ShipmentDeliveryUpdate,
    ShipmentPriceUpdate,
    ShipmentResponse,
)
from ..services.reconciliation import derive_shipment_status, match_payment_lines, relink_orphans
from ..services.storage import store_pdf

router = APIRouter()

PAID_STATUSES = {"PAID", "PAID_VARIANCE", "PAID_DUPLICATE_FLAG"}

DELIVERY_LABELS = {
    "delivered": "Delivered",
    "returned_refused": "Returned / Refused",
}


def _delivery_label(delivery_status: str | None) -> str | None:
    if delivery_status is None:
        return None
    return DELIVERY_LABELS.get(delivery_status, delivery_status)


def _build_shipment_response(shipment: Shipment) -> ShipmentResponse:
    status_val, paid, variance, price_missing = derive_shipment_status(shipment, shipment.payment_lines)
    payment_line = next((pl for pl in shipment.payment_lines if pl.line_type == "shipment_payment"), None)
    return ShipmentResponse(
        id=shipment.id,
        shipment_no=shipment.shipment_no,
        receiver_name=shipment.receiver_name,
        destination_city=shipment.destination_city,
        price_dinars=decimal_to_str(to_decimal(str(shipment.price_dinars))) if shipment.price_dinars is not None else None,
        paid_amount=decimal_to_str(paid) if paid is not None else None,
        variance=decimal_to_str(variance) if variance is not None else None,
        status=status_val,
        delivery_status=shipment.delivery_status,
        delivery_status_label=_delivery_label(shipment.delivery_status),
        payment_date=payment_line.payment_date if payment_line else None,
        payment_advice_id=payment_line.payment_advice_id if payment_line else None,
        manifest_ext_id=shipment.manifest.manifest_ext_id if shipment.manifest else None,
        manifest_date=shipment.manifest.manifest_date if shipment.manifest else None,
        price_missing=price_missing,
    )


def _manifest_preview(parsed, rejected_rows=None) -> ManifestPreviewResponse:
    return ManifestPreviewResponse(
        manifest_ext_id=parsed.manifest_ext_id,
        manifest_date=parsed.manifest_date,
        printed_date=parsed.printed_date,
        total_shipments_declared=parsed.total_shipments_declared,
        total_weight_declared=decimal_to_str(parsed.total_weight_declared),
        parsed_row_count=parsed.parsed_row_count,
        parse_warning=parsed.parse_warning,
        rows=[
            ManifestShipmentPreview(
                row_id=r.row_id,
                shipment_no=r.shipment_no,
                shipper_reference=r.shipper_reference,
                receiver_name=r.receiver_name,
                receiver_phone=r.receiver_phone,
                destination_city=r.destination_city,
                weight_kg=decimal_to_str(r.weight_kg),
                pcs=r.pcs,
            )
            for r in parsed.rows
        ],
        rejected_rows=rejected_rows or [],
    )


def _advice_preview(parsed) -> PaymentAdvicePreviewResponse:
    return PaymentAdvicePreviewResponse(
        advice_date=parsed.advice_date,
        account_number=parsed.account_number,
        beneficiary_bank=parsed.beneficiary_bank,
        beneficiary_account_masked=parsed.beneficiary_account_masked,
        remittance_amount=decimal_to_str(parsed.remittance_amount),
        footer_payment_date=parsed.footer_payment_date,
        remitting_bank=parsed.remitting_bank,
        sum_check_passed=parsed.sum_check_passed,
        parse_warning=parsed.parse_warning,
        lines=[
            PaymentLinePreview(
                document_number=ln.document_number,
                reference=ln.reference,
                line_type=ln.line_type,
                payment_date=ln.payment_date,
                currency=ln.currency,
                invoice_amount=decimal_to_str(ln.invoice_amount),
                withholding_tax=decimal_to_str(ln.withholding_tax),
                description=ln.description,
            )
            for ln in parsed.lines
        ],
    )


@router.post("/manifests/preview", response_model=ManifestPreviewResponse)
async def preview_manifest(file: UploadFile = File(...)):
    content = await file.read()
    try:
        parsed = parse_manifest_pdf(content)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return _manifest_preview(parsed)


@router.post("/manifests/upload", response_model=ManifestUploadResponse)
async def upload_manifest(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
):
    content = await file.read()
    try:
        parsed = parse_manifest_pdf(content)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    storage_path = await store_pdf(content, file.filename or "manifest.pdf", "manifests")

    manifest = Manifest(
        manifest_ext_id=parsed.manifest_ext_id,
        manifest_date=parsed.manifest_date,
        printed_date=parsed.printed_date,
        total_shipments_declared=parsed.total_shipments_declared,
        total_weight_declared=float(parsed.total_weight_declared),
        parsed_row_count=parsed.parsed_row_count,
        parse_warning=parsed.parse_warning,
        source_filename=file.filename,
        source_pdf_storage_path=storage_path,
    )
    db.add(manifest)
    await db.flush()

    rejected_rows = []
    inserted_nos: set[str] = set()
    for row in parsed.rows:
        shipment = Shipment(
            manifest_id=manifest.id,
            shipment_no=row.shipment_no,
            shipper_reference=row.shipper_reference,
            receiver_name=row.receiver_name,
            receiver_phone=row.receiver_phone,
            destination_city=row.destination_city,
            weight_kg=float(row.weight_kg),
            pcs=row.pcs,
        )
        try:
            async with db.begin_nested():
                db.add(shipment)
                await db.flush()
            inserted_nos.add(row.shipment_no)
        except IntegrityError:
            rejected_rows.append(
                {"shipment_no": row.shipment_no, "reason": "duplicate shipment number already exists"}
            )

    resolved = await relink_orphans(db, inserted_nos)
    await db.commit()
    await db.refresh(manifest)

    preview = _manifest_preview(parsed, rejected_rows)
    return ManifestUploadResponse(id=manifest.id, resolved_orphans=resolved, **preview.model_dump())


@router.post("/payment-advices/preview", response_model=PaymentAdvicePreviewResponse)
async def preview_payment_advice(file: UploadFile = File(...)):
    content = await file.read()
    try:
        parsed = parse_payment_advice_pdf(content)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return _advice_preview(parsed)


@router.post("/payment-advices/upload", response_model=PaymentAdviceUploadResponse)
async def upload_payment_advice(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
):
    content = await file.read()
    try:
        parsed = parse_payment_advice_pdf(content)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    storage_path = await store_pdf(content, file.filename or "advice.pdf", "payment-advices")

    advice = PaymentAdvice(
        advice_date=parsed.advice_date,
        account_number=parsed.account_number,
        beneficiary_bank=parsed.beneficiary_bank,
        beneficiary_account_masked=parsed.beneficiary_account_masked,
        remittance_amount=float(parsed.remittance_amount),
        remitting_bank=parsed.remitting_bank,
        sum_check_passed=parsed.sum_check_passed,
        source_filename=file.filename,
        source_pdf_storage_path=storage_path,
    )
    db.add(advice)
    await db.flush()

    for line in parsed.lines:
        db.add(
            PaymentLine(
                payment_advice_id=advice.id,
                document_number=line.document_number,
                reference=line.reference,
                line_type=line.line_type,
                payment_date=line.payment_date,
                currency=line.currency,
                invoice_amount=float(line.invoice_amount),
                withholding_tax=float(line.withholding_tax or 0),
                description=line.description,
            )
        )

    await db.flush()
    matched, orphan, duplicate = await match_payment_lines(db)
    await db.commit()
    await db.refresh(advice)

    preview = _advice_preview(parsed)
    return PaymentAdviceUploadResponse(
        id=advice.id,
        matched_count=matched,
        orphan_count=orphan,
        duplicate_count=duplicate,
        **preview.model_dump(),
    )


@router.get("/shipments", response_model=list[ShipmentResponse])
async def list_shipments(
    status: str | None = Query(None),
    city: str | None = Query(None),
    manifest_id: UUID | None = Query(None),
    db: AsyncSession = Depends(get_db),
):
    query = select(Shipment).options(selectinload(Shipment.manifest), selectinload(Shipment.payment_lines))
    if city:
        query = query.where(Shipment.destination_city.ilike(f"%{city}%"))
    if manifest_id:
        query = query.where(Shipment.manifest_id == manifest_id)

    result = await db.execute(query)
    shipments = result.scalars().unique().all()

    responses: list[ShipmentResponse] = []
    for s in shipments:
        response = _build_shipment_response(s)
        if status and response.status != status:
            continue
        responses.append(response)
    return responses


@router.patch("/shipments/{shipment_id}/price", response_model=ShipmentResponse)
async def update_shipment_price(
    shipment_id: UUID,
    body: ShipmentPriceUpdate,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Shipment)
        .where(Shipment.id == shipment_id)
        .options(selectinload(Shipment.manifest), selectinload(Shipment.payment_lines))
    )
    shipment = result.scalar_one_or_none()
    if not shipment:
        raise HTTPException(status_code=404, detail="Shipment not found")

    shipment.price_dinars = float(to_decimal(body.price_dinars))
    await db.commit()
    await db.refresh(shipment)

    return _build_shipment_response(shipment)


@router.patch("/shipments/{shipment_id}/delivery-status", response_model=ShipmentResponse)
async def update_shipment_delivery_status(
    shipment_id: UUID,
    body: ShipmentDeliveryUpdate,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Shipment)
        .where(Shipment.id == shipment_id)
        .options(selectinload(Shipment.manifest), selectinload(Shipment.payment_lines))
    )
    shipment = result.scalar_one_or_none()
    if not shipment:
        raise HTTPException(status_code=404, detail="Shipment not found")

    shipment.delivery_status = body.delivery_status
    await db.commit()
    await db.refresh(shipment)

    return _build_shipment_response(shipment)


@router.get("/reconciliation/summary", response_model=ReconciliationSummary)
async def reconciliation_summary(db: AsyncSession = Depends(get_db)):
    ship_result = await db.execute(
        select(Shipment).options(selectinload(Shipment.payment_lines))
    )
    shipments = ship_result.scalars().unique().all()

    paid_count = pending_count = returned_count = 0
    total_expected = Decimal("0")
    total_received = Decimal("0")
    variance_total = Decimal("0")

    for s in shipments:
        status_val, paid, variance, _price_missing = derive_shipment_status(s, s.payment_lines)
        if status_val == "PENDING":
            pending_count += 1
        elif status_val == "RETURNED_NO_PAYMENT":
            returned_count += 1
        elif status_val in PAID_STATUSES:
            paid_count += 1
            if paid is not None:
                total_received += paid
        if s.delivery_status != "returned_refused" and s.price_dinars is not None:
            total_expected += to_decimal(str(s.price_dinars))
        if variance is not None and status_val in PAID_STATUSES:
            variance_total += variance

    orphan_result = await db.execute(
        select(PaymentLine).where(PaymentLine.is_orphan.is_(True), PaymentLine.line_type == "shipment_payment")
    )
    orphan_count = len(orphan_result.scalars().all())

    dup_result = await db.execute(
        select(PaymentLine).where(PaymentLine.is_duplicate.is_(True), PaymentLine.line_type == "shipment_payment")
    )
    duplicate_count = len(dup_result.scalars().all())

    alerts = await get_alerts(db)
    return ReconciliationSummary(
        total_shipments=len(shipments),
        paid_count=paid_count,
        pending_count=pending_count,
        returned_count=returned_count,
        total_expected=decimal_to_str(total_expected),
        total_received=decimal_to_str(total_received),
        variance_total=decimal_to_str(variance_total),
        orphan_count=orphan_count,
        duplicate_count=duplicate_count,
        alert_count=len([a for a in alerts if not a.reviewed]),
    )


@router.get("/payment-advices", response_model=list[PaymentAdviceSummary])
async def list_payment_advices(db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(PaymentAdvice).options(selectinload(PaymentAdvice.lines)).order_by(PaymentAdvice.advice_date.desc())
    )
    advices = result.scalars().unique().all()
    summaries = []
    for a in advices:
        matched = sum(1 for ln in a.lines if ln.line_type == "shipment_payment" and not ln.is_orphan)
        summaries.append(
            PaymentAdviceSummary(
                id=a.id,
                advice_date=a.advice_date,
                remittance_amount=decimal_to_str(to_decimal(str(a.remittance_amount))),
                sum_check_passed=a.sum_check_passed,
                source_filename=a.source_filename,
                uploaded_at=a.uploaded_at,
                line_count=len(a.lines),
                matched_count=matched,
            )
        )
    return summaries


@router.get("/payment-advices/{advice_id}", response_model=PaymentAdviceDetail)
async def get_payment_advice(advice_id: UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(PaymentAdvice).where(PaymentAdvice.id == advice_id).options(selectinload(PaymentAdvice.lines))
    )
    advice = result.scalar_one_or_none()
    if not advice:
        raise HTTPException(status_code=404, detail="Payment advice not found")

    matched = sum(1 for ln in advice.lines if ln.line_type == "shipment_payment" and not ln.is_orphan)
    return PaymentAdviceDetail(
        id=advice.id,
        advice_date=advice.advice_date,
        remittance_amount=decimal_to_str(to_decimal(str(advice.remittance_amount))),
        sum_check_passed=advice.sum_check_passed,
        source_filename=advice.source_filename,
        uploaded_at=advice.uploaded_at,
        line_count=len(advice.lines),
        matched_count=matched,
        account_number=advice.account_number,
        beneficiary_bank=advice.beneficiary_bank,
        beneficiary_account_masked=advice.beneficiary_account_masked,
        remitting_bank=advice.remitting_bank,
        parse_warning=None,
        lines=[
            PaymentLinePreview(
                document_number=ln.document_number,
                reference=ln.reference,
                line_type=ln.line_type,
                payment_date=ln.payment_date,
                currency=ln.currency or "TND",
                invoice_amount=decimal_to_str(to_decimal(str(ln.invoice_amount))),
                withholding_tax=decimal_to_str(to_decimal(str(ln.withholding_tax or 0))),
                description=ln.description or "",
            )
            for ln in advice.lines
        ],
    )


async def get_alerts(db: AsyncSession) -> list[AlertItem]:
    reviewed_result = await db.execute(select(ReviewedAlert))
    reviewed_keys = {r.alert_key for r in reviewed_result.scalars().all()}

    alerts: list[AlertItem] = []

    orphan_result = await db.execute(
        select(PaymentLine).where(PaymentLine.is_orphan.is_(True), PaymentLine.line_type == "shipment_payment")
    )
    for line in orphan_result.scalars().all():
        key = f"orphan:{line.id}"
        alerts.append(
            AlertItem(
                id=key,
                alert_type="orphan_payment",
                severity="warning",
                message=f"Payment received for unknown shipment {line.reference} — no matching manifest entry yet.",
                created_at=line.created_at,
                reviewed=key in reviewed_keys,
                metadata={"reference": line.reference, "amount": str(line.invoice_amount)},
            )
        )

    dup_result = await db.execute(
        select(PaymentLine).where(PaymentLine.is_duplicate.is_(True), PaymentLine.line_type == "shipment_payment")
    )
    seen_refs: set[str] = set()
    for line in dup_result.scalars().all():
        if line.reference in seen_refs:
            continue
        seen_refs.add(line.reference)
        key = f"duplicate:{line.reference}"
        alerts.append(
            AlertItem(
                id=key,
                alert_type="duplicate_reference",
                severity="error",
                message=f"Reference {line.reference} was paid in two separate advices — please verify manually.",
                created_at=line.created_at,
                reviewed=key in reviewed_keys,
                metadata={"reference": line.reference},
            )
        )

    manifest_result = await db.execute(select(Manifest).where(Manifest.parse_warning.isnot(None)))
    for m in manifest_result.scalars().all():
        key = f"manifest_warning:{m.id}"
        alerts.append(
            AlertItem(
                id=key,
                alert_type="parse_warning",
                severity="warning",
                message=f"Manifest {m.manifest_ext_id}: {m.parse_warning}",
                created_at=m.uploaded_at,
                reviewed=key in reviewed_keys,
                metadata={"manifest_id": str(m.id)},
            )
        )

    advice_result = await db.execute(
        select(PaymentAdvice).where(PaymentAdvice.sum_check_passed.is_(False))
    )
    for a in advice_result.scalars().all():
        key = f"sum_check:{a.id}"
        alerts.append(
            AlertItem(
                id=key,
                alert_type="sum_check_failure",
                severity="error",
                message=f"Payment advice {a.advice_date}: row sum does not match remittance amount.",
                created_at=a.uploaded_at,
                reviewed=key in reviewed_keys,
                metadata={"advice_id": str(a.id)},
            )
        )

    returned_result = await db.execute(
        select(Shipment)
        .where(Shipment.delivery_status == "returned_refused")
        .options(selectinload(Shipment.payment_lines))
    )
    for shipment in returned_result.scalars().unique().all():
        payment_line = next(
            (pl for pl in shipment.payment_lines if pl.line_type == "shipment_payment"),
            None,
        )
        if not payment_line:
            continue
        key = f"returned_paid:{shipment.id}"
        alerts.append(
            AlertItem(
                id=key,
                alert_type="returned_paid",
                severity="error",
                message=(
                    f"Shipment {shipment.shipment_no} marked returned but received payment "
                    f"{decimal_to_str(to_decimal(str(payment_line.invoice_amount)))} TND — please verify manually."
                ),
                created_at=payment_line.created_at,
                reviewed=key in reviewed_keys,
                metadata={
                    "shipment_id": str(shipment.id),
                    "shipment_no": shipment.shipment_no,
                    "amount": str(payment_line.invoice_amount),
                },
            )
        )

    return alerts


@router.get("/alerts", response_model=list[AlertItem])
async def list_alerts(db: AsyncSession = Depends(get_db)):
    return await get_alerts(db)


@router.post("/alerts/reviewed")
async def mark_alert_reviewed(body: MarkReviewedRequest, db: AsyncSession = Depends(get_db)):
    existing = await db.execute(select(ReviewedAlert).where(ReviewedAlert.alert_key == body.alert_key))
    if existing.scalar_one_or_none():
        return {"ok": True}
    db.add(ReviewedAlert(alert_key=body.alert_key))
    await db.commit()
    return {"ok": True}
