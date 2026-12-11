import json
from decimal import Decimal

import pytest
from sqlalchemy import func, select

from app.models import FinancialFact, SegmentFact
from app.seed import ACTIVE_FILING_ID, SEED_PATH, seed_database


def metrics_by_id(client, year=None):
    response = client.get("/api/financials/income-statement", params={"fiscal_year": year} if year else {})
    assert response.status_code == 200
    return {metric["id"]: metric for metric in response.json()["data"]["metrics"]}


@pytest.mark.parametrize("year,revenue,operating,net", [(2024, 245122, 109433, 88136), (2025, 281724, 128528, 101832), (2026, 331839, 155237, 133749)])
def test_reported_totals_match_requirement_and_official_report(client, year, revenue, operating, net):
    rows = metrics_by_id(client, year)
    assert rows["revenue"]["values"][0]["value"] == revenue
    assert rows["operating_income"]["values"][0]["value"] == operating
    assert rows["net_income"]["values"][0]["value"] == net


@pytest.mark.parametrize("year", [2024, 2025, 2026])
def test_statement_accounting_identities(client, year):
    rows = metrics_by_id(client, year)
    value = lambda metric: rows[metric]["values"][0]["value"]
    assert value("product_revenue") + value("service_revenue") == value("revenue")
    assert value("revenue") - value("cost_of_revenue") == value("gross_profit")
    assert value("gross_profit") - sum(value(metric) for metric in ["research_and_development", "sales_and_marketing", "general_and_administrative"]) == value("operating_income")
    assert value("operating_income") + value("other_income_expense") == value("income_before_tax")
    assert value("income_before_tax") - value("income_tax") == value("net_income")


def test_fiscal_year_selection_and_backend_calculation(client):
    rows = metrics_by_id(client, 2026)
    assert {value["fiscal_year"] for metric in rows.values() for value in metric["values"]} == {2026}
    value = rows["revenue"]["values"][0]
    assert value["period_start"] == "2025-07-01"
    assert value["period_end"] == "2026-06-30"
    assert value["yoy_percent"] == pytest.approx((331839 / 281724 - 1) * 100)
    assert value["percent_of_revenue"] == 100
    assert len(value["yoy_input_fact_ids"]) == 2


def test_missing_prior_year_and_negative_baseline_are_explicit(client):
    rows = metrics_by_id(client)
    value = rows["revenue"]["values"][0]
    assert value["yoy_percent"] == pytest.approx(15.669962013)
    assert value["yoy_unavailable_reason"] is None
    assert rows["operating_income"]["values"][0]["yoy_percent"] is None
    other = rows["other_income_expense"]["values"][-1]
    assert other["value"] == 10697
    assert other["yoy_percent"] is None
    assert "Non-positive" in other["yoy_unavailable_reason"]


def test_sources_resolve_to_facts_and_preserve_comparative_version(client):
    rows = metrics_by_id(client)
    for metric in rows.values():
        response = client.get(f"/api/metrics/{metric['id']}/sources")
        assert response.status_code == 200
        sources = response.json()["data"]
        assert len(sources) == 3
        for value, source in zip(metric["values"], sources):
            assert source["fact_id"] == value["source"]["fact_id"]
            assert source["value"] == value["value"]
            assert source["url"] == "https://www.microsoft.com/investor/reports/ar26/index.html"
            assert source["location"].startswith("Income Statements /")
            assert source["verification_status"] == "verified_official"
            assert source["version"] == "FY2026 comparative presentation"
            assert source["currency"] == "USD" and source["unit"] == "USD_millions"


def test_cash_capex_preserves_original_negative_reported_amount(client):
    response = client.get("/api/metrics/cash_capex?fiscal_year=2026")
    value = response.json()["data"]["values"][0]
    assert value["value"] == 115948
    assert value["source"]["reported_value"] == -115948
    assert value["source"]["normalization"] == "positive_cash_outflow"


def test_ratio_and_fcf_results_include_inputs_and_formula(client):
    response = client.get("/api/financials/ratios?fiscal_year=2026")
    assert response.status_code == 200
    rows = {row["id"]: row for row in response.json()["data"]}
    assert rows["simplified_fcf"]["value"] == 66987
    assert rows["operating_margin"]["value"] == pytest.approx(155237 / 331839 * 100)
    assert rows["simplified_fcf"]["kind"] == "calculated"
    assert len(rows["simplified_fcf"]["input_fact_ids"]) == 2
    assert rows["simplified_fcf"]["formula"]


def test_missing_balance_sheet_row_is_not_fabricated(client):
    response = client.get("/api/financials/balance-sheet")
    assert response.json()["meta"]["status"] == "available"
    row=next(row for row in response.json()["data"]["metrics"] if row["id"]=="short_term_debt")
    assert row["values"][-1]["value"] is None
    assert "Not separately disclosed" in row["values"][-1]["unavailable_reason"]
    assert response.json()["meta"]["period_type"] == "instant"


@pytest.mark.parametrize("year", [2023, 2027, "FY2026", 0])
def test_invalid_fiscal_year_has_structured_error(client, year):
    response = client.get("/api/financials/income-statement", params={"fiscal_year": year})
    assert response.status_code == 422
    assert response.json()["data"] is None
    assert response.json()["error"]["message"]


def test_missing_metric_is_404(client):
    response = client.get("/api/metrics/invented_metric")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "METRIC_NOT_FOUND"


def test_company_periods_are_database_backed(client):
    response = client.get("/api/company")
    assert response.status_code == 200
    assert response.json()["data"]["available_fiscal_years"] == [2024, 2025, 2026]
    assert response.json()["data"]["data_as_of"] == "2026-06-30"


def test_segment_totals_reconcile_without_exposing_unbuilt_ui(client):
    with client.app.state.session_factory() as session:
        assert session.scalar(select(func.sum(SegmentFact.value)).where(SegmentFact.metric_id == "revenue", SegmentFact.source_filing_id == ACTIVE_FILING_ID)) == Decimal(331839)
        assert session.scalar(select(func.sum(SegmentFact.value)).where(SegmentFact.metric_id == "operating_income", SegmentFact.source_filing_id == ACTIVE_FILING_ID)) == Decimal(155237)


def test_seed_is_idempotent_and_refuses_silent_overwrite(client, tmp_path):
    with client.app.state.session_factory() as session:
        seed_database(session)
        assert session.scalar(select(func.count()).select_from(FinancialFact).where(FinancialFact.source_filing_id==ACTIVE_FILING_ID)) == 45
        data = json.loads(SEED_PATH.read_text())
        data["facts"][0]["value"] = 123
        changed = tmp_path / "changed.json"
        changed.write_text(json.dumps(data))
        with pytest.raises(ValueError, match="never overwrite history"):
            seed_database(session, changed)
        assert session.scalar(select(func.count()).select_from(FinancialFact).where(FinancialFact.source_filing_id==ACTIVE_FILING_ID)) == 45
