import hashlib
import json
from decimal import Decimal

import pytest
from sqlalchemy import delete,func,select

from app.database import Base,make_engine,make_session_factory
from app.ingestion import extract_reports,numbers
from app.models import FactEvidence,FinancialFact,Filing
from app.phase2_seed import MANIFEST,import_phase2
from app.seed import ACTIVE_FILING_ID,SEED_PATH,seed_database
from app.services.financials import all_facts,calculated_metrics


def rows(client,path,year=None):
    response=client.get(path,params={"fiscal_year":year} if year else {})
    assert response.status_code==200
    return {row["id"]:row for row in response.json()["data"]["metrics"]}


def test_split_word_cells_keep_accounting_parentheses():
    assert numbers(["$","(7,056",")","","(4,738",")","(6,059",")"])==[-7056,-4738,-6059]
    assert numbers(["$","0","$","(0.67)"])==[0,-0.67]


def test_docx_extraction_reproduces_manifest_exactly():
    assert extract_reports()==json.loads(MANIFEST.read_text())


@pytest.mark.parametrize("year,assets,liabilities,equity,cash,ppe",[
    (2024,512163,243686,268477,18315,135591),(2025,619003,275524,343479,30242,204966),(2026,758376,315989,442387,20935,313076)])
def test_balance_sheet_verified_totals_and_asset_identity(client,year,assets,liabilities,equity,cash,ppe):
    report=rows(client,"/api/financials/balance-sheet",year)
    value=lambda key:report[key]["values"][0]["value"]
    assert value("total_assets")==assets
    assert value("total_liabilities")==liabilities
    assert value("stockholders_equity")==equity
    assert value("cash_equivalents")==cash and value("property_equipment")==ppe
    assert assets==liabilities+equity
    assert value("cash_and_investments")==value("cash_equivalents")+value("short_term_investments")
    assert value("current_assets")==sum(value(k) for k in ["cash_and_investments","accounts_receivable","inventories","other_current_assets"])
    assert assets==sum(value(k) for k in ["current_assets","property_equipment","operating_lease_assets","equity_other_investments","goodwill","intangible_assets","other_long_term_assets"])
    assert all(v["source"]["period_type"]=="instant" for row in report.values() for v in row["values"] if v["source"])


@pytest.mark.parametrize("year,ocf,investing,financing,net_change",[(2024,118548,-96970,-37757,-16389),(2025,136162,-72599,-51699,11927),(2026,182935,-139500,-52546,-9307)])
def test_cash_flow_reconciles_from_underlying_signed_rows(client,year,ocf,investing,financing,net_change):
    report=rows(client,"/api/financials/cash-flow",year)
    value=lambda key:report[key]["values"][0]["value"]
    assert value("operating_cash_flow")==ocf and value("investing_cash_flow")==investing and value("financing_cash_flow")==financing
    assert sum(value(k) for k in ["net_income","depreciation_amortization_other","stock_based_compensation","investment_losses_gains","deferred_income_taxes","cf_receivables","cf_inventories","cf_other_current_assets","cf_other_long_term_assets","cf_accounts_payable","cf_unearned_revenue","cf_income_taxes","cf_other_current_liabilities","cf_other_long_term_liabilities"])==ocf
    assert sum(value(k) for k in ["short_term_debt_cash_flow","debt_issued","debt_repaid","stock_issued","stock_repurchases","dividends_paid","financing_other"])==financing
    assert -value("cash_capex")+sum(value(k) for k in ["acquisitions","investments_purchased","investments_matured","investments_sold","investing_other"])==investing
    assert ocf+investing+financing+value("fx_cash_effect")==net_change==value("net_change_cash")
    assert value("cash_beginning")+net_change==value("cash_ending")


def test_cash_flow_recast_preserves_original_and_latest_values(client):
    row=client.get("/api/metrics/depreciation_amortization_other?fiscal_year=2025").json()["data"]["values"][0]
    assert row["value"]==29433
    assert {v["value"] for v in row["versions"]}=={34153,29433}
    assert len({v["filing_id"] for v in row["versions"]})==2
    row=client.get("/api/metrics/investment_losses_gains?fiscal_year=2025").json()["data"]["values"][0]
    assert {v["value"] for v in row["versions"]}=={609,5329}


def test_balance_metric_details_do_not_mix_duration_revenue_into_inputs(client):
    row=client.get("/api/metrics/total_assets?fiscal_year=2025").json()["data"]["values"][0]
    assert row["percent_of_revenue"] is None and row["revenue_input_fact_id"] is None
    assert all(source["period_type"]=="instant" for source in row["inputs"])


@pytest.mark.parametrize("year,net,adjustment,adjusted",[(2024,88136,1126,89262),(2025,101832,3620,105452),(2026,133749,-4963,128786)])
def test_company_reported_non_gaap_reconciliation(client,year,net,adjustment,adjusted):
    report=rows(client,"/api/financials/earnings-quality",year)
    value=lambda key:report[key]["values"][0]["value"]
    assert value("net_income")==net and value("openai_adjustment_after_tax")==adjustment
    assert net+adjustment==adjusted==value("adjusted_net_income")
    assert report["adjusted_net_income"]["values"][0]["source"]["accounting_standard"]=="NON_GAAP"


def test_response_metadata_does_not_label_non_gaap_or_mixed_data_as_gaap(client):
    response=client.get('/api/metrics/adjusted_net_income?fiscal_year=2026').json()
    assert response['meta']['accounting_standard']=='NON_GAAP'
    assert client.get('/api/overview').json()['meta']['unit'].startswith('mixed')
    assert client.get('/api/metrics/short_term_debt?fiscal_year=2026').json()['meta']['status']=='unavailable'


def test_original_adjustment_basis_is_retained_as_distinct_disclosure(client):
    row=client.get("/api/metrics/adjusted_net_income_legacy?fiscal_year=2024").json()["data"]
    assert row["values"][0]["value"]==88136
    assert "not the FY2026" in row["definition"]


def test_company_growth_highlights_are_sourced_not_inferred(client):
    data=client.get("/api/overview").json()["data"]
    highlights={m["id"]:m for m in data["highlights"]["metrics"]}
    assert [v["value"] for v in highlights["azure_growth_reported"]["values"]]==[30,34,41]
    assert [v["value"] for v in highlights["commercial_cloud_growth_reported"]["values"]]==[16,15,17]
    assert all(v["source"]["unit"]=="percent" and "paragraph" in v["source"]["evidence_location"] for m in highlights.values() for v in m["values"])


def test_all_statement_sources_are_resolvable_and_periods_not_mixed(client):
    for endpoint in ["income-statement","balance-sheet","cash-flow","earnings-quality"]:
        report=rows(client,f"/api/financials/{endpoint}")
        for metric in report.values():
            for value in metric["values"]:
                if value["value"] is None:
                    assert value["unavailable_reason"] and value["source"] is None
                    continue
                source=value["source"]
                assert source["value"]==value["value"] and source["evidence_location"]
                assert source["document_sha256"] and source["local_document_url"]
                assert source["currency"]=="USD" and source["unit"]=="USD_millions"
                assert source["period_type"]==("instant" if endpoint=="balance-sheet" or metric["id"] in ("cash_beginning","cash_ending") else "duration")


def test_source_document_download_matches_original_checksum(client):
    source=client.get("/api/metrics/total_assets?fiscal_year=2026").json()["data"]["values"][0]["source"]
    response=client.get(source["local_document_url"])
    assert response.status_code==200
    assert hashlib.sha256(response.content).hexdigest()==source["document_sha256"]
    assert client.get("/api/filings/unknown/document").status_code==404


def test_source_download_refuses_modified_document(client,tmp_path,monkeypatch):
    import app.routers.financials as routes
    monkeypatch.setattr(routes,"ROOT",tmp_path)
    directory=tmp_path/'data'/'sources';directory.mkdir(parents=True)
    (directory/'msft_fy2026_annual.docx').write_bytes(b'modified source content')
    response=client.get('/api/filings/msft-fy2026-docx-v1/document')
    assert response.status_code==409
    assert response.json()['error']['code']=='SOURCE_DOCUMENT_CHANGED'


def test_upgrade_is_additive_and_phase1_income_is_not_duplicated(tmp_path):
    engine=make_engine(f"sqlite:///{tmp_path/'upgrade.db'}")
    Base.metadata.create_all(engine)
    factory=make_session_factory(engine)
    with factory() as session:
        seed_database(session)
        snapshot={f.id:(f.metric_id,f.value,f.source_filing_id,f.source_location) for f in session.scalars(select(FinancialFact))}
        import_phase2(session)
        import_phase2(session)
        for id,expected in snapshot.items():
            fact=session.get(FinancialFact,id)
            assert (fact.metric_id,fact.value,fact.source_filing_id,fact.source_location)==expected
        income_ids=[m["id"] for m in json.loads(SEED_PATH.read_text())["metrics"] if m["statement"]=="Income Statements"]
        count=session.scalar(select(func.count()).select_from(FinancialFact).where(FinancialFact.metric_id.in_(income_ids),FinancialFact.fiscal_year.in_([2024,2025,2026])))
        assert count==39
        assert session.scalar(select(func.count()).select_from(FinancialFact))==457
    engine.dispose()


def test_manifest_cannot_silently_change_after_import(client,tmp_path):
    data=json.loads(MANIFEST.read_text());data["facts"][0]["value"]=123
    modified=tmp_path/'manifest.json';modified.write_text(json.dumps(data))
    with client.app.state.session_factory() as session:
        with pytest.raises(ValueError,match="create a new version"):import_phase2(session,modified)


def test_missing_opening_balance_produces_unavailable_roa(client):
    with client.app.state.session_factory() as session:
        ids=list(session.scalars(select(FinancialFact.id).where(FinancialFact.metric_id=="total_assets",FinancialFact.fiscal_year==2023)))
        session.execute(delete(FactEvidence).where(FactEvidence.fact_id.in_(ids)))
        session.execute(delete(FinancialFact).where(FinancialFact.id.in_(ids)))
        session.commit()
        row=next(r for r in calculated_metrics(session,[2024]) if r.id=="roa")
        assert row.value is None and "total_assets FY2023" in row.unavailable_reason
