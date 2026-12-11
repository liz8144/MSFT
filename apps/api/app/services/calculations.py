"""Financial arithmetic belongs here; clients only format returned results."""
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from datetime import timedelta


@dataclass(frozen=True)
class Input:
    value: Decimal | None
    unit: str = "USD_millions"
    currency: str = "USD"
    period_type: str = "duration"
    period_start: date | None = None
    period_end: date | None = None


def compatible(a: Input, b: Input, *, same_period: bool = True) -> None:
    if (a.unit, a.currency, a.period_type) != (b.unit, b.currency, b.period_type):
        raise ValueError("Calculation requires matching units, currencies and period types")
    if a.period_type != "duration":
        raise ValueError("This calculation requires duration facts")
    if same_period and (a.period_start, a.period_end) != (b.period_start, b.period_end):
        raise ValueError("Calculation requires the same reporting period")


def growth(current: Input, previous: Input) -> Decimal | None:
    compatible(current, previous, same_period=False)
    if current.period_end and previous.period_end:
        if current.period_end.year - previous.period_end.year != 1 or (current.period_end.month, current.period_end.day) != (previous.period_end.month, previous.period_end.day):
            raise ValueError("YoY requires consecutive fiscal years")
    if current.value is None or previous.value is None or previous.value <= 0:
        return None
    return (current.value / previous.value - 1) * 100


def margin(numerator: Input, revenue: Input) -> Decimal | None:
    compatible(numerator, revenue)
    if numerator.value is None or revenue.value is None or revenue.value <= 0:
        return None
    return numerator.value / revenue.value * 100


def simplified_fcf(ocf: Input, capex: Input) -> Decimal | None:
    compatible(ocf, capex)
    if ocf.value is None or capex.value is None:
        return None
    if capex.value < 0:
        raise ValueError("Cash CapEx must be a positive outflow magnitude")
    return ocf.value - capex.value


def ratio(numerator: Input, denominator: Input, *, percentage=False) -> Decimal | None:
    """A same-period ratio; monetary inputs may both be instant or both duration."""
    if (numerator.unit, numerator.currency, numerator.period_type, numerator.period_start, numerator.period_end) != (denominator.unit, denominator.currency, denominator.period_type, denominator.period_start, denominator.period_end):
        raise ValueError("Ratio requires matching currency, unit and reporting period")
    if numerator.unit != "USD_millions":
        raise ValueError("Financial ratios require monetary inputs")
    if numerator.value is None or denominator.value is None or denominator.value <= 0:
        return None
    return numerator.value / denominator.value * (100 if percentage else 1)


def average_return(income: Input, opening: Input, closing: Input) -> Decimal | None:
    """Annual GAAP net income divided by the average opening and closing balance."""
    if len({(value.unit, value.currency) for value in (income, opening, closing)}) != 1 or income.unit != "USD_millions":
        raise ValueError("Average return requires matching monetary units and currency")
    if income.period_type != "duration" or opening.period_type != "instant" or closing.period_type != "instant":
        raise ValueError("Average return needs duration income and instant balances")
    if not income.period_start or not income.period_end or not opening.period_end or not closing.period_end:
        raise ValueError("Average return requires complete reporting dates")
    if income.period_start != date(income.period_end.year-1,7,1) or income.period_end != date(income.period_end.year,6,30):
        raise ValueError("Average return currently supports a complete Microsoft fiscal year")
    if opening.period_end != income.period_start - timedelta(days=1) or closing.period_end != income.period_end:
        raise ValueError("Opening and closing balances must bound the income period")
    if any(value.value is None for value in (income, opening, closing)):
        return None
    average = (opening.value + closing.value) / 2
    return income.value / average * 100 if average > 0 else None


def sum_amounts(*values: Input) -> Input:
    if not values:
        raise ValueError("At least one input is required")
    first = values[0]
    if first.unit != "USD_millions":
        raise ValueError("Sum requires monetary inputs")
    for value in values[1:]:
        if (value.unit, value.currency, value.period_type, value.period_start, value.period_end) != (first.unit, first.currency, first.period_type, first.period_start, first.period_end):
            raise ValueError("Sum requires matching currency, units and reporting period")
    value = None if any(item.value is None for item in values) else sum(item.value for item in values)
    return Input(value, first.unit, first.currency, first.period_type, first.period_start, first.period_end)


def annual_growth(current: Input, previous: Input) -> Decimal | None:
    if current.period_type == previous.period_type == "instant":
        return growth(Input(current.value, current.unit, current.currency, "duration", current.period_start, current.period_end), Input(previous.value, previous.unit, previous.currency, "duration", previous.period_start, previous.period_end))
    return growth(current, previous)


def difference(left: Input, right: Input) -> Input:
    """Subtract same-period monetary inputs, retaining their reporting metadata."""
    compatible(left, right)
    if left.unit != "USD_millions":
        raise ValueError("Difference requires monetary inputs")
    value = None if left.value is None or right.value is None else left.value - right.value
    return Input(value, left.unit, left.currency, left.period_type, left.period_start, left.period_end)


def revenue_change(current: Input, previous: Input) -> Input:
    """A signed annual amount change; missing baselines remain unavailable."""
    if current.unit != "USD_millions":
        raise ValueError("Revenue change requires monetary inputs")
    growth(current, previous)  # Validate matching units and consecutive fiscal endpoints.
    value = None if current.value is None or previous.value is None else current.value - previous.value
    return Input(value, current.unit, current.currency, current.period_type, current.period_start, current.period_end)


def growth_contribution(current: Input, previous: Input, company_previous: Input) -> Decimal | None:
    """Segment revenue change divided by prior consolidated revenue, in percentage points."""
    change = revenue_change(current, previous)
    compatible(previous, company_previous)
    if change.value is None or company_previous.value is None or company_previous.value <= 0:
        return None
    return change.value / company_previous.value * 100


def growth_spread(revenue: Input, prior_revenue: Input, cost: Input, prior_cost: Input) -> Decimal | None:
    if revenue.unit != "USD_millions":
        raise ValueError("Segment growth spread requires monetary inputs")
    compatible(revenue, cost)
    compatible(prior_revenue, prior_cost)
    revenue_rate, cost_rate = growth(revenue, prior_revenue), growth(cost, prior_cost)
    return None if revenue_rate is None or cost_rate is None else revenue_rate - cost_rate
