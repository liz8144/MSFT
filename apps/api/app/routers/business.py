from fastapi import APIRouter, HTTPException

from app.business_ingestion import SEGMENTS
from app.routers.financials import DB, Year, selected_years
from app.schemas import Meta, Response
from app.services.business import business_dashboard

router = APIRouter(prefix="/api/business-analysis")


def business_meta():
    return Meta(dataset_version="phase3-v1", unit="mixed; see each metric", currency="mixed; see each metric",
        accounting_standard="SEGMENT_DISCLOSURE, COMPANY_REPORTED and calculated", period_type="duration",
        presentation="FY2025 composition for comparable segment analysis; FY2024 originals archived separately",
        message="Reported facts, attributed management explanations and analyst interpretation are distinguished. No unreviewed analyst conclusion is published.")


@router.get("", response_model=Response[dict])
def business_analysis(session: DB, fiscal_year: Year = None):
    return Response(data=business_dashboard(session, selected_years(session, fiscal_year)), meta=business_meta())


@router.get("/segments/{segment_key}", response_model=Response[dict])
def segment_research(segment_key: str, session: DB, fiscal_year: Year = None):
    if segment_key not in SEGMENTS:
        raise HTTPException(404, {"code": "SEGMENT_NOT_FOUND", "message": "Select a disclosed Microsoft business segment"})
    data = business_dashboard(session, selected_years(session, fiscal_year))
    return Response(data=next(segment for segment in data["segments"] if segment["id"] == segment_key), meta=business_meta())


@router.get("/drivers", response_model=Response[list])
def revenue_drivers(session: DB, fiscal_year: Year = None):
    return Response(data=business_dashboard(session, selected_years(session, fiscal_year))["drivers"], meta=business_meta())
