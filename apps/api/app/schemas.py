from typing import Generic, Literal, TypeVar

from pydantic import BaseModel, ConfigDict, Field

T = TypeVar("T")


class Meta(BaseModel):
    status: Literal["available", "unavailable"] = "available"
    currency: str = "USD"
    unit: str = "USD_millions"
    accounting_standard: str = "US_GAAP"
    period_type: str = "duration"
    dataset_version: str = "phase2-v1"
    presentation: str = "Latest available annual report presentation per metric and fiscal year; source versions retained"
    message: str | None = None


class Response(BaseModel, Generic[T]):
    data: T
    meta: Meta = Meta()


class Source(BaseModel):
    fact_id: int | str
    metric_id: str
    fiscal_year: int
    period_start: str
    period_end: str
    value: float
    reported_value: float
    currency: str
    unit: str
    period_type: str
    accounting_standard: str
    filing_id: str
    title: str
    url: str
    sec_url: str
    location: str
    accounting_concept: str
    version: str
    reported_at: str
    verified_at: str
    verification_status: str
    normalization: str
    local_document_url: str | None = None
    document_sha256: str | None = None
    evidence_location: str | None = None
    excerpt: str | None = None
    note: str | None = None
    fact_type: str = "financial"
    classification_basis: str | None = None


class PeriodValue(BaseModel):
    fiscal_year: int
    period_start: str
    period_end: str
    value: float | None
    yoy_percent: float | None
    yoy_unavailable_reason: str | None
    percent_of_revenue: float | None
    source: Source | None
    yoy_input_fact_ids: list[int | str]
    revenue_input_fact_id: int | None
    inputs: list[Source] = Field(default_factory=list)
    versions: list[Source] = Field(default_factory=list)
    unavailable_reason: str | None = None
    notes: str | None = None


class DocumentSource(BaseModel):
    filing_id: str
    title: str
    url: str
    version: str
    location: str
    document_sha256: str
    local_document_url: str
    verified_at: str


class ResearchEvidence(BaseModel):
    id: str
    segment_key: str
    fiscal_year: int
    title: str
    text: str
    evidence_type: Literal["reported_fact", "management_explanation", "analyst_interpretation"]
    review_status: str
    classification_basis: str
    comparability_note: str
    source: DocumentSource


class Metric(BaseModel):
    id: str
    label: str
    definition: str
    statement: str
    kind: Literal["reported", "calculated"] = "reported"
    unit: str = "USD_millions"
    formula: str | None = None
    category: str | None = None
    values: list[PeriodValue]
    research_evidence: list[ResearchEvidence] = Field(default_factory=list)


class Statement(BaseModel):
    fiscal_years: list[int]
    metrics: list[Metric]
    yoy_formula: str = "(current / previous - 1) × 100"
    revenue_share_formula: str = "line item / total revenue × 100"


class CompanyOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    name: str
    ticker: str
    exchange: str
    cik: str
    fiscal_year_end: str
    available_fiscal_years: list[int]
    data_as_of: str


class Calculation(BaseModel):
    id: str
    label: str
    fiscal_year: int
    value: float | None
    unit: str
    kind: Literal["calculated"] = "calculated"
    formula: str
    input_fact_ids: list[int]
    definition: str = ""
    category: str = ""
    inputs: list[Source] = Field(default_factory=list)
    unavailable_reason: str | None = None
    notes: str | None = None
    period_start: str = ""
    period_end: str = ""
    yoy_percent: float | None = None
