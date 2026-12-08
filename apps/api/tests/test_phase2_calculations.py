from datetime import date
from decimal import Decimal

import pytest

from app.services.calculations import Input, annual_growth, average_return, ratio, sum_amounts


def balance(value,year=2024,unit="USD_millions",currency="USD"):
    return Input(None if value is None else Decimal(str(value)),unit,currency,"instant",date(year,6,30),date(year,6,30))


def annual_income(value=88136):
    return Input(Decimal(value),period_start=date(2023,7,1),period_end=date(2024,6,30))


def test_roa_uses_average_balances_instead_of_ending_assets():
    result=average_return(annual_income(),balance(411976,2023),balance(512163))
    assert float(result)==pytest.approx(19.074186892)
    assert float(result)!=pytest.approx(88136/512163*100)


@pytest.mark.parametrize("opening,closing",[(None,512163),(411976,None),(0,0),(-20,10)])
def test_average_return_missing_or_non_positive_average_is_unavailable(opening,closing):
    assert average_return(annual_income(),balance(opening,2023),balance(closing)) is None


@pytest.mark.parametrize("opening,closing",[(balance(10,2022),balance(20)),(balance(10,2023),balance(20,2025))])
def test_average_return_requires_correct_opening_and_closing_dates(opening,closing):
    with pytest.raises(ValueError,match="bound the income period"):
        average_return(annual_income(),opening,closing)


def test_average_return_rejects_quarterly_income():
    quarter=Input(Decimal(10),period_start=date(2024,4,1),period_end=date(2024,6,30))
    with pytest.raises(ValueError,match="complete Microsoft fiscal year"):
        average_return(quarter,balance(100,2023),balance(200))


def test_average_return_rejects_mismatched_units_or_currency():
    with pytest.raises(ValueError,match="matching monetary"):
        average_return(annual_income(),balance(10,2023,currency="EUR"),balance(20))


def test_point_in_time_ratio_and_missing_denominator():
    assert float(ratio(balance(159734),balance(125286)))==pytest.approx(1.274954903)
    assert ratio(balance(10),balance(0)) is None
    assert ratio(balance(10),balance(None)) is None
    with pytest.raises(ValueError,match="matching"):
        ratio(balance(10,2023),balance(20))


def test_sum_keeps_missing_debt_missing_and_preserves_metadata():
    result=sum_amounts(balance(6693),balance(2249),balance(42688))
    assert result.value==51630 and result.period_type=="instant"
    assert sum_amounts(balance(None),balance(2249),balance(42688)).value is None
    with pytest.raises(ValueError,match="monetary"):
        sum_amounts(balance(5,unit="percent"))


def test_property_equipment_growth_uses_consecutive_closing_balances():
    assert float(annual_growth(balance(135591),balance(95641,2023)))==pytest.approx(41.770788678)


@pytest.mark.parametrize("year,expected",[
    (2024,{"roa":19.074186892,"roe":37.133347377,"current_ratio":1.274954903,"debt_to_equity":0.192306976,"cash_flow_conversion":1.345057638,"capex_intensity":18.144842160,"revenue_growth":15.669962013,"interest_bearing_debt":51630,"simplified_fcf":74071}),
    (2025,{"roa":18.004784444,"roe":33.280824112,"current_ratio":1.353446445,"debt_to_equity":0.125629223,"cash_flow_conversion":1.337123890,"capex_intensity":22.912850875,"revenue_growth":14.932156232,"interest_bearing_debt":43151,"simplified_fcf":71611}),
    (2026,{"roa":19.420798488,"roe":34.038627450,"current_ratio":1.230327262,"debt_to_equity":0.091083147,"cash_flow_conversion":1.367748544,"capex_intensity":34.941040685,"revenue_growth":17.788686800,"interest_bearing_debt":40294,"simplified_fcf":66987}),
])
def test_real_amount_calculation_benchmarks(client,year,expected):
    response=client.get("/api/financials/ratios",params={"fiscal_year":year})
    assert response.status_code==200
    rows={row["id"]:row for row in response.json()["data"]}
    for metric,value in expected.items():
        assert rows[metric]["value"]==pytest.approx(value,abs=1e-8)
        assert rows[metric]["inputs"] and rows[metric]["formula"] and rows[metric]["definition"]


def test_roa_exposes_fy2023_opening_balance_source(client):
    row=client.get("/api/metrics/roa?fiscal_year=2024").json()["data"]
    assert row["kind"]=="calculated"
    sources=row["values"][0]["inputs"]
    opening=next(s for s in sources if s["metric_id"]=="total_assets" and s["fiscal_year"]==2023)
    assert opening["value"]==411976 and opening["period_end"]=="2023-06-30"
    assert "2024-docx" in opening["filing_id"]
    assert opening["local_document_url"] and opening["document_sha256"]


def test_fy2026_debt_definition_uses_reported_note_total_not_total_liabilities(client):
    row=client.get("/api/metrics/debt_to_equity?fiscal_year=2026").json()["data"]
    assert "finance leases" in row["definition"]
    inputs=row["values"][0]["inputs"]
    assert {s["metric_id"] for s in inputs}=={"note_total_debt","stockholders_equity"}
    assert "not imputed as zero" in row["definition"]
