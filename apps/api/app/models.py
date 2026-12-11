from datetime import date
from decimal import Decimal

from sqlalchemy import CheckConstraint, ForeignKey, Numeric, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Company(Base):
    __tablename__ = "companies"
    id: Mapped[str] = mapped_column(primary_key=True)
    name: Mapped[str]
    ticker: Mapped[str]
    exchange: Mapped[str]
    cik: Mapped[str]
    fiscal_year_end: Mapped[str]


class Filing(Base):
    __tablename__ = "filings"
    id: Mapped[str] = mapped_column(primary_key=True)
    company_id: Mapped[str] = mapped_column(ForeignKey("companies.id"))
    title: Mapped[str]
    filing_type: Mapped[str]
    fiscal_year: Mapped[int]
    period_end: Mapped[date]
    reported_at: Mapped[date]
    publication_date: Mapped[date | None]
    source_url: Mapped[str]
    sec_url: Mapped[str]
    version: Mapped[str]
    local_reference: Mapped[str]
    verification_status: Mapped[str]
    verified_at: Mapped[date]
    verification_method: Mapped[str]
    dataset_hash: Mapped[str]


class MetricDefinition(Base):
    __tablename__ = "metric_definitions"
    id: Mapped[str] = mapped_column(primary_key=True)
    label: Mapped[str]
    statement: Mapped[str]
    definition: Mapped[str]
    source_row: Mapped[str]
    accounting_concept: Mapped[str]
    sort_order: Mapped[int]


class FinancialFact(Base):
    __tablename__ = "financial_facts"
    __table_args__ = (
        UniqueConstraint("company_id", "metric_id", "fiscal_year", "source_filing_id"),
        CheckConstraint("period_type IN ('duration', 'instant')"),
        CheckConstraint("period_start <= period_end"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    company_id: Mapped[str] = mapped_column(ForeignKey("companies.id"))
    metric_id: Mapped[str] = mapped_column(ForeignKey("metric_definitions.id"))
    period_start: Mapped[date]
    period_end: Mapped[date]
    fiscal_year: Mapped[int]
    fiscal_quarter: Mapped[int | None]
    period_type: Mapped[str]
    value: Mapped[Decimal] = mapped_column(Numeric(24, 6))
    reported_value: Mapped[Decimal] = mapped_column(Numeric(24, 6))
    unit: Mapped[str]
    currency: Mapped[str]
    accounting_standard: Mapped[str]
    source_filing_id: Mapped[str] = mapped_column(ForeignKey("filings.id"))
    source_location: Mapped[str]
    normalization: Mapped[str]
    reported_at: Mapped[date]
    verification_status: Mapped[str]


class BusinessSegment(Base):
    __tablename__ = "business_segments"
    id: Mapped[str] = mapped_column(primary_key=True)
    company_id: Mapped[str] = mapped_column(ForeignKey("companies.id"))
    name: Mapped[str]
    classification_version: Mapped[str]


class SegmentFact(Base):
    __tablename__ = "segment_facts"
    __table_args__ = (UniqueConstraint("segment_id", "metric_id", "fiscal_year", "source_filing_id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    segment_id: Mapped[str] = mapped_column(ForeignKey("business_segments.id"))
    metric_id: Mapped[str] = mapped_column(ForeignKey("metric_definitions.id"))
    fiscal_year: Mapped[int]
    period_start: Mapped[date]
    period_end: Mapped[date]
    value: Mapped[Decimal] = mapped_column(Numeric(24, 6))
    unit: Mapped[str]
    currency: Mapped[str]
    source_filing_id: Mapped[str] = mapped_column(ForeignKey("filings.id"))
    source_location: Mapped[str]


class DataImport(Base):
    __tablename__ = "data_imports"
    id: Mapped[str] = mapped_column(primary_key=True)
    manifest_hash: Mapped[str]


class FactEvidence(Base):
    __tablename__ = "fact_evidence"
    __table_args__ = (UniqueConstraint("fact_id", "filing_id", "location"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    fact_id: Mapped[int] = mapped_column(ForeignKey("financial_facts.id"))
    filing_id: Mapped[str] = mapped_column(ForeignKey("filings.id"))
    location: Mapped[str]
    raw_cells: Mapped[str]
    excerpt: Mapped[str]
    note: Mapped[str]


class SegmentEvidence(Base):
    __tablename__ = "segment_evidence"
    __table_args__ = (UniqueConstraint("fact_id", "filing_id", "location"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    fact_id: Mapped[int] = mapped_column(ForeignKey("segment_facts.id"))
    filing_id: Mapped[str] = mapped_column(ForeignKey("filings.id"))
    classification_basis: Mapped[str]
    reported_value: Mapped[Decimal] = mapped_column(Numeric(24, 6))
    location: Mapped[str]
    raw_cells: Mapped[str]
    excerpt: Mapped[str]
    note: Mapped[str]
    verification_status: Mapped[str]
    verified_at: Mapped[date]


class BusinessDisclosure(Base):
    __tablename__ = "business_disclosures"
    __table_args__ = (
        CheckConstraint("evidence_type IN ('reported_fact', 'management_explanation', 'analyst_interpretation')"),
        CheckConstraint("measure IN ('growth_rate', 'absolute_amount', 'narrative')"),
    )
    id: Mapped[str] = mapped_column(primary_key=True)
    segment_key: Mapped[str]
    fiscal_year: Mapped[int]
    source_filing_id: Mapped[str] = mapped_column(ForeignKey("filings.id"))
    evidence_type: Mapped[str]
    review_status: Mapped[str]
    reviewed_by: Mapped[str | None]
    title: Mapped[str]
    text: Mapped[str]
    source_location: Mapped[str]
    classification_basis: Mapped[str]
    topics: Mapped[str]
    value: Mapped[Decimal | None] = mapped_column(Numeric(24, 6))
    reported_value: Mapped[Decimal | None] = mapped_column(Numeric(24, 6))
    unit: Mapped[str]
    currency: Mapped[str]
    driver_id: Mapped[str | None]
    measure: Mapped[str]
    note: Mapped[str]
    verified_at: Mapped[date]
