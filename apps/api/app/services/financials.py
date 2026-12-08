"""Version-aware queries and calculations extending the Phase 1 financial service."""
from collections import defaultdict

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import FactEvidence, Filing, FinancialFact, MetricDefinition
from app.schemas import Calculation, Metric, PeriodValue, Source, Statement
from app.seed import ACTIVE_FILING_ID
from app.ingestion import CF_ROWS
from app.services.calculations import Input, annual_growth, average_return, margin, ratio, simplified_fcf, sum_amounts

LABELS = {
    "current_assets": "Total current assets",
    "current_liabilities": "Total current liabilities",
    "cash_and_investments": "Cash, equivalents and short-term investments",
    "current_long_term_debt": "Current portion of long-term debt",
    "cash_beginning": "Cash and equivalents, beginning of year",
    "cash_ending": "Cash and equivalents, end of year",
    "fx_cash_effect": "Foreign exchange effect on cash",
    "openai_adjustment_pre_tax": "OpenAI exclusion adjustment (pre-tax)",
    "openai_adjustment_after_tax": "OpenAI exclusion adjustment (after tax)",
    "azure_growth_reported": "Azure and other cloud services growth",
    "commercial_cloud_growth_reported": "Commercial productivity cloud growth",
}
DEFINITIONS = {
    "accounts_receivable": "Accounts receivable, net of the allowance disclosed in the selected source report.",
    "property_equipment": "Property and equipment, net of accumulated depreciation at the selected reporting date.",
    "common_stock_paid_in_capital": "Common stock and additional paid-in capital; authorized and outstanding share counts are specific to each source report.",
}


def number(value):
    return float(value) if value is not None else None


def input_of(fact):
    if fact is None:
        return Input(None)
    return Input(fact.value, fact.unit, fact.currency, fact.period_type, fact.period_start, fact.period_end)


def repository(session):
    if "financial_repository" not in session.info:
        filings = {f.id: f for f in session.scalars(select(Filing))}
        metrics = {m.id: m for m in session.scalars(select(MetricDefinition).order_by(MetricDefinition.sort_order))}
        versions, evidence = defaultdict(list), defaultdict(list)
        for fact in session.scalars(select(FinancialFact).where(FinancialFact.company_id == "MSFT")):
            versions[(fact.metric_id, fact.fiscal_year)].append(fact)
        for rows in versions.values():
            rows.sort(key=lambda f: (filings[f.source_filing_id].fiscal_year, filings[f.source_filing_id].reported_at, f.source_filing_id), reverse=True)
        for row in session.scalars(select(FactEvidence)):
            evidence[row.fact_id].append(row)
        for rows in evidence.values():
            rows.sort(key=lambda e: filings[e.filing_id].fiscal_year, reverse=True)
        session.info["financial_repository"] = {"filings": filings, "metrics": metrics, "versions": versions, "evidence": evidence, "facts": {key: rows[0] for key, rows in versions.items()}}
    return session.info["financial_repository"]


def all_facts(session):
    return repository(session)["facts"]


def source_of(fact, metric, filing, evidence=None, evidence_filing=None):
    return Source(fact_id=fact.id, metric_id=metric.id, fiscal_year=fact.fiscal_year,
        period_start=fact.period_start.isoformat(), period_end=fact.period_end.isoformat(),
        value=float(fact.value), reported_value=float(fact.reported_value), currency=fact.currency,
        unit=fact.unit, period_type=fact.period_type, accounting_standard=fact.accounting_standard,
        filing_id=filing.id, title=filing.title, url=filing.source_url, sec_url=filing.sec_url,
        location=fact.source_location, accounting_concept=metric.accounting_concept, version=filing.version,
        reported_at=fact.reported_at.isoformat(), verified_at=filing.verified_at.isoformat(),
        verification_status=fact.verification_status, normalization=fact.normalization,
        local_document_url=f"/api/filings/{evidence_filing.id}/document" if evidence_filing else None,
        document_sha256=evidence_filing.dataset_hash if evidence_filing else None,
        evidence_location=evidence.location if evidence else None,
        excerpt=evidence.excerpt if evidence else None, note=evidence.note if evidence else None)


def fact_source(session, fact):
    repo = repository(session)
    links = repo["evidence"].get(fact.id, [])
    evidence = links[0] if links else None
    evidence_filing = repo["filings"][evidence.filing_id] if evidence else None
    return source_of(fact, repo["metrics"][fact.metric_id], repo["filings"][fact.source_filing_id], evidence, evidence_filing)


def available_years(session):
    # FY2023 contains supporting balances/revenue, not a complete dashboard year.
    return list(session.scalars(select(FinancialFact.fiscal_year).where(FinancialFact.source_filing_id == ACTIVE_FILING_ID).distinct().order_by(FinancialFact.fiscal_year)))


def metric_values(session, metric, years):
    repo = repository(session)
    facts, values = repo["facts"], []
    for year in years:
        current, previous = facts.get((metric.id, year)), facts.get((metric.id, year-1))
        revenue = facts.get(("revenue", year))
        unit = current.unit if current else "USD_millions"
        yoy = annual_growth(input_of(current), input_of(previous)) if current and previous and unit != "percent" else None
        reason = None
        if yoy is None:
            reason = "Reported growth rate; no growth-of-growth calculation" if unit == "percent" else "Current fiscal year unavailable" if not current else "Prior fiscal year unavailable" if not previous else "Non-positive prior value; percentage growth is not meaningful"
        period_type = current.period_type if current else "instant" if metric.statement in ("Balance Sheets", "Debt Note") else "duration"
        share = margin(input_of(current), input_of(revenue)) if current and revenue and period_type == "duration" and unit == "USD_millions" else None
        versions = [fact_source(session, fact) for fact in repo["versions"].get((metric.id, year), [])]
        revenue_input = revenue if period_type == "duration" and unit == "USD_millions" else None
        inputs = list({f.id: fact_source(session, f) for f in (current, previous, revenue_input) if f}.values())
        unavailable = None if current else "Not separately disclosed in this reporting period" if metric.id == "short_term_debt" else "No verified fact is available for this fiscal year"
        values.append(PeriodValue(fiscal_year=year,
            period_start=current.period_start.isoformat() if current else f"{year}-06-30" if period_type == "instant" else f"{year-1}-07-01",
            period_end=current.period_end.isoformat() if current else f"{year}-06-30", value=number(current.value) if current else None,
            yoy_percent=number(yoy), yoy_unavailable_reason=reason, percent_of_revenue=number(share),
            source=fact_source(session, current) if current else None, yoy_input_fact_ids=[f.id for f in (current, previous) if f],
            revenue_input_fact_id=revenue.id if revenue and period_type == "duration" and unit == "USD_millions" else None,
            inputs=inputs, versions=versions, unavailable_reason=unavailable,
            notes="Historical source versions are retained; the latest presentation is selected." if len(versions)>1 else None))
    unit = next((v.source.unit for v in values if v.source), "USD_millions")
    return Metric(id=metric.id, label=LABELS.get(metric.id,metric.label), definition=DEFINITIONS.get(metric.id,metric.definition), statement=metric.statement, values=values, unit=unit)


def statement(session, name, years, metric_id=None):
    metrics = repository(session)["metrics"]
    selected = [metric for metric in metrics.values() if metric.statement == name]
    if name == "Cash Flows Statements":
        selected = [metrics[key] for key in dict.fromkeys(CF_ROWS.values()) if key in metrics]
    if name == "Earnings Quality":
        selected = [metrics[key] for key in ("operating_income", "net_income", "adjusted_net_income", "openai_adjustment_pre_tax", "openai_adjustment_after_tax", "operating_cash_flow")]
    if metric_id:
        selected = [metrics[metric_id]] if metric_id in metrics else []
    return Statement(fiscal_years=years, metrics=[metric_values(session, metric, years) for metric in selected])


CALCULATIONS = {
    "revenue_growth": ("Revenue growth", "Growth", "percent", "(current revenue / prior fiscal year revenue − 1) × 100", "Annual nominal revenue growth; requires a positive prior-year revenue baseline."),
    "gross_margin": ("Gross margin", "Profitability", "percent", "gross profit / revenue × 100", "US GAAP gross profit as a percentage of revenue."),
    "operating_margin": ("Operating margin", "Profitability", "percent", "operating income / revenue × 100", "US GAAP operating income as a percentage of revenue."),
    "net_margin": ("Net profit margin", "Profitability", "percent", "net income / revenue × 100", "US GAAP net income as a percentage of revenue."),
    "roa": ("Return on assets", "Capital Efficiency", "percent", "GAAP net income / ((opening total assets + closing total assets) / 2) × 100", "Annual GAAP net income divided by average beginning and ending total assets."),
    "roe": ("Return on equity", "Capital Efficiency", "percent", "GAAP net income / ((opening equity + closing equity) / 2) × 100", "Annual GAAP net income divided by average beginning and ending stockholders’ equity."),
    "current_ratio": ("Current ratio", "Liquidity", "multiple", "current assets / current liabilities", "Closing current assets divided by closing current liabilities."),
    "debt_to_equity": ("Debt-to-equity", "Capital Efficiency", "multiple", "interest-bearing borrowings / closing stockholders’ equity", "Borrowings carrying amount, excluding operating and finance leases. FY2024–FY2025: separately disclosed short-term debt + current long-term debt + non-current long-term debt. FY2026: explicitly reported Total debt from Note 10; absent short-term debt is not imputed as zero."),
    "cash_flow_conversion": ("Operating cash flow / net income", "Earnings Quality", "multiple", "operating cash flow / GAAP net income", "Annual operating cash flow divided by GAAP net income."),
    "capex_intensity": ("Cash CapEx / revenue", "Capital Efficiency", "percent", "positive cash CapEx / revenue × 100", "Cash additions to property and equipment as a share of revenue; not total AI infrastructure investment."),
    "simplified_fcf": ("Simplified free cash flow", "Cash Flow", "USD_millions", "operating cash flow − positive cash CapEx", "Simplified FCF using cash purchases of property and equipment. Not valuation FCFF or AI-specific cash returns."),
    "interest_bearing_debt": ("Interest-bearing borrowings", "Capital Efficiency", "USD_millions", "disclosed short-term debt + current long-term debt + long-term debt; FY2026 uses reported Note 10 Total debt", "Borrowings at carrying value, including current maturities; excludes operating and finance lease liabilities. See Debt-to-equity for the period-specific source basis."),
    "property_equipment_growth": ("Property & equipment growth", "Growth", "percent", "(closing net property & equipment / prior closing balance − 1) × 100", "Annual change in net property and equipment using consecutive June 30 balances."),
}


def calculated_metrics(session, years):
    facts = all_facts(session)
    def compute(metric_id, year):
        notes = None
        if metric_id in ("gross_margin", "operating_margin", "net_margin", "capex_intensity"):
            numerator = {"gross_margin":"gross_profit", "operating_margin":"operating_income", "net_margin":"net_income", "capex_intensity":"cash_capex"}[metric_id]
            keys = [(numerator,year),("revenue",year)]
            calculate = lambda values: margin(*values)
        elif metric_id in ("roa", "roe"):
            balance = "total_assets" if metric_id == "roa" else "stockholders_equity"
            keys = [("net_income",year),(balance,year-1),(balance,year)]
            calculate = lambda values: average_return(*values)
        elif metric_id in ("revenue_growth", "property_equipment_growth"):
            key = "revenue" if metric_id == "revenue_growth" else "property_equipment"
            keys = [(key,year),(key,year-1)]
            calculate = lambda values: annual_growth(*values)
        elif metric_id in ("current_ratio", "cash_flow_conversion", "simplified_fcf"):
            left, right = {"current_ratio":("current_assets","current_liabilities"), "cash_flow_conversion":("operating_cash_flow","net_income"), "simplified_fcf":("operating_cash_flow","cash_capex")}[metric_id]
            keys = [(left,year),(right,year)]
            calculate = lambda values: simplified_fcf(*values) if metric_id == "simplified_fcf" else ratio(*values)
        else:
            keys = [("note_total_debt",year)] if year == 2026 else [(key,year) for key in ("short_term_debt","current_long_term_debt","long_term_debt")]
            if metric_id == "debt_to_equity": keys.append(("stockholders_equity",year))
            calculate = lambda values: ratio(sum_amounts(*values[:-1]),values[-1]) if metric_id == "debt_to_equity" else sum_amounts(*values).value
            notes = "FY2026 uses the explicitly disclosed Note 10 Total debt. Short-term debt remains unavailable rather than being inferred as zero. Lease liabilities are excluded." if year == 2026 else "Includes disclosed short-term debt and current/non-current long-term borrowings. Lease liabilities are excluded."
        inputs = [facts.get(key) for key in keys]
        missing = [f"{key} FY{period}" for (key,period),fact in zip(keys,inputs) if not fact]
        reason = "Missing verified inputs: " + ", ".join(missing) if missing else None
        value = None if missing else calculate([input_of(fact) for fact in inputs])
        if value is None and not reason: reason = "A positive denominator or meaningful prior-year baseline is required"
        return value, [fact for fact in inputs if fact], reason, notes
    result = []
    for year in years:
        for metric_id,(label,category,unit,formula,definition) in CALCULATIONS.items():
            value,inputs,reason,notes = compute(metric_id,year)
            previous,_,_,_ = compute(metric_id,year-1)
            yoy = (value / previous - 1) * 100 if value is not None and previous is not None and previous > 0 and unit == "USD_millions" else None
            instant = metric_id in ("current_ratio","debt_to_equity","interest_bearing_debt")
            result.append(Calculation(id=metric_id,label=label,fiscal_year=year,value=number(value),unit=unit,
                formula=formula,definition=definition,category=category,input_fact_ids=[fact.id for fact in inputs],
                inputs=[fact_source(session,fact) for fact in inputs],unavailable_reason=reason,notes=notes,
                period_start=f"{year}-06-30" if instant else f"{year-1}-07-01",period_end=f"{year}-06-30",yoy_percent=number(yoy)))
    return result


def calculated_metric_details(session,metric_id,years):
    rows = [row for row in calculated_metrics(session,years) if row.id == metric_id]
    label,category,unit,formula,definition = CALCULATIONS[metric_id]
    return Metric(id=metric_id,label=label,definition=definition,statement="Calculated Metrics",kind="calculated",unit=unit,category=category,formula=formula,
        values=[PeriodValue(fiscal_year=row.fiscal_year,period_start=row.period_start,period_end=row.period_end,value=row.value,
            yoy_percent=row.yoy_percent,yoy_unavailable_reason=None,percent_of_revenue=None,source=None,
            yoy_input_fact_ids=[],revenue_input_fact_id=None,inputs=row.inputs,unavailable_reason=row.unavailable_reason,notes=row.notes) for row in rows])
