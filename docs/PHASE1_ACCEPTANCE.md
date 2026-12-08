# Phase 1 Acceptance Report

Date: 2026-12-08 (Australia/Perth)
Project directory: `/Users/jennylee/Documents/GitHub/MSFT`

The implementation results below were recorded during Phase 1. The subsequent English documentation revision is described separately at the end of this report.

## Implemented Features

- Separate frontend and backend structure, dependency locks, environment variable examples, and startup/check commands.
- Next.js / TypeScript / Tailwind CSS, local shadcn/ui components, and ECharts; FastAPI / Pydantic / SQLAlchemy / SQLite.
- An eight-module sidebar, five Financials tabs, company header, annual period selector, and mobile navigation drawer.
- Shared placeholders for unimplemented pages, with no simulated financial results or controls without functionality.
- 45 company financial facts covering FY2024–FY2026 and six FY2026 segment facts, retaining sources, periods, units, versions, original values, and verification status.
- Income Statement with 13 line items, backend-calculated YoY changes and revenue shares, historical trends, profitability margins, source inspection, and CSV export.
- Missing data, loading, errors, connection retry, and 404 states.

## Backend Calculation and API Tests

Command: `make test`

Result: **46 passed, 0 warnings**.

Coverage includes revenue growth, profit margins, simplified FCF, missing and non-positive baselines, currency/unit/period mismatches, consecutive fiscal years, fiscal year parameter validation, three-year seed amounts, accounting identities, segment aggregation, source associations, original and normalized CapEx values, idempotent seed imports, and protection against silent overwrites.

## Frontend Type Checking

Command: `npm run typecheck`

Result: **Passed**, with no strict TypeScript errors.

## Production Build

Command: `npm run build`

Result: **Passed** using Next.js 16.5.1 / Webpack. The production service was started and checked with `npm start`.

The environment restricts temporary ports used by Turbopack, so the project explicitly uses Next.js's supported Webpack build path. This configuration resolved the initial build failure.

## HTTP Routes and API Proxy

- All 12 known page routes returned 200. The 11 unimplemented pages contained the shared placeholder explanation.
- Unknown pages returned 404.
- The Next.js `/api` proxy returned FY2026 Revenue of 331839 USD millions with official source verification status.
- The balance sheet API explicitly returned unavailable because its dataset was not ingested.

## Browser Interactions and Responsive Layout

- Selecting FY2025 updated the KPIs and statement: Revenue 281724, Operating income 128528, and Net income 101832.
- The revenue share control displayed backend results, including FY2025 Total revenue of 100.0% and Operating income of 45.6% of revenue.
- Source Inspector displayed formulas, input fact IDs, original amounts, reporting periods, section/row locators, disclosure versions, and annual report links.
- A CSV file was downloaded and read: 13 FY2025 rows with checked amounts, YoY values, source URLs, locators, and versions.
- Balance Sheet and AI Research displayed explicit placeholders for later phases.
- Desktop layout at 1440 × 1000 and mobile layout at 390 × 844 passed inspection. On mobile, document width equalled viewport width; horizontal table scrolling remained inside its own container.
- Mobile navigation opened, navigated, and closed correctly. Fiscal period context persisted between pages.
- Deliberately stopping FastAPI produced an unavailable state. After restarting it, Retry restored both financial data and fiscal period selection.
- No browser console errors or warnings were observed during normal development-page use. The production page also loaded financial data successfully.

Screenshots: [Desktop](screenshots/phase1-desktop.jpg), [Mobile](screenshots/phase1-mobile.jpg), [Production](screenshots/phase1-production.jpg).

## Not Implemented

Overview; complete Balance Sheet, Cash Flow, Financial Ratios, and Earnings Quality pages; business and industry research UI; DCF and scenario models; the Research Workspace; AI/RAG; quarterly data; and real-time market data. Financial content is not populated in unimplemented modules.

## Recommended Next Steps

For Phase 2, ingest balance sheet and cash flow data with versions and sources, then complete the financial analysis pages and Overview. Reuse the existing calculation services and source model.

All source code remains local. No Git commit, push, or deployment was performed during Phase 1. Test services were stopped after acceptance and can be restarted using the README.

## English Documentation Revision

The primary requirements, README, architecture, data policy, and this acceptance report now use English. The project-wide English development standard is recorded in the requirements, README, and root `AGENTS.md`. Code comments and developer-facing messages were checked for consistency.

The revision uses documentation checks for language, local links, preserved requirement structure, financial tables, formulas, API examples, and the unchanged seed checksum. The Phase 1 application test results above are historical implementation results; this documentation-only revision does not claim a new application test run.
