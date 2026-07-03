import uuid
from datetime import date, datetime

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import Uuid

from .database import Base


class Manifest(Base):
    __tablename__ = "manifests"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    manifest_ext_id: Mapped[str] = mapped_column(String, nullable=False)
    manifest_date: Mapped[date] = mapped_column(Date, nullable=False)
    printed_date: Mapped[date | None] = mapped_column(Date)
    total_shipments_declared: Mapped[int | None] = mapped_column(Integer)
    total_weight_declared: Mapped[float | None] = mapped_column(Numeric(10, 3))
    parsed_row_count: Mapped[int | None] = mapped_column(Integer)
    parse_warning: Mapped[str | None] = mapped_column(Text)
    source_filename: Mapped[str | None] = mapped_column(String)
    source_pdf_storage_path: Mapped[str | None] = mapped_column(String)
    uploaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    shipments: Mapped[list["Shipment"]] = relationship(back_populates="manifest")


class Shipment(Base):
    __tablename__ = "shipments"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    manifest_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("manifests.id"), nullable=False)
    shipment_no: Mapped[str] = mapped_column(String, unique=True, nullable=False, index=True)
    shipper_reference: Mapped[str | None] = mapped_column(String)
    receiver_name: Mapped[str | None] = mapped_column(String)
    receiver_phone: Mapped[str | None] = mapped_column(String)
    destination_city: Mapped[str | None] = mapped_column(String)
    weight_kg: Mapped[float | None] = mapped_column(Numeric(10, 3))
    pcs: Mapped[int | None] = mapped_column(Integer)
    price_dinars: Mapped[float | None] = mapped_column(Numeric(12, 3))
    delivery_status: Mapped[str | None] = mapped_column(String)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    manifest: Mapped["Manifest"] = relationship(back_populates="shipments")
    payment_lines: Mapped[list["PaymentLine"]] = relationship(back_populates="matched_shipment")


class PaymentAdvice(Base):
    __tablename__ = "payment_advices"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    advice_date: Mapped[date] = mapped_column(Date, nullable=False)
    account_number: Mapped[str | None] = mapped_column(String)
    beneficiary_bank: Mapped[str | None] = mapped_column(String)
    beneficiary_account_masked: Mapped[str | None] = mapped_column(String)
    remittance_amount: Mapped[float] = mapped_column(Numeric(12, 3), nullable=False)
    remitting_bank: Mapped[str | None] = mapped_column(String)
    sum_check_passed: Mapped[bool | None] = mapped_column(Boolean)
    source_filename: Mapped[str | None] = mapped_column(String)
    source_pdf_storage_path: Mapped[str | None] = mapped_column(String)
    uploaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    lines: Mapped[list["PaymentLine"]] = relationship(back_populates="payment_advice")


class PaymentLine(Base):
    __tablename__ = "payment_lines"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    payment_advice_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("payment_advices.id"), nullable=False
    )
    document_number: Mapped[str] = mapped_column(String, nullable=False)
    reference: Mapped[str] = mapped_column(String, nullable=False, index=True)
    line_type: Mapped[str] = mapped_column(String, nullable=False)
    payment_date: Mapped[date | None] = mapped_column(Date)
    currency: Mapped[str | None] = mapped_column(String, default="TND")
    invoice_amount: Mapped[float] = mapped_column(Numeric(12, 3), nullable=False)
    withholding_tax: Mapped[float | None] = mapped_column(Numeric(12, 3), default=0)
    description: Mapped[str | None] = mapped_column(String)
    matched_shipment_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("shipments.id")
    )
    is_orphan: Mapped[bool] = mapped_column(Boolean, default=False)
    is_duplicate: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    payment_advice: Mapped["PaymentAdvice"] = relationship(back_populates="lines")
    matched_shipment: Mapped["Shipment | None"] = relationship(back_populates="payment_lines")


class ReviewedAlert(Base):
    __tablename__ = "reviewed_alerts"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    alert_key: Mapped[str] = mapped_column(String, unique=True, nullable=False)
    reviewed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
