"""Add segment history and research evidence without overwriting Phase 1/2 records."""
import hashlib
import json
from datetime import date
from decimal import Decimal
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.business_ingestion import CURRENT_BASIS, MANIFEST, MEASURES, ORIGINAL_BASIS, SEGMENTS, segment_id
from app.database import ROOT
from app.models import BusinessDisclosure, BusinessSegment, DataImport, Filing, MetricDefinition, SegmentEvidence, SegmentFact
from app.seed import ACTIVE_FILING_ID


def import_phase3(session: Session, path: Path = MANIFEST):
    raw = path.read_bytes()
    data = json.loads(raw)
    digest = hashlib.sha256(raw).hexdigest()
    previous = session.get(DataImport, data["id"])
    if previous:
        if previous.manifest_hash != digest:
            raise ValueError("Phase 3 manifest changed under an existing import ID; create a new version")
        return
    seen = set()
    for row in data["segment_facts"]:
        key = (row["segment_id"], row["metric_id"], row["fiscal_year"], row["source_filing_id"])
        year = row["fiscal_year"]
        if key in seen or row["segment_key"] not in SEGMENTS or row["metric_id"] not in MEASURES:
            raise ValueError("Duplicate or unknown segment observation")
        seen.add(key)
        if row["classification_basis"] not in (CURRENT_BASIS, ORIGINAL_BASIS):
            raise ValueError("Unknown segment classification basis")
        if row["segment_id"] != segment_id(row["segment_key"], row["classification_basis"]):
            raise ValueError("Segment classification identity does not match its basis")
        if row["value"] is None or row["value"] != row["reported_value"] or not row["evidence"]:
            raise ValueError("Reported segment facts require original amounts and evidence")
        if (row["unit"], row["currency"], row["period_start"], row["period_end"]) != ("USD_millions", "USD", f"{year-1}-07-01", f"{year}-06-30"):
            raise ValueError("Invalid segment units or fiscal period")
    for row in data["disclosures"]:
        if row["segment_key"] not in SEGMENTS or not row["text"] or not row["source_location"]:
            raise ValueError("Business evidence requires an identified segment and source passage")
        if row["evidence_type"] == "reported_fact" and (row["value"] is None or row["unit"] not in ("USD_millions", "percent")):
            raise ValueError("A reported numeric disclosure requires an explicit value and unit")
        if row["evidence_type"] == "management_explanation" and row["value"] is not None:
            raise ValueError("Management explanations are source text, not inferred financial facts")
    for source in data["sources"]:
        filing = session.get(Filing, source["filing_id"])
        source_path = (ROOT / source["local_reference"]).resolve()
        if not source_path.is_relative_to(ROOT / "data" / "sources") or not filing:
            raise ValueError("Use an existing registered annual report inside data/sources")
        if source["sha256"] != filing.dataset_hash or hashlib.sha256(source_path.read_bytes()).hexdigest() != source["sha256"]:
            raise ValueError("Source report checksum does not match its registered version")
    try:
        for metric in data["metrics"]:
            if session.get(MetricDefinition, metric["id"]):
                raise ValueError("New segment metric would overwrite an existing definition")
            session.add(MetricDefinition(**metric))
        session.flush()
        for row in data["segment_facts"]:
            if not session.get(BusinessSegment, row["segment_id"]):
                session.add(BusinessSegment(id=row["segment_id"], company_id="MSFT", name=SEGMENTS[row["segment_key"]], classification_version=row["classification_basis"]))
                session.flush()
            original = session.scalar(select(SegmentFact).where(
                SegmentFact.segment_id == row["segment_id"], SegmentFact.metric_id == row["metric_id"],
                SegmentFact.fiscal_year == row["fiscal_year"], SegmentFact.source_filing_id == ACTIVE_FILING_ID)) if row["classification_basis"] == CURRENT_BASIS else None
            fact = original or session.scalar(select(SegmentFact).where(
                SegmentFact.segment_id == row["segment_id"], SegmentFact.metric_id == row["metric_id"],
                SegmentFact.fiscal_year == row["fiscal_year"], SegmentFact.source_filing_id == row["source_filing_id"]))
            if fact:
                if fact.value != Decimal(str(row["value"])):
                    raise ValueError("Existing segment fact differs from supplied evidence; preserve it and review the new version")
            else:
                fact = SegmentFact(segment_id=row["segment_id"], metric_id=row["metric_id"], fiscal_year=row["fiscal_year"],
                    period_start=date.fromisoformat(row["period_start"]), period_end=date.fromisoformat(row["period_end"]),
                    value=Decimal(str(row["value"])), unit=row["unit"], currency=row["currency"],
                    source_filing_id=row["source_filing_id"], source_location=row["evidence"][-1]["location"])
                session.add(fact)
                session.flush()
            for evidence in row["evidence"]:
                session.add(SegmentEvidence(fact_id=fact.id, filing_id=row["source_filing_id"],
                    classification_basis=row["classification_basis"], reported_value=Decimal(str(row["reported_value"])),
                    location=evidence["location"], raw_cells=json.dumps(evidence["raw_cells"]), excerpt=evidence["excerpt"],
                    note=evidence["note"], verification_status="verified_supplied_report", verified_at=date.fromisoformat(data["verified_at"])))
        for row in data["disclosures"]:
            fields = {**row, "topics": json.dumps(row["topics"]), "verified_at": date.fromisoformat(data["verified_at"]), "reviewed_by": None}
            for key in ("value", "reported_value"):
                fields[key] = Decimal(str(row[key])) if row[key] is not None else None
            session.add(BusinessDisclosure(**fields))
        session.add(DataImport(id=data["id"], manifest_hash=digest))
        session.commit()
    except Exception:
        session.rollback()
        raise
