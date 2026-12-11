import hashlib
import json
from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import delete, func, select

from app.business_ingestion import CURRENT_BASIS, MANIFEST, ORIGINAL_BASIS, SEGMENTS, extract_business_reports, segment_table
from app.database import Base, make_engine, make_session_factory
from app.models import BusinessDisclosure, DataImport, FinancialFact, SegmentEvidence, SegmentFact
from app.phase2_seed import import_phase2
from app.phase3_seed import import_phase3
from app.seed import seed_database
from app.ingestion import SOURCE_DIR, read_docx
from app.services.calculations import Input, difference, growth_contribution, growth_spread


def metric(client, key, measure, year=None):
    response = client.get(f"/api/metrics/segment.{key}.{measure}", params={"fiscal_year": year} if year else {})
    assert response.status_code == 200
    return response.json()["data"]


def values(response):
    return [row["value"] for row in response["values"]]


def test_business_extraction_is_reproducible_and_missing_original_costs_are_explicit():
    manifest = json.loads(MANIFEST.read_text())
    assert extract_business_reports() == manifest
    assert len(manifest["segment_facts"]) == 84
    assert len(manifest["disclosures"]) == 116
    assert len(manifest["reconciliation"]) == 12
    assert len(manifest["unavailable"]) == 12
    assert all(row["value"] is None and "not reconstructed" in row["reason"] for row in manifest["unavailable"])


def test_segment_table_rejects_amounts_that_do_not_match_the_disclosed_total():
    tables, _ = read_docx(SOURCE_DIR / 'msft_fy2026_annual.docx')
    table = next(table for table in tables if table['index'] == 67)
    table['rows'][8][1] = '$139,997'
    with pytest.raises(ValueError, match='disclosed total'):
        segment_table(table,2026)


@pytest.mark.parametrize("key,revenue,cost,expenses,income", [
    ("productivity-business-processes", [106820,120810,139996], [19611,22422,25017], [27548,28615,31100], [59661,69773,83879]),
    ("intelligent-cloud", [87464,106265,137791], [29611,40171,57876], [20040,21505,22943], [37813,44589,56972]),
    ("more-personal-computing", [50838,54649,54052], [24892,25238,23481], [13987,15245,16185], [11959,14166,14386]),
])
def test_exact_segment_amounts_and_operating_reconciliation(client,key,revenue,cost,expenses,income):
    assert values(metric(client,key,"revenue")) == revenue
    assert values(metric(client,key,"cost_of_revenue")) == cost
    assert values(metric(client,key,"operating_expenses")) == expenses
    assert values(metric(client,key,"operating_income")) == income
    assert [r-c-e for r,c,e in zip(revenue,cost,expenses)] == income


@pytest.mark.parametrize("year", [2024,2025,2026])
def test_all_segment_measures_reconcile_to_existing_company_facts(client,year):
    data = client.get(f"/api/business-analysis?fiscal_year={year}").json()["data"]
    consolidated = {row["id"]:row["values"][0]["value"] for row in client.get(f"/api/financials/income-statement?fiscal_year={year}").json()["data"]["metrics"]}
    totals = {measure:sum(next(m for m in segment["metrics"] if m["id"].endswith("."+measure))["values"][0]["value"] for segment in data["segments"]) for measure in ("revenue","cost_of_revenue","operating_expenses","operating_income","growth_contribution_pp","growth_contribution_share","revenue_share")}
    assert totals["revenue"] == consolidated["revenue"]
    assert totals["cost_of_revenue"] == consolidated["cost_of_revenue"]
    assert totals["operating_income"] == consolidated["operating_income"]
    assert totals["operating_expenses"] == sum(consolidated[m] for m in ("research_and_development","sales_and_marketing","general_and_administrative"))
    company_growth = client.get(f"/api/metrics/revenue_growth?fiscal_year={year}").json()["data"]["values"][0]["value"]
    assert totals["growth_contribution_pp"] == pytest.approx(company_growth)
    assert totals["growth_contribution_share"] == pytest.approx(100)
    assert totals["revenue_share"] == pytest.approx(100)


@pytest.mark.parametrize("key,measure,expected", [
    ("productivity-business-processes","operating_margin",[55.851900393,57.754324973,59.915283294]),
    ("intelligent-cloud","operating_margin",[43.232644288,41.960193855,41.346677214]),
    ("more-personal-computing","operating_margin",[23.523742083,25.921791799,26.615111374]),
    ("intelligent-cloud","gross_margin",[66.144928199,62.197336847,57.997256715]),
    ("productivity-business-processes","expense_ratio",[25.789178057,23.685953150,22.214920426]),
    ("intelligent-cloud","growth_spread",[-2.915671951,-14.166721660,-14.406742213]),
    ("productivity-business-processes","growth_contribution_pp",[5.978340372,5.707362048,6.810211413]),
    ("more-personal-computing","growth_contribution_pp",[2.839817851,1.554736009,-0.211909528]),
    ("more-personal-computing","growth_contribution_share",[18.122684976,10.411999344,-1.191260102]),
])
def test_real_amount_calculation_benchmarks(client,key,measure,expected):
    data = metric(client,key,measure)
    assert values(data) == pytest.approx(expected,abs=1e-8)
    assert data["kind"] == "calculated" and data["formula"]
    assert all(value["inputs"] for value in data["values"])


def test_recast_history_and_original_cost_unavailability(client):
    row = metric(client,"productivity-business-processes","revenue",2024)["values"][0]
    assert row["value"] == 106820
    assert {source["value"] for source in row["versions"]} == {77728,106820}
    assert {source["classification_basis"] for source in row["versions"]} == {CURRENT_BASIS,ORIGINAL_BASIS}
    assert all(source["document_sha256"] and source["evidence_location"] for source in row["versions"])
    original = metric(client,"productivity-business-processes","original.cost_of_revenue",2024)["values"][0]
    assert original["value"] is None and original["source"] is None and "Not separately disclosed" in original["unavailable_reason"]
    assert values(metric(client,"productivity-business-processes","original.revenue",2024)) == [77728]
    assert values(metric(client,"intelligent-cloud","original.operating_income",2024)) == [49584]


def test_fy2024_growth_uses_recast_fy2023_baseline_not_original_composition(client):
    row = metric(client,"productivity-business-processes","revenue_growth",2024)["values"][0]
    assert row["value"] == pytest.approx(13.456044014)
    assert {source["value"] for source in row["inputs"]} == {106820,94151}
    assert all(source["classification_basis"] == CURRENT_BASIS for source in row["inputs"])
    assert next(source for source in row["inputs"] if source["fiscal_year"] == 2023)["filing_id"] == "msft-fy2025-docx-v1"


def test_missing_current_basis_input_does_not_fall_back_to_non_comparable_original(client):
    with client.app.state.session_factory() as session:
        ids = list(session.scalars(select(SegmentFact.id).where(SegmentFact.segment_id == "productivity-business-processes-fy2026",SegmentFact.metric_id == "revenue",SegmentFact.fiscal_year == 2023)))
        session.execute(delete(SegmentEvidence).where(SegmentEvidence.fact_id.in_(ids)))
        session.execute(delete(SegmentFact).where(SegmentFact.id.in_(ids)))
        session.commit()
    row = metric(client,"productivity-business-processes","revenue_growth",2024)["values"][0]
    assert row["value"] is None and "same classification basis" in row["unavailable_reason"]
    assert all(source["classification_basis"] == CURRENT_BASIS for source in row["inputs"])


@pytest.mark.parametrize("driver,expected", [
    ("azure",[30,34,41]),("commercial-cloud",[16,15,17]),("linkedin",[9,9,11]),("dynamics365",[24,19,18]),
    ("xbox",[39,9,-7]),("xbox-content",[50,16,-5]),("xbox-hardware",[-13,-25,-29]),("search-ex-tac",[12,20,12]),
])
def test_reported_product_growth_is_not_an_inferred_absolute_amount(client,driver,expected):
    data = client.get('/api/business-analysis/drivers').json()['data']
    row = next(row for row in data if row['id'] == driver)
    assert values(row['growth']) == expected
    assert row['growth']['unit'] == 'percent' and row['growth']['kind'] == 'reported'
    if driver not in ('linkedin','xbox'):
        assert values(row['revenue']) == [None,None,None]
        assert all(value['unavailable_reason'] for value in row['revenue']['values'])
    assert all(value['yoy_percent'] is None for value in row['growth']['values'])


def test_matching_product_revenue_and_definition_changes_are_explicit(client):
    data = {row['id']:row for row in client.get('/api/business-analysis/drivers').json()['data']}
    assert values(data['linkedin']['revenue']) == [16372,17812,19817]
    assert values(data['xbox']['revenue']) == [21503,23455,21790]
    assert 'Definitions differ' in data['commercial-cloud']['growth']['definition']
    assert all('not organic growth' in row['notes'] for row in data['xbox']['growth']['values'])


def test_calculations_link_relevant_mda_with_source_basis_and_original_context(client):
    data = metric(client,'intelligent-cloud','growth_spread',2026)
    evidence = data['research_evidence']
    assert any('AI infrastructure' in row['text'] and 'Cost of revenue' in row['text'] for row in evidence)
    assert all(row['evidence_type'] == 'management_explanation' and row['source']['document_sha256'] for row in evidence)
    original = metric(client,'intelligent-cloud','revenue_growth',2024)['research_evidence']
    assert any(row['classification_basis'] == ORIGINAL_BASIS and 'context only' in row['comparability_note'] for row in original)
    assert any(row['classification_basis'] == CURRENT_BASIS and 'recast' in row['text'] for row in original)


def test_unreviewed_analyst_interpretation_is_not_published_as_research(client):
    with client.app.state.session_factory() as session:
        existing = session.scalar(select(BusinessDisclosure).where(BusinessDisclosure.evidence_type == 'management_explanation'))
        fields = {column.name:getattr(existing,column.name) for column in BusinessDisclosure.__table__.columns}
        fields.update(id='unreviewed-test-interpretation',evidence_type='analyst_interpretation',review_status='unreviewed',reviewed_by=None,text='PRIVATE UNREVIEWED CONCLUSION')
        session.add(BusinessDisclosure(**fields)); session.commit()
    response = client.get('/api/business-analysis')
    assert 'PRIVATE UNREVIEWED CONCLUSION' not in response.text
    assert 'No researcher-reviewed' in response.json()['data']['research_status']['analyst_interpretation']


def test_segment_source_downloads_and_fact_types_resolve_through_existing_inspector(client):
    row = metric(client,'intelligent-cloud','cost_of_revenue',2026)['values'][0]
    source = row['source']
    assert source['fact_type'] == 'segment' and source['accounting_standard'] == 'SEGMENT_DISCLOSURE'
    downloaded = client.get(source['local_document_url'])
    assert hashlib.sha256(downloaded.content).hexdigest() == source['document_sha256']
    details = metric(client,'intelligent-cloud','growth_contribution_pp',2026)['values'][0]['inputs']
    sources = client.get('/api/metrics/segment.intelligent-cloud.growth_contribution_pp/sources?fiscal_year=2026').json()['data']
    assert len(sources) == len(details) == 3
    assert {row['fact_type'] for row in sources} == {'financial','segment'}
    driver = client.get('/api/metrics/driver.azure.growth_rate?fiscal_year=2026').json()['data']['values'][0]['source']
    assert driver['fact_type'] == 'business_disclosure' and isinstance(driver['fact_id'],str)


def test_business_api_year_filters_and_structured_errors(client):
    response = client.get('/api/business-analysis?fiscal_year=2025')
    data = response.json()['data']
    assert data['fiscal_years'] == [2025]
    assert all([value['fiscal_year'] for value in metric['values']] == [2025] for segment in data['segments'] for metric in segment['metrics'])
    assert 'SEGMENT_DISCLOSURE' in response.json()['meta']['accounting_standard']
    assert client.get('/api/business-analysis?fiscal_year=2023').status_code == 422
    assert client.get('/api/business-analysis/segments/unknown').status_code == 404
    assert client.get('/api/metrics/segment.unknown.revenue').status_code == 404
    assert client.get('/api/metrics/driver.azure.unknown').status_code == 404
    assert client.get('/api/metrics/operating_expenses').status_code == 404
    assert client.get('/api/metrics/segment.intelligent-cloud.revenue').json()['meta']['dataset_version'] == 'phase3-v1'
    assert client.get('/api/metrics/driver.azure.growth_rate/sources').json()['meta']['dataset_version'] == 'phase3-v1'
    assert client.get('/api/metrics/revenue').json()['meta']['dataset_version'] == 'phase2-v1'
    assert client.get('/api/business-analysis/segments/intelligent-cloud?fiscal_year=2026').json()['data']['id'] == 'intelligent-cloud'


def test_phase3_import_preserves_every_existing_field_and_is_idempotent(tmp_path):
    engine = make_engine(f"sqlite:///{tmp_path/'upgrade.db'}")
    Base.metadata.create_all(engine)
    with make_session_factory(engine)() as session:
        seed_database(session); import_phase2(session)
        snapshot = {table.name:[dict(row) for row in session.execute(table.select()).mappings()] for table in Base.metadata.sorted_tables}
        import_phase3(session); import_phase3(session)
        for name,rows in snapshot.items():
            table = Base.metadata.tables[name]
            for expected in rows:
                actual = dict(session.execute(table.select().where(table.c.id == expected['id'])).mappings().one())
                assert actual == expected
        assert session.scalar(select(func.count()).select_from(FinancialFact)) == 457
        assert session.scalar(select(func.count()).select_from(SegmentFact)) == 84
        assert session.scalar(select(func.count()).select_from(SegmentEvidence)) == 144
        assert session.scalar(select(func.count()).select_from(BusinessDisclosure)) == 116
    engine.dispose()


def test_manifest_changes_require_new_version(client,tmp_path):
    data = json.loads(MANIFEST.read_text()); data['segment_facts'][0]['value'] = 1
    changed = tmp_path/'changed.json'; changed.write_text(json.dumps(data))
    with client.app.state.session_factory() as session:
        with pytest.raises(ValueError,match='create a new version'):
            import_phase3(session,changed)


def test_conflicting_existing_segment_is_never_silently_replaced(tmp_path):
    engine = make_engine(f"sqlite:///{tmp_path/'conflict.db'}"); Base.metadata.create_all(engine)
    with make_session_factory(engine)() as session:
        seed_database(session); import_phase2(session)
        original = session.scalar(select(SegmentFact).where(SegmentFact.metric_id == 'revenue'))
        original.value = Decimal(999); session.commit()
        with pytest.raises(ValueError,match='Existing segment fact differs'):
            import_phase3(session)
        assert session.scalar(select(func.count()).select_from(SegmentFact)) == 6
        assert session.scalar(select(func.count()).select_from(SegmentEvidence)) == 0
        assert session.get(DataImport,'phase3-v1') is None
        assert session.get(SegmentFact,original.id).value == Decimal(999)
    engine.dispose()


def monetary(value,year=2026,currency='USD'):
    return Input(None if value is None else Decimal(value),currency=currency,period_start=date(year-1,7,1),period_end=date(year,6,30))


def test_growth_contribution_and_efficiency_missing_inputs_and_period_guards():
    assert float(growth_contribution(monetary(54052),monetary(54649,2025),monetary(281724,2025))) == pytest.approx(-0.211909528)
    assert growth_contribution(monetary(54052),monetary(None,2025),monetary(281724,2025)) is None
    assert growth_contribution(monetary(54052),monetary(54649,2025),monetary(0,2025)) is None
    assert growth_spread(monetary(137791),monetary(106265,2025),monetary(None),monetary(40171,2025)) is None
    with pytest.raises(ValueError,match='consecutive'):
        growth_contribution(monetary(54052),monetary(54649,2024),monetary(281724,2024))
    with pytest.raises(ValueError,match='currencies'):
        difference(monetary(10),monetary(3,currency='EUR'))


def test_percentage_rates_cannot_be_used_as_monetary_segment_growth_inputs():
    percentage = Input(Decimal(30),unit='percent',currency='not_applicable')
    with pytest.raises(ValueError,match='monetary'):
        growth_contribution(percentage,percentage,percentage)
    with pytest.raises(ValueError,match='monetary'):
        growth_spread(percentage,percentage,percentage,percentage)
