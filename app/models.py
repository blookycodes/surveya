from datetime import datetime, timezone
from sqlalchemy import JSON, DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    username: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(20), index=True)
    full_name: Mapped[str | None] = mapped_column(String(150), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Parcel(Base):
    __tablename__ = "parcels"
    __table_args__ = (UniqueConstraint("village", "survey_no", name="uq_parcel_village_survey"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    village: Mapped[str] = mapped_column(String(120), index=True)
    survey_no: Mapped[str] = mapped_column(String(60), index=True)
    area_acres: Mapped[float] = mapped_column(Float)
    polygon: Mapped[dict] = mapped_column(JSON)


class LandRecord(Base):
    __tablename__ = "land_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    village: Mapped[str] = mapped_column(String(120), index=True)
    district: Mapped[str] = mapped_column(String(120), index=True)
    language: Mapped[str] = mapped_column(String(32), default="eng")
    scan_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    confidence: Mapped[float] = mapped_column(Float, default=0.0)
    parcel_id: Mapped[int | None] = mapped_column(ForeignKey("parcels.id"), nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="captured", index=True)
    ownership_history: Mapped[list] = mapped_column(JSON, default=list)
    review_comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow
    )

    parcel: Mapped[Parcel | None] = relationship("Parcel")
    fields: Mapped[list["ExtractedField"]] = relationship(
        "ExtractedField", back_populates="record", cascade="all, delete-orphan"
    )
    checks: Mapped[list["ValidationCheck"]] = relationship(
        "ValidationCheck", back_populates="record", cascade="all, delete-orphan"
    )
    audit_entries: Mapped[list["AuditEntry"]] = relationship("AuditEntry", back_populates="record")


class ExtractedField(Base):
    __tablename__ = "extracted_fields"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    record_id: Mapped[int] = mapped_column(
        ForeignKey("land_records.id", ondelete="CASCADE"), index=True
    )
    name: Mapped[str] = mapped_column(String(32))
    value: Mapped[str] = mapped_column(String(500))
    confidence: Mapped[float] = mapped_column(Float)

    record: Mapped[LandRecord] = relationship("LandRecord", back_populates="fields")


class ValidationCheck(Base):
    __tablename__ = "validation_checks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    record_id: Mapped[int] = mapped_column(
        ForeignKey("land_records.id", ondelete="CASCADE"), index=True
    )
    type: Mapped[str] = mapped_column(String(32))
    result: Mapped[str] = mapped_column(String(16))
    detail: Mapped[str] = mapped_column(Text)

    record: Mapped[LandRecord] = relationship("LandRecord", back_populates="checks")


class AuditEntry(Base):
    __tablename__ = "audit_entries"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    record_id: Mapped[int | None] = mapped_column(
        ForeignKey("land_records.id"), nullable=True, index=True
    )
    actor: Mapped[str] = mapped_column(String(120))
    action: Mapped[str] = mapped_column(String(64))
    payload: Mapped[dict] = mapped_column(JSON, default=dict)
    timestamp: Mapped[str] = mapped_column(String(64))
    prev_hash: Mapped[str] = mapped_column(String(64))
    hash: Mapped[str] = mapped_column(String(64))

    record: Mapped[LandRecord | None] = relationship("LandRecord", back_populates="audit_entries")
