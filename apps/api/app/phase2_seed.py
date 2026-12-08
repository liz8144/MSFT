"""Additive import: existing Phase 1 fact IDs, values and sources are retained."""
import hashlib
import json
from datetime import date
from decimal import Decimal
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import ROOT
from app.models import DataImport, FactEvidence, Filing, FinancialFact, MetricDefinition
from app.seed import ACTIVE_FILING_ID

MANIFEST = ROOT / "data" / "msft_phase2.json"


def import_phase2(session: Session, path: Path = MANIFEST):
    raw = path.read_bytes()
    data = json.loads(raw)
    digest = hashlib.sha256(raw).hexdigest()
    prior = session.get(DataImport, data["id"])
    if prior:
        if prior.manifest_hash != digest:
            raise ValueError("Phase 2 manifest changed under an existing import ID; create a new version")
        return
    seen = set()
    for fact in data["facts"]:
        key = (fact["metric_id"], fact["fiscal_year"], fact["source_filing_id"])
        if key in seen or fact["value"] is None or not fact["source_location"]:
            raise ValueError("Duplicate, missing or unsourced Phase 2 fact")
        seen.add(key)
        if fact["unit"] not in ("USD_millions", "percent") or fact["period_type"] not in ("instant", "duration"):
            raise ValueError("Unsupported Phase 2 units or period type")
        if fact["period_start"] > fact["period_end"]:
            raise ValueError("Invalid source period")
    for source in data["filings"]:
        source_path = (ROOT / source["local_reference"]).resolve()
        if not source_path.is_relative_to(ROOT / "data" / "sources"):
            raise ValueError("Report path must be inside data/sources")
        if hashlib.sha256(source_path.read_bytes()).hexdigest() != source["sha256"]:
            raise ValueError("Source report checksum does not match the extracted manifest")
        session.add(Filing(id=source["id"], company_id="MSFT", title=source["title"], filing_type="Annual Report DOCX",
                           fiscal_year=source["fiscal_year"], period_end=date(source["fiscal_year"], 6, 30),
                           reported_at=date.fromisoformat(source["reported_at"]), publication_date=None,
                           source_url=source["source_url"], sec_url="", version=source["version"],
                           local_reference=source["local_reference"], verification_status="verified_supplied_report",
                           verified_at=date.fromisoformat(source["verified_at"]),
                           verification_method="Deterministic OOXML table extraction with signed-cell parsing, source checksums, accounting reconciliations and official annual report cross-checks.",
                           dataset_hash=source["sha256"]))
    session.flush()
    for metric in data["metrics"]:
        if session.get(MetricDefinition, metric["id"]):
            raise ValueError(f"Metric definition already exists: {metric['id']}")
        session.add(MetricDefinition(**metric))
    session.flush()
    filings = {f.id: f for f in session.scalars(select(Filing))}
    base_facts = {(f.metric_id, f.fiscal_year): f for f in session.scalars(select(FinancialFact).where(FinancialFact.source_filing_id == ACTIVE_FILING_ID))}
    for row in data["facts"] + data["evidence"]:
        source = filings[row["source_filing_id"]]
        if (row["metric_id"], row["fiscal_year"]) in base_facts:
            fact = base_facts[(row["metric_id"], row["fiscal_year"])]
            if fact.value != Decimal(str(row["value"])):
                raise ValueError("Existing Phase 1 fact differs from supplied report")
        else:
            fact = FinancialFact(company_id="MSFT", metric_id=row["metric_id"], fiscal_year=row["fiscal_year"], fiscal_quarter=None,
                                 period_start=date.fromisoformat(row["period_start"]), period_end=date.fromisoformat(row["period_end"]),
                                 period_type=row["period_type"], value=Decimal(str(row["value"])), reported_value=Decimal(str(row["reported_value"])),
                                 unit=row["unit"], currency=row["currency"], accounting_standard=row["accounting_standard"],
                                 source_filing_id=source.id, source_location=row["source_location"], normalization=row["normalization"],
                                 reported_at=source.reported_at, verification_status=source.verification_status)
            session.add(fact)
            session.flush()
        session.add(FactEvidence(fact_id=fact.id, filing_id=source.id, location=row["source_location"],
                                raw_cells=json.dumps(row["raw_cells"], ensure_ascii=False), excerpt=row["excerpt"], note=row["note"]))
    session.add(DataImport(id=data["id"], manifest_hash=digest))
    session.commit()
