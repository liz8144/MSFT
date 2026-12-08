# Financial Data and Calculation Policy

## Source Documents

The [product requirements](PRODUCT_REQUIREMENTS.md) define the platform. Phase 2 uses the supplied Microsoft FY2024, FY2025 and FY2026 annual reports, retained unchanged under `data/sources/` with English filenames. The source DOCX checksums are recorded in `data/msft_phase2.json` and in the database.

The corresponding official annual reports are [FY2024](https://www.microsoft.com/investor/reports/ar24/index.html), [FY2025](https://www.microsoft.com/investor/reports/ar25/index.html) and [FY2026](https://www.microsoft.com/investor/reports/ar26/index.html). Core financial totals, recast line items and the FY2026 non-GAAP reconciliation were cross-checked against these reports. Verification date: 2026-12-08.

The original Phase 1 seed, `data/msft_annual.json`, remains immutable. All 45 original facts, including the income statement and OCF/CapEx facts, retain their IDs, amounts, source fields and versions. Additional source evidence is linked to these records instead of inserting duplicate income statement facts for FY2024–FY2026.

## Extraction and Audit Trail

`app.ingestion` reads `word/document.xml` directly and never executes document content. It identifies statement tables by their financial row labels, joins split Word currency and parenthesis cells, and parses signed values. Monetary amounts are USD millions; operational growth rates are percentages.

`data/msft_phase2.json` contains 412 additional versioned facts, 96 evidence links to existing facts, three document records, raw cells, excerpts and reconciliation notes. The database contains 457 company financial facts in total, including historical versions and supporting FY2023 records. The six Phase 1 segment facts remain separate.

Source positions use stable OOXML table/row or paragraph indices. These are not assumed PDF page numbers. Each source exposes its reporting period, unit, original signed value, normalized value, version, verification status and document checksum. Downloaded source files are checked against their stored checksum; a changed document returns a structured 409 error.

Regenerate the deterministic extraction with `make extract`. If an established source or manifest changes, create a new import/disclosure version rather than overwriting historical records. The Phase 1 seed's historical provenance fragment is preserved by a compatibility anchor in the English requirements document.

## Disclosure Versions and Recasts

Facts are unique by company, metric, fiscal year and source filing. Reimporting the same Phase 2 manifest is idempotent. Import metadata is stored in `data_imports`, and evidence in `fact_evidence`. Imports are transactional and reject silent changes under an existing import ID.

For each metric and fiscal year, select the latest available annual report presentation. Keep earlier disclosures available in Source Inspector. FY2024 balance sheet comparisons come from FY2025, while FY2025/FY2026 balances come from FY2026. FY2023 opening balances come from FY2024. Where a calculation spans reports, its exact input sources are exposed and overlapping figures are reconciled.

FY2026 recasts the following historical cash flow rows:

| Metric | Fiscal year | Earlier presentation | FY2026 presentation |
| --- | --- | ---: | ---: |
| Depreciation, amortization, and other | FY2024 | 22,287 | 20,958 |
| Investment losses/(gains) reconciliation | FY2024 | 305 | 1,634 |
| Depreciation, amortization, and other | FY2025 | 34,153 | 29,433 |
| Investment losses/(gains) reconciliation | FY2025 | 609 | 5,329 |

These changes offset within the operating cash reconciliation. Net operating, investing and financing cash flows are unchanged. The row labelled “Depreciation, amortization, and other” must not be treated as pure depreciation and amortization.

## Reporting Periods

Dashboard years are FY2024, FY2025 and FY2026, each ending June 30. Income and cash movements are duration facts. Balance sheet amounts are instant facts, with identical start/end dates. FY2023 closing assets and equity support the FY2024 average-balance calculations; FY2023 revenue supports FY2024 revenue growth. FY2023 is not presented as a complete selectable dashboard year.

Cash flow statement beginning/ending cash rows are instant amounts attached to their statement's fiscal-year column. Beginning cash is dated June 30 of the preceding year, while ending cash is dated June 30 of the stated fiscal year. Neither is used as a cash-flow movement.

## Financial Calculations

All financial arithmetic runs in the backend with Decimal precision. The frontend selects periods and formats results; it does not repeat financial formulas.

| Metric | Definition and formula | Unit |
| --- | --- | --- |
| Revenue growth | `(current revenue / prior fiscal-year revenue − 1) × 100` | Percent |
| Gross margin | `GAAP gross profit / revenue × 100` | Percent |
| Operating margin | `GAAP operating income / revenue × 100` | Percent |
| Net profit margin | `GAAP net income / revenue × 100` | Percent |
| ROA | `GAAP net income / ((opening total assets + closing total assets) / 2) × 100` | Percent |
| ROE | `GAAP net income / ((opening equity + closing equity) / 2) × 100` | Percent |
| Current ratio | `closing current assets / closing current liabilities` | Multiple |
| Debt-to-equity | `interest-bearing borrowings / closing stockholders' equity` | Multiple |
| Cash flow conversion | `operating cash flow / GAAP net income` | Multiple |
| CapEx intensity | `positive cash CapEx / revenue × 100` | Percent |
| Simplified FCF | `operating cash flow − positive cash CapEx` | USD millions |

ROA and ROE require a complete Microsoft fiscal year and opening/closing instant balances that exactly bound that period. Sums and ratios validate currency, units, period type and dates. Growth requires consecutive fiscal-year endpoints. Missing inputs or non-positive denominators produce unavailable results rather than zero. Growth from a non-positive prior value is not reported as a meaningful percentage.

Cash CapEx retains the cash flow statement's original negative amount and a normalized positive outflow magnitude. It is cash paid for additions to property and equipment, not all AI investment. Simplified FCF is not valuation FCFF or an AI-specific return measure.

### Interest-Bearing Borrowings

The debt measure uses borrowings at carrying value and excludes both operating and finance lease liabilities. FY2024/FY2025 include separately disclosed short-term debt plus current and non-current long-term debt. FY2026 uses the explicitly reported “Total debt” amount in Note 10, including current maturities. Borrowings are 51,630, 43,151 and 40,294 USD millions respectively.

FY2026 short-term debt is not separately disclosed in the supplied balance sheet and remains unavailable. No zero is imputed for that missing row. The debt calculation uses the explicit debt-note disclosure rather than total liabilities or an inferred short-term amount. This definition is visible in the API and Source Inspector.

## Earnings Quality and Non-GAAP Measures

Use Microsoft's FY2026 non-GAAP reconciliation, which excludes OpenAI investment effects, consistently for the FY2024–FY2026 comparison:

| Fiscal year | GAAP net income | Signed after-tax exclusion adjustment | Microsoft-adjusted net income |
| --- | ---: | ---: | ---: |
| FY2024 | 88,136 | 1,126 | 89,262 |
| FY2025 | 101,832 | 3,620 | 105,452 |
| FY2026 | 133,749 | (4,963) | 128,786 |

Signed adjustments add to GAAP net income. Positive values add back losses; negative values remove gains. Pre-tax adjustments are 1,482, 4,763 and (6,530) respectively. The amounts are company-reported non-GAAP disclosures, not platform estimates or independently fabricated adjustments.

FY2024's original adjusted net income of 88,136 used a different adjustment definition involving severance, hardware impairment and lease consolidation. It is retained as `adjusted_net_income_legacy` and exposed separately. It is not silently combined with the later OpenAI-exclusion basis.

## Operational Highlights and Research

Azure growth and commercial productivity cloud growth are taken from management's annual discussion. FY2024 refers to Office 365 Commercial; subsequent reports refer to Microsoft 365 Commercial cloud. Product definitions differ, and growth rates are never converted into unconfirmed absolute revenue.

Research conclusions remain explicitly pending. Phase 2 does not generate analyst conclusions, forecasts, trading signals or AI research answers.

## Presentation and Language

Displayed percentages use one decimal place, multiples use two decimal places, and monetary amounts retain million-dollar precision. APIs and CSV exports preserve unformatted calculation results, units, formulas and source references. Reported facts, company non-GAAP disclosures, operational disclosures and calculated metrics are labelled separately; mixed API bundles have mixed-unit/accounting metadata.

All project-authored data definitions, documentation, comments, API messages and research notes use English. Original source identifiers and quotations are retained when needed for auditability, with English explanations.
