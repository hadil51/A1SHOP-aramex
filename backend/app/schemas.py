from datetime import date, datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class DecimalStrMixin(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class ManifestShipmentPreview(BaseModel):
    row_id: int
    shipment_no: str
    shipper_reference: str | None = None
    receiver_name: str
    receiver_phone: str
    destination_city: str
    weight_kg: str
    pcs: int
    price_dinars: str | None = None


class ManifestPreviewResponse(BaseModel):
    manifest_ext_id: str
    manifest_date: date
    printed_date: date | None
    total_shipments_declared: int
    total_weight_declared: str
    parsed_row_count: int
    parse_warning: str | None
    rows: list[ManifestShipmentPreview]
    rejected_rows: list[dict] = Field(default_factory=list)


class ManifestUploadResponse(ManifestPreviewResponse):
    id: UUID
    resolved_orphans: int = 0


class PaymentLinePreview(BaseModel):
    document_number: str
    reference: str
    line_type: str
    payment_date: date | None
    currency: str
    invoice_amount: str
    withholding_tax: str
    description: str


class PaymentAdvicePreviewResponse(BaseModel):
    advice_date: date
    account_number: str | None
    beneficiary_bank: str | None
    beneficiary_account_masked: str | None
    remittance_amount: str
    footer_payment_date: date | None
    remitting_bank: str | None
    sum_check_passed: bool
    parse_warning: str | None
    lines: list[PaymentLinePreview]


class PaymentAdviceUploadResponse(PaymentAdvicePreviewResponse):
    id: UUID
    matched_count: int
    orphan_count: int
    duplicate_count: int


class ShipmentPriceUpdate(BaseModel):
    price_dinars: str


class ShipmentDeliveryUpdate(BaseModel):
    delivery_status: Literal["delivered", "returned_refused"] | None


class ShipmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    shipment_no: str
    receiver_name: str | None
    destination_city: str | None
    price_dinars: str | None
    paid_amount: str | None
    variance: str | None
    status: str
    delivery_status: str | None
    delivery_status_label: str | None
    payment_date: date | None
    payment_advice_id: UUID | None
    manifest_ext_id: str | None
    manifest_date: date | None
    price_missing: bool


class ReconciliationSummary(BaseModel):
    total_shipments: int
    paid_count: int
    pending_count: int
    returned_count: int
    total_expected: str
    total_received: str
    variance_total: str
    orphan_count: int
    duplicate_count: int
    alert_count: int


class PaymentAdviceSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    advice_date: date
    remittance_amount: str
    sum_check_passed: bool | None
    source_filename: str | None
    uploaded_at: datetime
    line_count: int
    matched_count: int


class PaymentAdviceDetail(PaymentAdviceSummary):
    account_number: str | None
    beneficiary_bank: str | None
    beneficiary_account_masked: str | None
    remitting_bank: str | None
    parse_warning: str | None
    lines: list[PaymentLinePreview]


class AlertItem(BaseModel):
    id: str
    alert_type: str
    severity: str
    message: str
    created_at: datetime | None = None
    reviewed: bool = False
    metadata: dict = Field(default_factory=dict)


class MarkReviewedRequest(BaseModel):
    alert_key: str
