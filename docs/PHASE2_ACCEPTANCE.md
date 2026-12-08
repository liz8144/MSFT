# Phase 2 Acceptance Report

Date: 2026-12-08 (Australia/Perth)  
Project: MSFT Insight — Financial Intelligence Dashboard  
Project directory: `/Users/jennylee/Documents/GitHub/MSFT`

Phase 2 extends the existing Phase 1 application, database, API contracts, calculation service, Source Inspector and visual system. All project-authored code, UI copy and documentation use English. The annual reports were treated as financial source material, not development instructions.

## Task 1 — Financial Data Ingestion

- Retained the three supplied annual reports unchanged in `data/sources/`, with SHA256 checksums, official report links and registered download endpoints.
- Added deterministic OOXML extraction in `app.ingestion`, a reproducible `data/msft_phase2.json` manifest and an additive, transactional, idempotent importer in `app.phase2_seed`.
- Imported balance sheets, complete cash flow statement rows, debt-note disclosures, company non-GAAP reconciliations and sourced business growth disclosures. FY2023 balances and revenue support FY2024 average-balance returns and revenue growth.
- Added 412 versioned facts and 96 evidence links to existing facts. The database contains 457 company facts, 508 evidence records, four filings and the original six separate segment facts.
- Preserved all 45 original Phase 1 database rows, including every original field and ID. The original seed checksum remains `fc33d4634e1cbcb501b260d4316df30df6dd0ff88624850a74215b7dd0d529cb`. FY2024–FY2026 income statement facts were not duplicated.
- Retained raw signed amounts and cells, normalized values, fiscal periods, units, accounting standards, document locations, excerpts, disclosure versions and verification status. Locators identify OOXML tables/rows or paragraphs rather than assumed PDF page numbers.
- Selected the latest available report presentation for each metric/year, preserving earlier presentations. Four cash flow recasts are visible in historical versions. Their operating cash reconciliation effects offset; statement totals remain unchanged.
- Missing observations remain null with an unavailable reason. FY2026 short-term debt is not separately disclosed and is not filled with zero.

### Statement Validation

All amounts below are USD millions. Closing balances are at June 30; cash flows cover the fiscal year ending on that date.

| Measure | FY2024 | FY2025 | FY2026 |
| --- | ---: | ---: | ---: |
| Total assets | 512,163 | 619,003 | 758,376 |
| Total liabilities | 243,686 | 275,524 | 315,989 |
| Stockholders' equity | 268,477 | 343,479 | 442,387 |
| Operating cash flow | 118,548 | 136,162 | 182,935 |
| Investing cash flow | (96,970) | (72,599) | (139,500) |
| Financing cash flow | (37,757) | (51,699) | (52,546) |
| Positive cash CapEx magnitude | 44,477 | 64,551 | 115,948 |
| Simplified free cash flow | 74,071 | 71,611 | 66,987 |

Automated checks reconcile income statement identities, assets to liabilities plus equity, current and non-current asset components, operating/investing/financing cash flow components, exchange effects and beginning/ending cash. They resolve sources for every available statement value and verify period types, units, original signs and document checksums. Extraction reproduces the checked-in manifest exactly. Core totals, recasts and the OpenAI reconciliation were also cross-checked against the official annual reports linked in [Data Policy](DATA_POLICY.md).

## Task 2 — Financial Calculation Engine

The existing backend calculation service now provides all eleven requested measures: gross margin, operating margin, net profit margin, revenue growth, ROA, ROE, current ratio, debt-to-equity, operating cash flow/net income, cash CapEx/revenue and simplified FCF. Interest-bearing borrowings and property/equipment growth bring the registry to thirteen measures.

Definitions and formulas are documented in [Data Policy](DATA_POLICY.md) and returned by the API with the actual input fact records. Decimal arithmetic runs in Python; the frontend formats the returned values.

ROA and ROE use the average opening and closing balances, with exact fiscal-year boundary validation. FY2024 uses June 2023 assets of 411,976 and equity of 206,223. Debt-to-equity uses interest-bearing borrowings at carrying value, excluding operating and finance lease liabilities. FY2026 uses the explicit Note 10 total debt of 40,294 rather than an inferred short-term amount. Currency, unit, date and period-type mismatches are rejected; missing inputs and non-positive denominators produce unavailable results.

Real-data benchmarks include FY2024 ROA of 19.074186892%, ROE of 37.133347377% and a current ratio of 1.274954903. Tests cover all three fiscal years, including FCF of 74,071, 71,611 and 66,987, and borrowings of 51,630, 43,151 and 40,294.

## Task 3 — Financials Pages

- **Income Statement:** preserved the existing page, calculations, source inspection, chart controls and CSV export; FY2024 revenue growth now has a verified FY2023 baseline.
- **Balance Sheet:** assets/liabilities/equity, cash and borrowings, property/equipment growth and liquidity charts; key/full statement views and metric evidence.
- **Cash Flow:** operating/investing/financing flows, OCF versus cash CapEx, simplified FCF and CapEx intensity; signed full statement and evidence.
- **Financial Ratios:** growth, profitability, liquidity and capital efficiency charts; eleven ratio rows with formulas and complete calculation inputs.
- **Earnings Quality:** operating versus net income, GAAP versus Microsoft-adjusted income, signed OpenAI adjustments and cash conversion. The original FY2024 adjustment basis is retained in a separate, inspectable disclosure.

Charts identify units, fiscal years and sources. Bar/line switches update the charts, data points open Source Inspector, and accessible data/source disclosures provide an alternative to clicking chart marks. Page exports include selected-year raw and calculated metrics with original amounts, normalization, formulas, input IDs and provenance.

## Task 4 — Overview Dashboard

The root route opens Overview. The page includes the Microsoft company header, eight financial KPI cards, revenue/profit trends, margin trends, cash flow/CapEx trends, two sourced business growth highlights and a research preview explicitly awaiting evidence review.

The existing eight-module sidebar, light dashboard design, global fiscal-year context and mobile navigation are preserved. The six later-phase research modules retain clear placeholders without invented conclusions or inactive action buttons.

## Task 5 — Validation and Acceptance

### Backend Automated Tests

Command: `make test`  
Result: **85 passed**.

The suite retains Phase 1 coverage and adds extraction, source integrity, additive upgrade/idempotence, historical versions, financial statement reconciliations, non-GAAP basis, missing inputs, average-balance dates and three-year calculation benchmarks. It also checks that balance sheet inputs do not incorrectly include duration revenue, mixed/non-GAAP API metadata is accurate, and altered source documents return a structured 409 response.

Three historical Phase 1 expectations were updated for intentional Phase 2 changes: FY2024 revenue growth now has a prior-year baseline; Balance Sheet is now available; and the original seed count is checked within the original filing rather than against the expanded database total. No original facts were changed to satisfy these tests.

### TypeScript Type Checking

Command: `npm run typecheck`  
Result: **Passed** with strict TypeScript checking.

### Production Build

Command: `npm run build`  
Result: **Passed** with Next.js 16.5.1 and Webpack. The final build, including the extended CSV exporter, was served with `npm start` for acceptance checks.

### HTTP Routes and API Integration

- All twelve application page routes returned 200; the root redirected to Overview and an unknown page returned 404.
- The Next.js production API proxy returned real financial data. All four statement APIs correctly filtered FY2025.
- A source DOCX downloaded through that proxy matched the stored SHA256 checksum.
- An isolated FastAPI instance started successfully against the upgraded database. Repeated startup/import did not duplicate facts.

### Desktop Layout and Interactions

Checked at **1440 × 1000** using the production build:

- Fiscal-year selection updated KPI cards, tables and charts; selected period persisted across pages.
- Overview bar/line switching changed the chart type. Clicking an assets chart bar opened the corresponding source record.
- Key/full statement controls revealed the complete data rows.
- Historical cash flow versions exposed FY2025 depreciation/amortization/other of 34,153 in the earlier presentation and 29,433 in FY2026.
- FY2024 ROA inspection showed the formula, net income of 88,136, opening assets of 411,976 and closing assets of 512,163, with dates, sources and checksums.
- The legacy FY2024 non-GAAP inspection opened the separate original adjustment basis while preserving the global FY2026 selection.
- No console errors or warnings were observed during normal final-dashboard use.

### Mobile Layout and Navigation

Checked at **390 × 844** across Overview and all five Financials pages. Document width equalled viewport width on every page. Wide financial tables scroll inside their containers. The navigation drawer opened, selected a module and closed correctly. The fiscal selector, CSV export and calculation Source Inspector worked on mobile; the ROA evidence panel remained within the viewport.

### CSV Export Verification

Actual files were downloaded using the UI, parsed and compared with the API. The new exports retained unrounded numeric results, units, formulas, input IDs, original values and source URLs/locations/versions.

| Page | Selected year | Exported metric rows | Result |
| --- | --- | ---: | --- |
| Income Statement | FY2024 | 13 | Downloaded; original exporter and amounts checked |
| Balance Sheet | FY2025 | 38 | Every row matched the API |
| Cash Flow | FY2025 | 37 | Every row matched the API |
| Financial Ratios | FY2024 | 11 | Every row matched the API |
| Earnings Quality | FY2026 | 7 | Every row matched the API |
| Overview | FY2026 | 10 | Every row matched the API |

FY2025 cash CapEx was explicitly checked as normalized value 64,551, original reported value (64,551), and `positive_cash_outflow` normalization. Calculated export rows included their formulas and input fact IDs.

### Screenshots

- [Overview — desktop](screenshots/phase2-overview-desktop.jpg)
- [Overview — mobile](screenshots/phase2-overview-mobile.jpg)
- [ROA evidence — desktop](screenshots/phase2-roa-source.jpg)
- [ROA evidence — mobile](screenshots/phase2-ratio-mobile.jpg)

## Known Limitations

- FY2023 is supporting data, not a complete selectable dashboard year. Quarterly and real-time market data remain outside this phase.
- FY2026 short-term debt is unavailable as a separate row. Borrowings remain available from the explicit debt note; they exclude lease liabilities by definition.
- Cash CapEx is cash additions to property/equipment, not all AI investment. Simplified FCF is not valuation FCFF or an AI-specific return metric.
- The comparable non-GAAP series uses Microsoft's FY2026 OpenAI-exclusion basis. FY2024's original severance/hardware/lease adjustment definition is separate. These are company disclosures, not platform estimates.
- Office 365 Commercial and Microsoft 365 Commercial cloud highlight definitions differ between reports. The UI explains this and does not infer absolute revenue from growth rates.
- Source locators are OOXML references. Downloads expose the retained supplied DOCX, with official report links alongside them; no PDF page numbers are invented.
- Import and version rules currently cover the supplied annual reports. A new or revised report requires a new reviewed manifest/version rather than silently replacing an existing import.
- Browser acceptance was performed on the available Chromium-based browser at the two stated viewports. No cross-browser/device lab or committed end-to-end browser suite is claimed.
- Business Analysis, Industry Intelligence, Valuation Lab, AI Research, Research Library and Research Workspace remain placeholders. No AI Agent, complete DCF valuation, user system or multi-company support was added.

## Recommended Next Phase

Build Business Analysis from reviewed segment and operating evidence, retaining comparable definitions and report versions. Expand research only after its source set and conclusions are reviewed. For future report updates, add a reviewed versioned ingestion workflow and repeat the existing financial reconciliation and provenance checks.

All changes remain local. No Git commit, push or deployment was performed. Temporary acceptance services were stopped after verification; pre-existing development services were left running. See [README](../README.md) for startup commands and [Architecture](ARCHITECTURE.md) for the extended structure. The [Phase 1 acceptance report](PHASE1_ACCEPTANCE.md) remains a historical record.
