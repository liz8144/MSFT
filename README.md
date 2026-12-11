# MSFT Insight

A financial research website dedicated to Microsoft. The current implementation covers **Phase 1 — Project Foundation**, **Phase 2 — Financial Intelligence Dashboard**, and **Phase 3 — Business Analysis & Growth Drivers**, based on the [primary product requirements](docs/PRODUCT_REQUIREMENTS.md). Phase 3 adds Business Analysis only.

## Development Language

Use **English throughout the product and development workflow**: documentation, code identifiers, comments, docstrings, UI copy, API messages, test names and descriptions, configuration guidance, and research notes. Keep authoritative source identifiers, original quotations, and historical provenance locators intact when needed for traceability, with explanations in English. See [project instructions](AGENTS.md).

## Local Setup

Requirements: Node.js ≥ 20.9, npm, Python ≥ 3.11, and `make` on macOS/Linux.

```bash
cd /Users/jennylee/Documents/GitHub/MSFT
make setup
```

Run the following commands in two separate terminals:

```bash
make dev-api
```

```bash
make dev-web
```

Open [Overview](http://127.0.0.1:3000/overview) or the [Income Statement](http://127.0.0.1:3000/financials/income-statement). Interactive API documentation is available at [FastAPI OpenAPI](http://127.0.0.1:8000/docs).

Open [Business Analysis](http://127.0.0.1:3000/business-analysis) for Segment Performance, Revenue Drivers, Business Efficiency and Segment Research.

The backend creates `data/msft.db` and imports seed data idempotently on its first startup. The database file is excluded from Git. The frontend accesses FastAPI through the Next.js server proxy at `/api/*`, without requiring cross-origin access. The default API address is `http://127.0.0.1:8000`. To change it, copy `apps/web/.env.example` to `apps/web/.env.local`, update the value, and restart the frontend. Export `DATABASE_URL` in the shell to configure the backend database; the backend does not load `.env` automatically.

## Implemented Features

- The existing eight-module shell, company header, fiscal period selector, English UI, and desktop/mobile design.
- Overview with eight financial KPI cards, revenue/profit and margin charts, cash flow/CapEx trends, sourced business growth highlights and a clearly pending research preview.
- Income Statement, Balance Sheet, Cash Flow, Financial Ratios and Earnings Quality, including financial tables, chart type switches, data-point source inspection and CSV exports.
- Thirteen backend-calculated metrics, including all eleven requested Phase 2 measures, with formulas, units, accounting definitions and complete input sources.
- SQLite with 457 company facts, including historical disclosure versions and FY2023 supporting data, while retaining all 45 Phase 1 facts and six separate segment facts.
- Source Inspector with raw amounts, original Word table/row or paragraph locators, report versions, historical recasts, document checksums, source excerpts and DOCX downloads.
- Explicit loading, retry, missing-value, unknown-route and later-phase placeholder states.
- Business Analysis with three comparable segments, four reported measures, thirteen backend-calculated measures per segment, revenue composition/growth/margin/contribution/cost charts, segment filtering and evidence-preserving CSV export.
- Eight reported product growth drivers. Exact revenue is supplied only for matching LinkedIn and Xbox/Gaming disclosures; other product scopes explicitly remain unavailable as exact amounts.
- Segment history and MD&A evidence, distinguishing Reported Fact, Management Explanation and unreviewed Analyst Interpretation. No formal analyst conclusions are published.

## Data and Reproducibility

The supplied annual reports are retained under `data/sources/`. The original Phase 1 seed, `data/msft_annual.json`, is unchanged. `data/msft_phase2.json` adds 412 versioned facts and 96 evidence links without reimporting the FY2024–FY2026 income statement.

```bash
make extract   # Reproduce the Phase 2 manifest from the retained DOCX files
make seed      # Idempotently import all implemented phases
make extract-business  # Reproduce the Phase 3 segment and MD&A manifest
```

The latest available annual report presentation is selected for each metric and fiscal year, with prior versions preserved. FY2023 opening balances support FY2024 ROA/ROE, and FY2023 revenue supports FY2024 revenue growth. Missing inputs are unavailable, never zero-filled.

Cash CapEx is a normalized positive cash outflow, not total AI investment. ROA/ROE use average balances. Borrowings exclude lease liabilities; FY2026 uses the explicit debt-note total while the absent short-term debt row stays unavailable. Earnings Quality uses Microsoft's FY2026 OpenAI-exclusion reconciliation consistently and retains FY2024's original adjustment basis separately.

See [Data Policy](docs/DATA_POLICY.md) for formulas, source versions and limitations. Source statements and underlying records are checked by the automated tests.

The separate `data/msft_phase3.json` manifest contains 84 versioned segment observations and 116 business disclosures, including 76 attributed management passages and 40 numeric product disclosures. Six existing FY2026 segment facts are reused. Segment comparisons use the FY2025 composition, with FY2024 recast values and FY2023 recast growth baselines; original FY2024 figures remain in a separate archive. No Phase 1/2 seed, source document, financial fact or historical evidence is overwritten.

## Directory Structure

```text
apps/
  web/
    src/app/                     # Routes and global styles
    src/components/ui/           # Local shadcn/ui component source
    src/components/layout/       # Navigation, company header, period context
    src/components/financials/   # Statements, ECharts, Source Inspector
    src/components/business/     # Segment analysis and research evidence
    src/lib/                     # API client, types, display formatting
  api/
    app/models.py                # SQLAlchemy persistence models
    app/schemas.py               # Pydantic response contracts
    app/seed.py                  # Original immutable seed import
    app/ingestion.py             # Deterministic DOCX extraction
    app/phase2_seed.py           # Additive versioned import
    app/business_ingestion.py    # Comparable segments, original versions and MD&A extraction
    app/phase3_seed.py           # Additive segment and business evidence import
    app/routers/                 # HTTP parameter validation and responses
    app/services/                # Financial calculations and data assembly
    tests/                       # Financial and API regression tests
data/                            # Versioned seeds and retained source reports; SQLite is ignored
docs/                            # Requirements, architecture, data policy, acceptance
```

## Checks and Build

```bash
make test
make typecheck
make build
```

Frontend dependencies are locked in `package-lock.json`; Python development dependencies are locked in `apps/api/requirements-dev.lock`. Direct Python dependencies are declared in `pyproject.toml`. The project uses Webpack to support development environments that restrict Turbopack's temporary process ports. For production, run `make build` before `npm start`, and run FastAPI separately.

## API

| Endpoint | Coverage |
| --- | --- |
| `GET /api/health` | Service health and phase |
| `GET /api/company` | Company, available years and data cutoff |
| `GET /api/overview` | Statements, calculations and sourced operational highlights |
| `GET /api/financials/income-statement` | Income statement and backend YoY/revenue shares |
| `GET /api/financials/balance-sheet` | June 30 balance sheets |
| `GET /api/financials/cash-flow` | Signed cash flow statements |
| `GET /api/financials/ratios` | Calculations with formulas and input facts |
| `GET /api/financials/earnings-quality` | GAAP, Microsoft non-GAAP and OpenAI adjustments |
| `GET /api/metrics/{id}` | Reported or calculated metric details |
| `GET /api/metrics/{id}/sources` | Source records or calculation inputs |
| `GET /api/filings/{id}/document` | Registered source DOCX download with checksum verification |
| `GET /api/business-analysis` | Comparable segment metrics, drivers, archives and MD&A evidence |
| `GET /api/business-analysis/segments/{key}` | A disclosed segment and its research evidence |
| `GET /api/business-analysis/drivers` | Reported growth and matching exact product revenue |

Existing metric/source endpoints also support `segment.{key}.{measure}`, `segment.{key}.original.{measure}`, and `driver.{key}.{growth_rate|absolute_amount}`. Every calculation returns a formula, original inputs and source types; amount changes, percentages and percentage-point contributions remain distinct.

Financial and metric endpoints support `?fiscal_year=2026`. Omitting the parameter returns all available fiscal years. Unavailable fiscal years return a structured 422 response; unknown metrics return 404. Quarterly data is not yet integrated.

## Planned Work

Industry Intelligence, Valuation Lab, AI Research, Research Library and Research Workspace remain placeholders. Phase 3 does not publish unreviewed research conclusions or add an AI Agent, complete DCF model, user system or multi-company support.

See the historical [Phase 1 acceptance report](docs/PHASE1_ACCEPTANCE.md) and the [Phase 2 acceptance report](docs/PHASE2_ACCEPTANCE.md) for delivered features, validation and next steps.

See [Phase 3 acceptance](docs/PHASE3_ACCEPTANCE.md) for segment reconciliation, version handling, automated checks, production build and desktop/mobile verification.
