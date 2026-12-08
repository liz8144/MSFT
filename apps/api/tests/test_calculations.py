from datetime import date
from decimal import Decimal

import pytest

from app.services.calculations import Input, growth, margin, simplified_fcf


def amount(value, **kwargs):
    return Input(Decimal(str(value)) if value is not None else None, **kwargs)


def test_revenue_growth_uses_prior_year_as_denominator():
    assert float(growth(amount(331839), amount(281724))) == pytest.approx(17.7886925)


@pytest.mark.parametrize("previous", [None, 0, -4901])
def test_unusable_growth_baseline_is_missing_not_zero(previous):
    assert growth(amount(10697), amount(previous)) is None


def test_negative_current_value_can_have_negative_growth():
    assert growth(amount(-50), amount(100)) == -150


def test_margin_uses_revenue_not_cost():
    assert float(margin(amount(155237), amount(331839))) == pytest.approx(46.78080756)


@pytest.mark.parametrize("numerator,denominator", [(None, 100), (50, None), (50, 0), (50, -10)])
def test_margin_handles_missing_and_invalid_denominators(numerator, denominator):
    assert margin(amount(numerator), amount(denominator)) is None


@pytest.mark.parametrize("ocf,capex,expected", [(118548, 44477, 74071), (136162, 64551, 71611), (182935, 115948, 66987), (10, 20, -10)])
def test_simplified_fcf(ocf, capex, expected):
    assert simplified_fcf(amount(ocf), amount(capex)) == expected


def test_fcf_requires_positive_outflow_capex():
    with pytest.raises(ValueError, match="positive outflow"):
        simplified_fcf(amount(100), amount(-50))
    assert simplified_fcf(amount(None), amount(50)) is None


@pytest.mark.parametrize("override", [{"unit": "USD"}, {"currency": "EUR"}, {"period_type": "instant"}])
@pytest.mark.parametrize("calculate", [growth, margin, simplified_fcf])
def test_incompatible_inputs_are_rejected(override, calculate):
    with pytest.raises(ValueError, match="matching units"):
        calculate(amount(100), amount(50, **override))


def test_margin_cannot_mix_two_reporting_periods():
    with pytest.raises(ValueError, match="same reporting period"):
        margin(amount(10, period_end=date(2025, 6, 30)), amount(100, period_end=date(2026, 6, 30)))


def test_yoy_rejects_skipped_fiscal_years():
    with pytest.raises(ValueError, match="consecutive fiscal years"):
        growth(amount(100, period_end=date(2026, 6, 30)), amount(50, period_end=date(2024, 6, 30)))
