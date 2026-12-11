import hashlib
import json
from datetime import date
from decimal import Decimal
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import ROOT
from app.models import BusinessSegment, Company, Filing, FinancialFact, MetricDefinition, SegmentFact

SEED_PATH = ROOT / "data" / "msft_annual.json"
ACTIVE_FILING_ID = "msft-fy2026-10k"


def seed_database(session: Session, path: Path = SEED_PATH) -> None:
    raw = path.read_bytes()
    data = json.loads(raw)
    digest = hashlib.sha256(raw).hexdigest()
    existing = session.get(Filing, data["filing"]["id"])
    if existing:
        if existing.dataset_hash != digest:
            raise ValueError("Seed changed under an existing filing ID. Add a new version; never overwrite history.")
        return
    expected_metrics = {metric["id"] for metric in data["metrics"]}
    seen = set()
    for fact in data["facts"]:
        key = (fact["metric_id"], fact["fiscal_year"])
        if key in seen or fact["metric_id"] not in expected_metrics:
            raise ValueError("Duplicate or unknown seed metric")
        seen.add(key)
        year = fact["fiscal_year"]
        if fact["period_start"] != f"{year-1}-07-01" or fact["period_end"] != f"{year}-06-30":
            raise ValueError("Invalid Microsoft fiscal period")
        if fact["currency"] != "USD" or fact["unit"] != "USD_millions" or fact["period_type"] != "duration":
            raise ValueError("Unexpected seed unit, currency or period type")
        if fact["value"] is None or not fact["source_location"]:
            raise ValueError("A reported seed fact requires a value and source")
    if seen != {(metric, year) for metric in expected_metrics for year in (2024, 2025, 2026)}:
        raise ValueError("Seed must include all three fiscal years for every initial metric")

    if not session.get(Company, data["company"]["id"]):
        session.add(Company(**data["company"]))
    session.flush()
    filing = data["filing"].copy()
    for field in ("period_end", "reported_at", "publication_date", "verified_at"):
        filing[field] = date.fromisoformat(filing[field]) if filing[field] else None
    session.add(Filing(**filing, company_id="MSFT", dataset_hash=digest))
    for metric in data["metrics"]:
        if not session.get(MetricDefinition, metric["id"]):
            session.add(MetricDefinition(**metric))
    session.flush()
    for item in data["facts"]:
        fact = item.copy()
        fact["period_start"] = date.fromisoformat(fact["period_start"])
        fact["period_end"] = date.fromisoformat(fact["period_end"])
        fact["value"] = Decimal(str(fact["value"]))
        fact["reported_value"] = Decimal(str(fact["reported_value"]))
        session.add(FinancialFact(**fact, company_id="MSFT", fiscal_quarter=None,
                                  source_filing_id=filing["id"], reported_at=filing["reported_at"],
                                  verification_status=filing["verification_status"]))
    for item in data["segments"]:
        segment_id = f"{item['id']}-fy2026"
        session.add(BusinessSegment(id=segment_id, company_id="MSFT", name=item["name"],
                                    classification_version=filing["version"]))
        session.flush()
        for metric_id in ("revenue", "operating_income"):
            session.add(SegmentFact(segment_id=segment_id, metric_id=metric_id, fiscal_year=2026,
                                    period_start=date(2025, 7, 1), period_end=date(2026, 6, 30),
                                    value=Decimal(item[metric_id]), unit="USD_millions", currency="USD",
                                    source_filing_id=filing["id"],
                                    source_location=f"Note 19 / Segment Information / {item['name']} / {metric_id} / FY2026"))
    session.commit()


if __name__ == "__main__":
    from app.database import Base, make_engine
    engine = make_engine()
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        seed_database(session)
        from app.phase2_seed import import_phase2
        import_phase2(session)
        from app.phase3_seed import import_phase3
        import_phase3(session)
        print(f"Seed ready: {session.scalar(select(func.count()).select_from(FinancialFact))} financial facts")
