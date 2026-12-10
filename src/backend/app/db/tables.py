"""SQLAlchemy tabloları — `docs/02_ARCHITECTURE.md` → Veritabanı Şeması (ERD) ile birebir."""

import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import (
    JSON,
    CheckConstraint,
    DateTime,
    ForeignKey,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


def utcnow() -> datetime:
    return datetime.now(UTC)


# Postgres'te JSONB; testlerdeki SQLite'ta düz JSON.
JsonDocument = JSON().with_variant(JSONB(), "postgresql")


class Base(DeclarativeBase):
    pass


class PedigreeRow(Base):
    __tablename__ = "pedigrees"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    # Paylaşım bağlantısı; sıralı kimlik yerine rastgele, böylece başkasının kaydı tahmin edilemez.
    slug: Mapped[str] = mapped_column(String(32), unique=True)
    title: Mapped[str] = mapped_column(String(80))
    description: Mapped[str] = mapped_column(Text, default="")
    allele_freq: Mapped[float]
    penetrance: Mapped[float]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow
    )


class IndividualRow(Base):
    __tablename__ = "individuals"
    __table_args__ = (
        UniqueConstraint("pedigree_id", "key", name="uq_individuals_pedigree_key"),
        # Tek ebeveynli birey yapısal hatadır; editör eksik eşi bilinmeyen olarak ekler.
        CheckConstraint(
            "(father_id IS NULL) = (mother_id IS NULL)", name="ck_individuals_both_parents"
        ),
        CheckConstraint("sex IN ('M', 'F', 'U')", name="ck_individuals_sex"),
        CheckConstraint(
            "phenotype IN ('affected', 'unaffected', 'unknown')", name="ck_individuals_phenotype"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    pedigree_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("pedigrees.id", ondelete="CASCADE"), index=True
    )
    key: Mapped[str] = mapped_column(String(20))
    label: Mapped[str | None] = mapped_column(String(40))
    sex: Mapped[str] = mapped_column(String(1))
    phenotype: Mapped[str] = mapped_column(String(12))
    father_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("individuals.id"))
    mother_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("individuals.id"))
    sort_order: Mapped[int]


class AnalysisRunRow(Base):
    __tablename__ = "analysis_runs"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    # Kaydedilmemiş soyağacı da analiz edilebilir; kayıt silinince analiz kaydı kalır.
    pedigree_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("pedigrees.id", ondelete="SET NULL")
    )
    individual_count: Mapped[int]
    duration_ms: Mapped[int]
    summary: Mapped[dict[str, Any]] = mapped_column(JsonDocument)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
