"""Comparable segment analysis, product disclosures and attributable management evidence."""
import json
from collections import defaultdict

from sqlalchemy import select

from app.business_ingestion import CURRENT_BASIS, DRIVERS, MEASURES, ORIGINAL_BASIS, SEGMENTS, basis_note, segment_id
from app.models import BusinessDisclosure, SegmentEvidence, SegmentFact
from app.schemas import DocumentSource, Metric, PeriodValue, ResearchEvidence, Source
from app.services.calculations import Input, difference, growth, growth_contribution, growth_spread, margin, ratio, revenue_change
from app.services.financials import all_facts, fact_source, input_of, number, repository

DERIVED = {
    "operating_margin": ("Operating margin", "percent", "segment operating income / segment revenue × 100"),
    "gross_profit": ("Gross profit", "USD_millions", "segment revenue − segment cost of revenue"),
    "gross_margin": ("Gross margin", "percent", "(segment revenue − segment cost of revenue) / segment revenue × 100"),
    "expense_ratio": ("Operating expense ratio", "percent", "segment operating expenses / segment revenue × 100"),
    "revenue_growth": ("Revenue growth", "percent", "(segment revenue / comparable prior revenue − 1) × 100"),
    "cost_growth": ("Cost of revenue growth", "percent", "(segment cost of revenue / comparable prior cost of revenue − 1) × 100"),
    "expense_growth": ("Operating expense growth", "percent", "(segment operating expenses / comparable prior operating expenses − 1) × 100"),
    "operating_income_growth": ("Operating income growth", "percent", "(segment operating income / comparable prior operating income − 1) × 100"),
    "growth_spread": ("Revenue less cost growth", "percentage_points", "segment revenue growth − segment cost of revenue growth"),
    "revenue_share": ("Consolidated revenue share", "percent", "segment revenue / consolidated revenue × 100"),
    "revenue_growth_amount": ("Revenue growth amount", "USD_millions", "segment revenue − comparable prior segment revenue"),
    "growth_contribution_pp": ("Contribution to revenue growth", "percentage_points", "(segment revenue − comparable prior segment revenue) / prior consolidated revenue × 100"),
    "growth_contribution_share": ("Share of revenue increase", "percent", "segment revenue change / consolidated revenue change × 100"),
}


def business_repository(session):
    if "business_repository" not in session.info:
        versions, evidence = defaultdict(list), defaultdict(list)
        filings = repository(session)["filings"]
        for row in session.scalars(select(SegmentFact)):
            versions[(row.segment_id, row.metric_id, row.fiscal_year)].append(row)
        for rows in versions.values():
            rows.sort(key=lambda r: (filings[r.source_filing_id].fiscal_year, r.id), reverse=True)
        for row in session.scalars(select(SegmentEvidence)):
            evidence[row.fact_id].append(row)
        for rows in evidence.values():
            rows.sort(key=lambda r: (filings[r.filing_id].fiscal_year, "Note 18" in r.location), reverse=True)
        session.info["business_repository"] = {"versions": versions, "evidence": evidence,
            "facts": {key: rows[0] for key, rows in versions.items()},
            "disclosures": list(session.scalars(select(BusinessDisclosure).order_by(BusinessDisclosure.id)))}
    return session.info["business_repository"]


def segment_source(session, fact):
    repo = repository(session)
    links = business_repository(session)["evidence"].get(fact.id, [])
    evidence = links[0] if links else None
    filing = repo["filings"][evidence.filing_id if evidence else fact.source_filing_id]
    return Source(fact_id=fact.id, fact_type="segment", metric_id=fact.metric_id,
        fiscal_year=fact.fiscal_year, period_start=fact.period_start.isoformat(), period_end=fact.period_end.isoformat(),
        value=number(fact.value), reported_value=number(evidence.reported_value if evidence else fact.value),
        unit=fact.unit, currency=fact.currency, period_type="duration", accounting_standard="SEGMENT_DISCLOSURE",
        filing_id=filing.id, title=filing.title, url=filing.source_url, sec_url=filing.sec_url,
        location=fact.source_location, accounting_concept=f"segment:{fact.metric_id}",
        version=filing.version, reported_at=filing.reported_at.isoformat(),
        verified_at=(evidence.verified_at if evidence else filing.verified_at).isoformat(),
        verification_status=evidence.verification_status if evidence else filing.verification_status, normalization="none",
        local_document_url=f"/api/filings/{filing.id}/document", document_sha256=filing.dataset_hash,
        evidence_location=evidence.location if evidence else fact.source_location, excerpt=evidence.excerpt if evidence else None,
        note=evidence.note if evidence else None, classification_basis=evidence.classification_basis if evidence else CURRENT_BASIS)


def segment_input(fact):
    return Input(fact.value, fact.unit, fact.currency, "duration", fact.period_start, fact.period_end)


def document_source(session, row):
    filing = repository(session)["filings"][row.source_filing_id]
    return DocumentSource(filing_id=filing.id, title=filing.title, url=filing.source_url, version=filing.version,
        location=row.source_location, document_sha256=filing.dataset_hash,
        local_document_url=f"/api/filings/{filing.id}/document", verified_at=row.verified_at.isoformat())


def narrative_out(session, row):
    return ResearchEvidence(id=row.id, segment_key=row.segment_key, fiscal_year=row.fiscal_year,
        title=row.title, text=row.text.lstrip("•"), evidence_type=row.evidence_type, review_status=row.review_status,
        classification_basis=row.classification_basis, comparability_note=row.note, source=document_source(session, row))


def related_evidence(session, key, years, measure=None):
    return [narrative_out(session, row) for row in business_repository(session)["disclosures"]
        if row.segment_key == key and row.fiscal_year in years and row.evidence_type == "management_explanation"
        and (measure is None or measure in json.loads(row.topics))]


def segment_metric(session, key, measure, years, basis=CURRENT_BASIS):
    if key not in SEGMENTS or measure not in MEASURES | DERIVED:
        raise KeyError("Unknown segment metric")
    business = business_repository(session)
    facts, versions = business["facts"], business["versions"]
    seg_id = segment_id(key, basis)
    company = all_facts(session)
    is_reported = measure in MEASURES
    suffix = f"original.{measure}" if basis == ORIGINAL_BASIS else measure
    metric_id = f"segment.{key}.{suffix}"
    label, unit, formula = (MEASURES[measure], "USD_millions", None) if is_reported else DERIVED[measure]

    def get(metric, year):
        return facts.get((seg_id, metric, year))

    values = []
    for year in years:
        current = get(measure, year) if is_reported else None
        inputs, value, reason, yoy = [], None, None, None
        if is_reported:
            prior = get(measure, year-1)
            if current:
                value = current.value
                inputs = [f for f in (current, prior) if f]
                yoy = growth(segment_input(current), segment_input(prior)) if prior else None
            else:
                reason = "Not separately disclosed as an absolute amount in the original FY2024 segment table; no amount is reconstructed from rounded management commentary." if basis == ORIGINAL_BASIS and measure in ("cost_of_revenue", "operating_expenses") else "No verified segment fact is available for this fiscal year and classification basis"
        else:
            specs = {
                "operating_margin": [("operating_income", year), ("revenue", year)],
                "gross_profit": [("revenue", year), ("cost_of_revenue", year)],
                "gross_margin": [("revenue", year), ("cost_of_revenue", year)],
                "expense_ratio": [("operating_expenses", year), ("revenue", year)],
                "revenue_growth": [("revenue", year), ("revenue", year-1)],
                "cost_growth": [("cost_of_revenue", year), ("cost_of_revenue", year-1)],
                "expense_growth": [("operating_expenses", year), ("operating_expenses", year-1)],
                "operating_income_growth": [("operating_income", year), ("operating_income", year-1)],
                "growth_spread": [("revenue", year), ("revenue", year-1), ("cost_of_revenue", year), ("cost_of_revenue", year-1)],
                "revenue_share": [("revenue", year)],
                "revenue_growth_amount": [("revenue", year), ("revenue", year-1)],
                "growth_contribution_pp": [("revenue", year), ("revenue", year-1)],
                "growth_contribution_share": [("revenue", year), ("revenue", year-1)],
            }[measure]
            selected = [get(m, y) for m, y in specs]
            company_inputs = [company.get(("revenue", year))] if measure == "revenue_share" else [company.get(("revenue", year-1))] if measure == "growth_contribution_pp" else [company.get(("revenue", year)), company.get(("revenue", year-1))] if measure == "growth_contribution_share" else []
            inputs = [f for f in selected if f]
            if any(f is None for f in selected + company_inputs):
                reason = "Missing verified inputs on the same classification basis; no cross-basis calculation is made"
            else:
                args = [segment_input(f) for f in selected]
                if measure in ("operating_margin", "expense_ratio"):
                    value = margin(*args)
                elif measure in ("revenue_growth", "cost_growth", "expense_growth", "operating_income_growth"):
                    value = growth(*args)
                elif measure == "gross_profit":
                    value = difference(*args).value
                elif measure == "gross_margin":
                    value = margin(difference(*args), args[0])
                elif measure == "growth_spread":
                    value = growth_spread(*args)
                elif measure == "revenue_share":
                    value = margin(args[0], input_of(company_inputs[0]))
                elif measure == "revenue_growth_amount":
                    value = revenue_change(*args).value
                elif measure == "growth_contribution_pp":
                    value = growth_contribution(*args, input_of(company_inputs[0]))
                elif measure == "growth_contribution_share":
                    value = ratio(revenue_change(*args), revenue_change(*[input_of(f) for f in company_inputs]), percentage=True)
                if value is None:
                    reason = "A positive denominator or prior-year baseline is required"
            source_inputs = [segment_source(session, f) for f in inputs] + [fact_source(session, f) for f in company_inputs if f]
        if is_reported:
            source_inputs = [segment_source(session, f) for f in inputs]
        historical = list(versions.get((seg_id, measure, year), [])) if is_reported else []
        if is_reported and basis == CURRENT_BASIS:
            historical += versions.get((segment_id(key, ORIGINAL_BASIS), measure, year), [])
        notes = basis_note(basis)
        if year == 2024 and basis == CURRENT_BASIS:
            notes += " Original FY2024 MD&A uses the old composition and is labelled as historical context. FY2023 recast baselines come from FY2025 Note 18."
        values.append(PeriodValue(fiscal_year=year, period_start=f"{year-1}-07-01", period_end=f"{year}-06-30",
            value=number(value), yoy_percent=number(yoy), yoy_unavailable_reason=None if yoy is not None else "No comparable prior fact or this metric has its own formula",
            percent_of_revenue=None, source=segment_source(session, current) if current else None,
            yoy_input_fact_ids=[f.id for f in inputs] if is_reported else [], revenue_input_fact_id=None,
            inputs=source_inputs, versions=[segment_source(session, f) for f in historical], unavailable_reason=reason, notes=notes))
    return Metric(id=metric_id, label=f"{SEGMENTS[key]} — {label}", definition=f"{label} for {SEGMENTS[key]}. {basis_note(basis)} Segment measures follow management's disclosed allocation policies and are not standalone subsidiary accounts.",
        statement="Business Analysis", kind="reported" if is_reported else "calculated", unit=unit, formula=formula,
        category="Segment Performance" if is_reported else "Business Efficiency", values=values,
        research_evidence=related_evidence(session, key, years, measure))


def driver_source(session, row):
    filing = repository(session)["filings"][row.source_filing_id]
    return Source(fact_id=row.id, fact_type="business_disclosure", metric_id=f"driver.{row.driver_id}.{row.measure}",
        fiscal_year=row.fiscal_year, period_start=f"{row.fiscal_year-1}-07-01", period_end=f"{row.fiscal_year}-06-30",
        value=number(row.value), reported_value=number(row.reported_value), unit=row.unit, currency=row.currency,
        period_type="duration", accounting_standard="COMPANY_REPORTED", filing_id=filing.id, title=filing.title,
        url=filing.source_url, sec_url=filing.sec_url, location=row.source_location, evidence_location=row.source_location,
        accounting_concept=f"company:{row.driver_id}:{row.measure}", version=filing.version,
        reported_at=filing.reported_at.isoformat(), verified_at=row.verified_at.isoformat(), verification_status="verified_supplied_report",
        normalization="none", local_document_url=f"/api/filings/{filing.id}/document", document_sha256=filing.dataset_hash,
        excerpt=row.text, note=row.note, classification_basis=row.classification_basis)


def driver_metric(session, key, measure, years):
    if key not in DRIVERS or measure not in ("growth_rate", "absolute_amount"):
        raise KeyError("Unknown revenue driver")
    label, segment = DRIVERS[key]
    rows = [r for r in business_repository(session)["disclosures"] if r.driver_id == key and r.measure == measure and r.evidence_type == "reported_fact"]
    by_year = defaultdict(list)
    for row in rows:
        by_year[row.fiscal_year].append(row)
    values = []
    for year in years:
        candidates = sorted(by_year[year], key=lambda r: repository(session)["filings"][r.source_filing_id].fiscal_year, reverse=True)
        current = candidates[0] if candidates else None
        reason = None if current else "Exact annual revenue for this specific growth-rate scope is unavailable in the extracted annual report tables. No amount is inferred from a growth rate or a revenue threshold."
        values.append(PeriodValue(fiscal_year=year, period_start=f"{year-1}-07-01", period_end=f"{year}-06-30",
            value=number(current.value) if current else None, yoy_percent=None,
            yoy_unavailable_reason="Use the separately disclosed nominal growth metric; no growth-of-growth is calculated",
            percent_of_revenue=None, source=driver_source(session, current) if current else None, yoy_input_fact_ids=[], revenue_input_fact_id=None,
            versions=[driver_source(session, r) for r in candidates], unavailable_reason=reason, notes=current.note if current else reason))
    definitions = "Reported nominal revenue growth; not a percentage of consolidated growth or constant-currency growth." if measure == "growth_rate" else "Exact product revenue from Note 18, in USD millions. Cloud-only or content-only rates cannot establish this amount."
    if key == "commercial-cloud":
        definitions += " FY2024 is Office 365 Commercial; FY2025/FY2026 are Microsoft 365 Commercial cloud. Definitions differ and are not presented as a constant-scope trend."
    return Metric(id=f"driver.{key}.{measure}", label=f"{label} — {'Reported growth' if measure == 'growth_rate' else 'Reported revenue'}",
        definition=definitions, statement="Revenue Drivers", unit="percent" if measure == "growth_rate" else "USD_millions", values=values,
        category="Reported Fact", research_evidence=[e for e in related_evidence(session, segment, years) if any(e.source.location == r.source_location.replace("Revenue Drivers", SEGMENTS[segment]) for r in rows)])


def business_metric(session, metric_id, years):
    parts = metric_id.split(".")
    if len(parts) == 3 and parts[0] == "segment":
        return segment_metric(session, parts[1], parts[2], years)
    if len(parts) == 4 and parts[0] == "segment" and parts[2] == "original" and parts[3] in MEASURES:
        return segment_metric(session, parts[1], parts[3], years, ORIGINAL_BASIS)
    if len(parts) == 3 and parts[0] == "driver":
        return driver_metric(session, parts[1], parts[2], years)
    raise KeyError("Unknown business metric")


def business_dashboard(session, years):
    return {"fiscal_years": years, "classification_basis": CURRENT_BASIS,
        "basis_note": "FY2025 composition for all comparisons. FY2024 figures and FY2023 growth baselines are recast. Original FY2024 disclosures remain separately labelled.",
        "segments": [{"id": key, "name": name,
            "metrics": [segment_metric(session, key, measure, years) for measure in MEASURES | DERIVED],
            "archive_metrics": [segment_metric(session, key, measure, [2024], ORIGINAL_BASIS) for measure in MEASURES],
            "evidence": related_evidence(session, key, years)} for key, name in SEGMENTS.items()],
        "drivers": [{"id": key, "name": name, "segment_key": segment,
            "growth": driver_metric(session, key, "growth_rate", years),
            "revenue": driver_metric(session, key, "absolute_amount", years)} for key, (name, segment) in DRIVERS.items()],
        "research_status": {"reported_fact": "Source-verified numeric disclosures", "management_explanation": "Attributed annual report commentary; not an independent research conclusion", "analyst_interpretation": "No researcher-reviewed analyst interpretation has been published"}}
