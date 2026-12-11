from typing import Annotated
import hashlib

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import FileResponse
from app.database import ROOT
from app.models import Filing
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Company, MetricDefinition
from app.schemas import Calculation, CompanyOut, Meta, Metric, Response, Source, Statement
from app.services.financials import CALCULATIONS, available_years, calculated_metrics, calculated_metric_details, statement
from app.services.business import business_metric

router = APIRouter(prefix="/api")


def get_session(request: Request):
    with request.app.state.session_factory() as session:
        yield session


DB = Annotated[Session, Depends(get_session)]


def selected_years(session: Session, year: int | None) -> list[int]:
    years = available_years(session)
    if year is not None and year not in years:
        raise HTTPException(422, {"code": "UNAVAILABLE_FISCAL_YEAR", "message": "Select an available fiscal year", "available_fiscal_years": years})
    return [year] if year else years


Year = Annotated[int | None, Query(ge=1900, le=2200)]


@router.get("/health")
def health():
    return {"data": {"status": "ok"}, "meta": {"phase": 3}}


@router.get("/company", response_model=Response[CompanyOut])
def company(session: DB):
    company = session.get(Company, "MSFT")
    years = available_years(session)
    result = CompanyOut.model_validate({**company.__dict__, "available_fiscal_years": years, "data_as_of": f"{max(years)}-06-30"})
    return Response(data=result)


@router.get("/financials/income-statement", response_model=Response[Statement])
def income_statement(session: DB, fiscal_year: Year = None):
    return Response(data=statement(session, "Income Statements", selected_years(session, fiscal_year)))


@router.get("/financials/cash-flow", response_model=Response[Statement])
def cash_flow(session: DB, fiscal_year: Year = None):
    return Response(data=statement(session, "Cash Flows Statements", selected_years(session, fiscal_year)),
                    meta=Meta(message="Latest annual report comparative cash flows. Historical recast versions are retained. Cash CapEx is a positive outflow magnitude, not total AI infrastructure investment."))


@router.get("/financials/ratios", response_model=Response[list[Calculation]])
def ratios(session: DB, fiscal_year: Year = None):
    return Response(data=calculated_metrics(session, selected_years(session, fiscal_year)),
                    meta=Meta(unit="mixed; see each metric", accounting_standard="calculated from verified facts", period_type="mixed: instant and duration", message="ROA and ROE use average opening/closing balances. Debt uses explicit borrowings definitions and excludes lease liabilities."))


@router.get("/financials/balance-sheet", response_model=Response[Statement])
def balance_sheet(session: DB, fiscal_year: Year = None):
    return Response(data=statement(session, "Balance Sheets", selected_years(session, fiscal_year)), meta=Meta(period_type="instant", message="June 30 balances. FY2023 closing balances support FY2024 average-return calculations. Missing rows remain unavailable."))


@router.get("/financials/earnings-quality", response_model=Response[Statement])
def earnings_quality(session: DB, fiscal_year: Year = None):
    return Response(data=statement(session, "Earnings Quality", selected_years(session, fiscal_year)), meta=Meta(accounting_standard="mixed: US_GAAP and Microsoft-reported NON_GAAP", message="Adjusted net income uses Microsoft's FY2026 OpenAI-exclusion reconciliation for all three comparison years; historical adjustment definitions differ."))


@router.get("/overview", response_model=Response[dict])
def overview(session: DB, fiscal_year: Year = None):
    years = selected_years(session, fiscal_year)
    return Response(data={"income": statement(session,"Income Statements",years),
        "balance_sheet": statement(session,"Balance Sheets",years),
        "cash_flow": statement(session,"Cash Flows Statements",years),
        "earnings_quality": statement(session,"Earnings Quality",years),
        "ratios": calculated_metrics(session,years),
        "highlights": statement(session,"Business Highlights",years)},meta=Meta(unit="mixed; see each metric",currency="mixed; see each metric",accounting_standard="mixed: US_GAAP, NON_GAAP, COMPANY_REPORTED and calculated",period_type="mixed: instant and duration"))


@router.get("/filings/{filing_id}/document")
def source_document(filing_id: str, session: DB):
    filing = session.get(Filing,filing_id)
    path = (ROOT / filing.local_reference).resolve() if filing else None
    if not path or not path.is_relative_to(ROOT / "data" / "sources") or path.suffix != ".docx" or not path.is_file():
        raise HTTPException(404,{"code":"DOCUMENT_NOT_FOUND","message":"Source document is unavailable"})
    if hashlib.sha256(path.read_bytes()).hexdigest() != filing.dataset_hash:
        raise HTTPException(409,{"code":"SOURCE_DOCUMENT_CHANGED","message":"Source document checksum changed; import it as a new disclosure version"})
    return FileResponse(path,filename=path.name,media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document")


def get_metric(session: Session, metric_id: str, fiscal_year: int | None) -> Metric:
    if metric_id.startswith(("segment.", "driver.")):
        try:
            return business_metric(session, metric_id, selected_years(session, fiscal_year))
        except KeyError:
            raise HTTPException(404, {"code": "METRIC_NOT_FOUND", "message": "Business metric is not available"})
    if metric_id in CALCULATIONS:
        return calculated_metric_details(session,metric_id,selected_years(session,fiscal_year))
    definition = session.get(MetricDefinition, metric_id)
    if not definition or definition.statement == "Segment Disclosures":
        raise HTTPException(404, {"code": "METRIC_NOT_FOUND", "message": "Metric is not available"})
    return statement(session, definition.statement, selected_years(session, fiscal_year), metric_id).metrics[0]


def metric_meta(data: Metric) -> Meta:
    sources=[value.source for value in data.values if value.source]
    standard="calculated from verified facts" if data.kind=="calculated" else ", ".join(sorted({source.accounting_standard for source in sources})) or "unavailable"
    periods=sorted({"instant" if value.period_start==value.period_end else "duration" for value in data.values})
    business = data.id.startswith(("segment.", "driver."))
    return Meta(status="available" if any(value.value is not None for value in data.values) else "unavailable",
                unit=data.unit,currency="USD" if data.unit=="USD_millions" else "not_applicable",
                accounting_standard=standard,period_type=", ".join(periods),
                dataset_version="phase3-v1" if business else "phase2-v1",
                presentation="Business disclosure scope and classification are specified per input; original and recast bases remain separate" if business else Meta().presentation)


@router.get("/metrics/{metric_id}", response_model=Response[Metric])
def metric(metric_id: str, session: DB, fiscal_year: Year = None):
    data=get_metric(session, metric_id, fiscal_year)
    return Response(data=data,meta=metric_meta(data))


@router.get("/metrics/{metric_id}/sources", response_model=Response[list[Source]])
def metric_sources(metric_id: str, session: DB, fiscal_year: Year = None):
    data = get_metric(session, metric_id, fiscal_year)
    sources = [value.source for value in data.values if value.source] if data.kind == "reported" else list({(source.fact_type,source.fact_id):source for value in data.values for source in value.inputs}.values())
    return Response(data=sources,meta=metric_meta(data))
