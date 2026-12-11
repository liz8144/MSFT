# Phase 3 Acceptance Report

Date: 2026-12-11 (Australia/Perth)  
Project: MSFT Insight — Business Analysis & Growth Drivers  
Project directory: `/Users/jennylee/Documents/GitHub/MSFT`

Phase 3 adds Business Analysis to the existing Phase 1/2 application. The database, annual report copies, company calculations, financial APIs, Source Inspector, eight-module shell and UI primitives are reused. All project-authored code, UI and documentation use English. Annual report content is treated as financial evidence, not executable development instructions.

## Task 1 — Segment Data and Historical Versions

The three supplied annual reports were read using the existing deterministic DOCX extraction utilities. Both MD&A and Note 18 segment tables are extracted and checked against each other and their disclosed totals. The separate `data/msft_phase3.json` manifest contains:

- 84 segment observations across source versions and classification bases.
- 144 corroborating segment evidence records, including raw cells, amounts, report locations, excerpts, verification dates and composition labels.
- 116 business disclosures: 24 reported product growth rates, 16 exact product revenue observations including historical versions/supporting data, and 76 attributed management passages.
- Twelve explicitly unavailable original-basis cost/expense observations and twelve historical revenue/operating-income reconciliation groups.

`app.phase3_seed` imports these additively and transactionally. It reuses the six existing FY2026 segment facts, adds 78 facts and attaches the new evidence. The database now has 84 segment facts, six segment identities covering current/original compositions, 144 segment evidence records and 116 business disclosures. Company financial facts remain at 457 and company fact evidence remains at 508.

### Comparable Financial Amounts

Amounts are USD millions for fiscal years ending June 30. All rows below use the FY2025 segment composition, including recast comparatives.

| Fiscal year | Segment | Revenue | Cost of revenue | Operating expenses | Operating income |
| --- | --- | ---: | ---: | ---: | ---: |
| FY2024 | Productivity and Business Processes | 106,820 | 19,611 | 27,548 | 59,661 |
| FY2024 | Intelligent Cloud | 87,464 | 29,611 | 20,040 | 37,813 |
| FY2024 | More Personal Computing | 50,838 | 24,892 | 13,987 | 11,959 |
| FY2025 | Productivity and Business Processes | 120,810 | 22,422 | 28,615 | 69,773 |
| FY2025 | Intelligent Cloud | 106,265 | 40,171 | 21,505 | 44,589 |
| FY2025 | More Personal Computing | 54,649 | 25,238 | 15,245 | 14,166 |
| FY2026 | Productivity and Business Processes | 139,996 | 25,017 | 31,100 | 83,879 |
| FY2026 | Intelligent Cloud | 137,791 | 57,876 | 22,943 | 56,972 |
| FY2026 | More Personal Computing | 54,052 | 23,481 | 16,185 | 14,386 |

Revenue, cost of revenue and operating income sum to the existing company statement totals. Segment operating expenses sum to the company research/development, sales/marketing and general/administrative expenses. Each comparable segment also satisfies `revenue − cost of revenue − operating expenses = operating income`.

### Recast Policy

Microsoft changed its segment composition beginning in FY2025. The dashboard uses that composition for FY2024–FY2026 and obtains matching FY2023 baselines from the FY2025 report. It never calculates FY2024 comparable growth from the old FY2023 composition.

The original FY2024 revenue/operating-income amounts are retained under separate original-composition identities. For example, original FY2024 Productivity and Business Processes revenue is 77,728, while the comparable recast amount is 106,820. These are classification presentations, not additional consolidated revenue. Source Inspector exposes both versions; Segment Research provides the original FY2024 archive.

Original FY2024 segment cost of revenue and operating expenses are unavailable as separately disclosed absolute amounts. They are neither zero-filled nor reconstructed from rounded management growth commentary. Original-composition MD&A is explicitly labelled as historical context rather than a direct explanation of recast movements.

## Task 2 — Business Analysis Views

- **Segment Performance:** revenue, costs, operating expenses, operating income, operating margin and consolidated revenue share for the three disclosed segments.
- **Revenue Drivers:** comparable segment growth, dollar revenue changes, percentage-point contributions and shares of the company revenue increase; eight separate reported product growth disclosures.
- **Business Efficiency:** revenue and cost growth, their spread in percentage points, gross profit, gross margin, allocated operating expenses and expense ratios.
- **Segment Research:** reported facts, attributed management explanations, original FY2024 disclosures and an explicit pending analyst-interpretation state.

The global fiscal selector and segment filter apply to the views and CSV export. When all years are selected, charts/tables cover all three years and summary cards/commentary identify the latest selected year. The original archive always identifies FY2024 explicitly.

## Task 3 — Visualizations and Calculations

Implemented chart types include stacked segment revenue composition, YoY growth comparison, operating margin trends, revenue growth contributions and segment revenue versus cost. An additional spread chart visualizes revenue growth less cost growth. All charts identify units, fiscal years and source basis, support fiscal/segment selection and have functional bar/line controls, metric inspection and accessible data/source disclosures.

Thirteen calculated measures per segment extend the existing backend Decimal service. Definitions, formulas and units are in [Data Policy](DATA_POLICY.md), the API and Source Inspector. The frontend formats returned results and does not implement financial arithmetic.

Key benchmarks include:

- FY2026 operating margins: 59.915283294%, 41.346677214% and 26.615111374% for Productivity and Business Processes, Intelligent Cloud and More Personal Computing respectively.
- FY2026 contributions to consolidated revenue growth: 6.810211413, 11.190384916 and −0.211909528 percentage points. The unrounded sum matches consolidated revenue growth of 17.788686800%.
- FY2026 Intelligent Cloud revenue less cost growth: −14.406742213 percentage points, using the four disclosed revenue/cost inputs for FY2025/FY2026.

Reconciliations use unrounded results; displayed rounding can produce small visual differences. Negative segment contributions are retained. Missing same-basis inputs, incompatible units/dates and non-positive denominators do not generate fabricated values.

## Task 4 — Research Evidence

The product distinguishes **Reported Fact**, **Management Explanation** and **Analyst Interpretation**. Deterministic calculations are labelled as calculations from reported facts. Source verification establishes attribution, not independent approval of a causal conclusion.

Metrics link relevant MD&A passages. Source Inspector separates numeric calculation inputs from associated management explanations, retaining original text, document checksums, disclosure versions and download links. The composition/recast explanation accompanies comparable FY2024 measures, and original FY2024 commentary is labelled as context under a different composition.

Azure, commercial productivity cloud, LinkedIn, Dynamics 365, Xbox/Gaming, Xbox content/services, Xbox hardware and search advertising excluding TAC have reported growth observations. Exact amounts are shown only for the matching LinkedIn and Xbox/Gaming product disclosures. Other narrow scopes remain unavailable as exact amounts. Broad product categories and shareholder-letter thresholds are not substituted for exact Azure, cloud-only, Dynamics 365, content-only or hardware-only revenue.

FY2024 Office 365 Commercial and subsequent Microsoft 365 Commercial cloud definitions are explicitly distinguished. Gaming is labelled XBOX in FY2026. Reported growth includes acquisition effects where applicable and is not presented as organic or constant-currency growth. No researcher-reviewed analyst interpretation or formal research conclusion is published.

## Task 5 — Validation and Acceptance

### Existing Data and Evidence Preservation

Before development, the existing SQLite records and original seed/report checksums were captured. After the actual project database upgraded, all **1,067 pre-existing rows**, across every original table, matched their complete snapshots field for field. All five original seed/source checksums matched: the two Phase 1/2 JSON seeds and the three retained DOCX files.

The original 457 company facts, 508 company evidence records and six FY2026 segment facts retain their original IDs and fields. Historical Phase 1/2 acceptance reports are unchanged. One original segment-aggregation test now scopes its assertion to the original filing, since summing all historical disclosure versions would no longer describe one fiscal period.

### Automated Tests

Command in the updated project: `make test`  
Result: **123 passed**. The final complete run finished in 12.10 seconds.

The existing 85 tests remain covered; 38 additional parameterized checks cover deterministic extraction, disclosed totals, MD&A/Note 18 agreement, exact amounts, operating identities, company reconciliations, real calculation benchmarks, negative contributions, average-period compatibility, original/recast isolation, same-basis missing inputs, product growth/revenue scope, source downloads, evidence attribution, unreviewed interpretations, structured API errors, full-field preservation, idempotence, manifest protection and transactional conflict rollback.

### TypeScript Type Checking

Command in the updated project: `npm run typecheck`  
Result: **Passed** with strict TypeScript checking.

### Production Build

Command: `API_BASE_URL=http://127.0.0.1:8043 npm run build`  
Result: **Passed** with Next.js 16.5.1 / Webpack, including the explicit Business Analysis route and the five remaining placeholder routes.

The identical application source was built and served from an isolated local copy, so the user's running development build artifacts were not replaced. Application/data files were checked against the delivered repository by checksum. Production browser checks used that build with an isolated copy of the existing database; tests and type checking also passed directly in the delivered project directory.

### HTTP and API Checks

- All twelve application page routes returned 200. The root redirected to Overview; an unknown page returned 404.
- The production Next.js API proxy served the business dashboard and metric/source responses.
- Namespaced business metric/source responses identify `phase3-v1`; existing company metric responses retain `phase2-v1`. An unqualified segment-only operating-expense request returns 404 rather than an ambiguous company metric.
- Business fiscal filters, segment detail and structured unknown-segment/metric responses passed automated checks. FY2023 remains a supporting year rather than a selectable dashboard year.
- The existing development services loaded Phase 3, returned three business segments and continued serving the website.

### Desktop Interaction Checks

Checked at **1440 × 1000**:

- Selecting FY2024 displayed recast Productivity and Business Processes revenue of 106,820, with original revenue of 77,728 visible in historical versions.
- All three years, FY2025 and FY2026 selections updated cards, charts, tables and source periods.
- Bar/line controls changed chart type; clicking a revenue composition bar opened its corresponding source record.
- Filtering Intelligent Cloud left one summary card and the appropriate metrics/drivers; FY2025 revenue displayed 106,265.
- The growth-spread inspector showed −14.41 pp, all four original inputs and associated AI-infrastructure cost commentary.
- Azure showed 41.0% reported FY2026 growth, separate from unavailable exact revenue; LinkedIn showed its disclosed 19,817 USD million amount.
- Reported growth uses a reporting-methodology explanation rather than a misleading growth-of-growth formula. The stacked chart's accessible description lists the raw source values without internal stacking artifacts.
- Segment Research expanded management passages and the original FY2024 archive; missing original costs/expenses displayed Unavailable.
- A source DOCX was downloaded using the UI and matched the stored SHA256 checksum.
- No console errors or warnings were observed during normal final-page use.

### Mobile Interaction Checks

Checked at **390 × 844** across all four business views. Document width equalled viewport width in every view. Navigation tabs and financial tables scroll within their own containers; the source panel and segment selector fit the viewport.

The mobile navigation drawer opened and navigated between Business Analysis and Financials. Existing Income Statement revenue of 331,839 for FY2026 and the Phase 2 ROA formula/source panel remained available. Business operating-margin inspection also opened correctly on mobile. Temporary viewport overrides were reset after verification.

### CSV Export Checks

Actual UI downloads were parsed and compared with API data:

| Selection | Exported rows | Validation |
| --- | ---: | --- |
| All segments, FY2026 | 67 | Every row matched API values, units, source fields and formulas; six exact-revenue rows explicitly unavailable |
| Intelligent Cloud, FY2025 | 19 | Every row matched API data and the segment/year filter; one exact-revenue row explicitly unavailable |
| All segments, FY2024–FY2026 | 201 | Every selected-year value and calculation formula matched; eighteen exact-revenue rows explicitly unavailable |

Exports preserve original amounts, normalization, units, fiscal dates, formulas, input IDs, source versions/locations, classification basis, input fact types and linked management evidence IDs. Empty unavailable amounts include reasons; they are not exported as zero.

### Screenshots

- [Business Analysis — desktop](screenshots/phase3-desktop.jpg)
- [Operating margin chart and data — desktop](screenshots/phase3-charts-desktop.jpg)
- [Reported growth source — desktop](screenshots/phase3-driver-source.jpg)
- [Business Analysis — mobile](screenshots/phase3-mobile.jpg)
- [Calculation evidence — mobile](screenshots/phase3-source-mobile.jpg)

## Known Limitations and Next Steps

- FY2023 supports comparable growth calculations; it is not a complete dashboard year. Quarterly and live market data remain outside scope.
- Original FY2024 costs/expenses are not separately disclosed. Product growth definitions and acquisition effects must be read with their original management passages.
- Exact revenue is unavailable for the narrower product scopes identified above. No back-solving, category substitution or threshold-to-exact conversion is performed.
- Segment cost allocation does not establish standalone subsidiary accounts or AI-specific investment returns. Management explanations remain attributed statements, not independently reviewed causal conclusions.
- No researcher-reviewed analyst interpretations or review/publication workflow was introduced. Interpretation remains pending until a future explicitly authorized research process.
- The extractor is tailored to the supplied report layouts. Future report/classification changes require a reviewed extraction and a new versioned import; existing manifests must not be silently replaced.
- Browser checks used the available Chromium-based browser at the two stated viewports. Cross-browser/device-lab testing and a committed end-to-end browser suite are not claimed.
- Industry Intelligence, Valuation Lab, AI Research, Research Library and Research Workspace remain placeholders. No DCF, AI Agent, authentication or multi-company capability was added.

A future phase can expand the reviewed business evidence set and supporting research workflow, subject to an explicit request. Maintain current comparable-basis calculations and source/version checks before adding forecasts or conclusions.

All work remains local. No Git commit, push or deployment was performed. Temporary acceptance services were stopped after verification; pre-existing development services were preserved. See [README](../README.md), [Architecture](ARCHITECTURE.md) and [Data Policy](DATA_POLICY.md) for setup, implementation and financial conventions.
