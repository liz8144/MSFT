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

## Phase 3 — Segment and Growth Driver Policy

### Classification and Historical Versions

Microsoft changed its segment composition beginning in FY2025, bringing the commercial Microsoft 365 components together in Productivity and Business Processes. Comparable charts use this composition for all FY2024–FY2026 values. FY2024 comes from the FY2026 comparative table, while FY2023 recast data in the FY2025 report provides the matching FY2024 growth baseline. Source checks were performed on 2026-12-11.

The original FY2024 composition remains in a separate archive. For example, original FY2024 Productivity and Business Processes revenue of 77,728 differs from recast revenue of 106,820 USD millions. The change reflects classification, not extra consolidated revenue. Original FY2024 segment cost of revenue and operating expenses are not separately disclosed as absolute amounts and remain unavailable; rounded MD&A changes are not used to reconstruct them.

The Phase 3 manifest preserves 84 segment observations and both MD&A/Note 18 corroborating locations, twelve original-basis unavailable observations and twelve historical revenue/operating-income reconciliation groups. The database reuses all six original FY2026 segment facts and adds 78 historical/cost/expense records, giving 84 segment facts and 144 segment evidence records. Original records, prior seeds and source documents remain unchanged.

Revenue, cost of revenue, operating expenses and operating income follow Microsoft's segment allocation policies. They are labelled `SEGMENT_DISCLOSURE`, rather than automatically labelled as standalone GAAP accounts. For each disclosed period/basis, revenue and operating income sum to consolidated totals; where all costs are disclosed, revenue minus cost of revenue minus operating expenses equals operating income.

### Segment Formulas

All formulas execute in the backend using Decimal inputs, compatible monetary units, matching dates and a single segment composition. Missing same-basis inputs do not fall back to another composition.

| Metric | Formula | Unit |
| --- | --- | --- |
| Operating margin | `segment operating income / segment revenue × 100` | Percent |
| Gross profit | `segment revenue − segment cost of revenue` | USD millions |
| Gross margin | `(segment revenue − segment cost of revenue) / segment revenue × 100` | Percent |
| Operating expense ratio | `segment operating expenses / segment revenue × 100` | Percent |
| Revenue / cost / expense / operating income growth | `(current amount / same-basis prior amount − 1) × 100` | Percent |
| Revenue less cost growth | `revenue growth − cost of revenue growth` | Percentage points |
| Revenue share | `segment revenue / consolidated revenue × 100` | Percent |
| Revenue growth amount | `current segment revenue − same-basis prior segment revenue` | USD millions |
| Contribution to revenue growth | `segment revenue change / prior consolidated revenue × 100` | Percentage points |
| Share of revenue increase | `segment revenue change / consolidated revenue change × 100` | Percent |

The three percentage-point contributions sum to consolidated revenue growth; shares of the increase sum to 100%. Negative contributions are retained. Non-positive denominators and missing or incompatible inputs produce unavailable results. Shares are calculated only when the consolidated revenue increase is positive. No amount is inferred from a growth percentage.

### Product Scope and Absolute Amounts

Eight nominal annual growth disclosures are retained: Azure and other cloud services, commercial productivity cloud, LinkedIn, Dynamics 365, Xbox/Gaming, Xbox content/services, Xbox hardware and search advertising excluding traffic acquisition costs. These are rounded company-reported rates, not analyst-calculated organic or constant-currency growth.

Exact product revenue is shown only for matching LinkedIn and Xbox/Gaming disclosures from Note 18. Broad Server products and cloud services revenue is not substituted for Azure; Microsoft 365 Commercial products/cloud services revenue is not substituted for Microsoft 365 Commercial cloud; Dynamics products/cloud services is not substituted for Dynamics 365; and total Xbox revenue is not substituted for content-only or hardware-only revenue. Exact amounts for those narrower scopes remain unavailable. Shareholder-letter revenue thresholds are not converted into exact values.

FY2024 Office 365 Commercial and later Microsoft 365 Commercial cloud have different scopes and are explicitly labelled. Gaming becomes XBOX in FY2026. Product growth includes acquisition and other effects described by management; it is not an organic growth series. The original passages and year-specific definitions remain inspectable.

### Research Evidence and Review Status

The manifest contains 116 business disclosures: 24 annual product growth observations, 16 product revenue observations including historical versions/supporting FY2023 amounts, and 76 management passages including the composition explanation. The categories are:

- **Reported Fact:** a directly disclosed numeric observation, with unit, fiscal year, source and scope.
- **Management Explanation:** attributed MD&A text associated with relevant measures, with the original passage and location. Attribution does not establish an independently verified causal conclusion.
- **Analyst Interpretation:** a researcher's inference. No researcher-reviewed interpretation is published in Phase 3. Unreviewed interpretations are excluded from public analysis responses.

Deterministic calculated metrics are labelled as calculations from reported facts. They are not presented as analyst interpretations. FY2024 original-composition commentary is labelled as historical context; the FY2025 recast explanation is linked alongside comparable FY2024 metrics, so old-scope management explanations are not silently applied to recast movements.

The Source Inspector shows supporting MD&A separately from numeric input facts, including document checksums and download links. Business CSV exports preserve classification basis, source fact types and linked management evidence IDs in addition to raw amounts, units, formulas and original provenance.

## Presentation and Language Standards

Displayed percentages use one decimal place, multiples use two decimal places, and monetary amounts retain million-dollar precision. APIs and CSV exports preserve unformatted calculation results, units, formulas and source references. Reported facts, company non-GAAP disclosures, operational disclosures and calculated metrics are labelled separately; mixed API bundles have mixed-unit/accounting metadata.

All project-authored data definitions, documentation, comments, API messages and research notes use English. Original source identifiers and quotations are retained when needed for auditability, with English explanations.
