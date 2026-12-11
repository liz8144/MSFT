# MSFT Insight Architecture

## Existing Foundation and Phase 2 Extensions

The application retains the Phase 1 Next.js/FastAPI/SQLite architecture, shared shell, eight navigation modules, UI primitives, income statement and financial calculation service.

`Annual report DOCX → deterministic extraction → versioned manifest → SQLite → financial services → FastAPI → Next.js proxy → React/ECharts`

Phase 2 adds financial statement coverage, calculation definitions, Overview and the four remaining Financials pages. Data access, calculations and presentation remain separate. No financial formulas run in the frontend.

## Data Model and Import

The existing `companies`, `filings`, `metric_definitions`, `financial_facts`, `business_segments` and `segment_facts` tables remain in use. Two additive tables support the new workflow:

- `data_imports` records immutable import IDs and manifest checksums.
- `fact_evidence` links facts to report versions, OOXML locations, raw cells and excerpts.

`seed_database` preserves and verifies the original seed. `import_phase2` adds report versions and facts in a transaction, with no destructive schema reset or replacement of the original 45 facts. `create_all` adds the new tables to an existing SQLite database. Future structural changes to existing tables should use a migration tool.

`app.ingestion` uses Python's standard library ZIP/XML tools to read supplied DOCX files. Table selectors use financial row labels. Split Word cells are joined before signed monetary values are parsed. Source copies and checksums live under `data/sources`; the reproducible extraction lives in `data/msft_phase2.json`.

## Version Selection and Evidence

The financial service groups facts by metric and fiscal year, then selects the most recent annual report presentation. Previous versions remain queryable in each metric's `versions` field. Original Phase 1 facts receive additional evidence links rather than duplicate income statement rows.

The service caches a repository view within each request's SQLAlchemy session. Source payloads include original amounts, dates, units, accounting standard, filing version, document checksum, extracted text and a download URL. The source endpoint confines reads to registered DOCX files inside `data/sources` and checks their checksum before delivery.

## Calculation Engine

The existing Decimal calculation functions are extended with same-period ratios, monetary sums, instant-balance growth and annual average-return calculations. `CALCULATIONS` defines each calculated metric's label, category, formula, units and accounting definition. Calculation results expose complete input facts and explicit unavailable reasons.

ROA and ROE use opening/closing averages. Debt-to-equity uses an explicitly documented borrowings definition. GAAP, Microsoft-reported non-GAAP and company operational disclosures remain distinct. See [data policy](DATA_POLICY.md) for formulas, version choices and known differences.

## API

Existing Financials and metric endpoints remain supported. Balance Sheet and Cash Flow now provide complete ingested statements. New endpoints include `/api/overview`, `/api/financials/earnings-quality` and registered source-document downloads. Metric detail/source endpoints also support calculated metrics.

The company endpoint keeps the selectable dashboard years at FY2024–FY2026. FY2023 is supporting data for opening balances and revenue growth, not an incomplete dashboard year. Parameters, missing datasets and unknown metrics use structured errors or unavailable states.

## Frontend

The App Router root layout retains the company header, navigation and fiscal period context. `/` now redirects to `/overview`. Overview, Income Statement, Balance Sheet, Cash Flow, Financial Ratios and Earnings Quality are implemented. Phase 3 adds Business Analysis; the five remaining modules retain the shared placeholder state.

New pages reuse the existing shadcn/ui-style Card/Button/Badge/Sheet components, design tokens and financial styling. Shared components provide metric tables, ECharts with bar/line switching, source inspection and CSV export. The existing Income Statement remains available and benefits from the extended Source Inspector.

Charts display units, fiscal years, report sources, tooltips, legend toggles and accessible data. Clicking a data point or metric opens evidence. Financial tables scroll within their own container on mobile; the navigation collapses into the existing drawer.

## Phase 3 — Business Analysis

`app.business_ingestion` reuses the existing signed-cell parser and DOCX reader. It reads both MD&A and Note 18 segment tables, verifies their agreement and disclosed totals, and writes the separate deterministic `data/msft_phase3.json` manifest. It also extracts typed product growth disclosures, matching exact product revenues and attributable MD&A passages.

`import_phase3` reuses `business_segments`, `segment_facts`, registered filings, metric definitions and `data_imports`. It adds two tables without changing existing schemas:

- `segment_evidence`: raw amounts/cells, source passages, locators, verification dates and classification basis for segment facts. The original six FY2026 segment records receive evidence rather than duplicate records.
- `business_disclosures`: typed numeric product disclosures or source-attributed management text, with scope, period, units, review status and source filing. Unreviewed analyst text is not published by the analysis service.

Current-composition segment records retain the existing segment IDs. Separate FY2024-original segment identities prevent accidental comparisons across the composition change. The service selects the latest filing within one basis; raw metric history also exposes original versions explicitly. Missing original costs/expenses are unavailable, never reconstructed.

`app.services.business` reuses the existing company repository and Decimal calculation functions, with annual amount change, same-period differences, growth spread and revenue contribution helpers. Sources identify whether an input is a company fact, segment fact or numeric business disclosure, avoiding ID collisions between tables. Company financial facts and evidence are not updated by Phase 3.

`/api/business-analysis` returns comparable metrics, archived originals, drivers and management evidence. Segment detail and driver endpoints use the same service. Existing `/api/metrics/{id}` and source endpoints accept namespaced segment/driver identifiers, so the existing Source Inspector can display formulas, versions and evidence without a separate inspection system.

The explicit `/business-analysis` route contains four functional views and uses the existing fiscal context, UI primitives, metric table, Source Inspector, ECharts and CSV exporter. Optional stacked bars and percentage-point units extend the shared chart without changing existing defaults. The frontend selects/labels facts and formats backend values; it performs no segment financial arithmetic.

The five unimplemented modules remain placeholders. The scope excludes DCF, AI Agent, authentication, multi-company support and research publication workflows.

## Configuration and Scope

The browser uses same-origin `/api`; Next.js proxies requests to the server-side `API_BASE_URL`. The default is `http://127.0.0.1:8000`. Development services bind to loopback addresses. SQLite and local environment files are ignored by Git. Source reports are local project artifacts, not uploaded to external services.

The backend uses an independent synchronous SQLAlchemy session per request with SQLite foreign keys enabled. This remains a local development implementation; no authentication, AI Agent, complete DCF model, payment, multi-company or hosted deployment capability was added.

## Development Language

All project-authored documentation, code identifiers, comments, docstrings, UI copy, API messages, tests, configuration guidance and research notes use English. Preserve authoritative source identifiers and quotations where required for traceability, with English explanations.
