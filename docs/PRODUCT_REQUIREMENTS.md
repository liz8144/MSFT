# MSFT Insight — Product Requirements and Development Standards

**Project Name:** MSFT Insight
**Subtitle:** Microsoft Financial Intelligence & Investment Research Platform
**Version:** 1.0
**Type:** Single-Company Equity Research Web Application
**Target Company:** Microsoft Corporation (NASDAQ: MSFT)
**Primary Language:** English throughout the product and development workflow, including UI copy, documentation, code identifiers, comments, docstrings, API messages, and tests.
**Development Approach:** AI-Assisted / Vibe Coding

**Development Language Standard:** Use English for all project-authored documentation, code identifiers, comments, docstrings, UI copy, API messages, test names and descriptions, configuration guidance, and research notes. Preserve authoritative source identifiers, original quotations, and historical provenance locators where needed for traceability; explain them in English.

**Documentation Revision:** English working edition, 2026-12-08. The original product scope, phase sequence, financial tables, formulas, and API examples are preserved. Only explicitly requested phases are authorized for implementation.

# 1. Project Overview

## 1.1 Background

MSFT Insight is an interactive financial research and investment analysis website dedicated to Microsoft Corporation.

The platform combines the following capabilities to support research beyond metrics, charts, and growth rates:

1. Reported financial data and historical trend analysis
2. Analysis of the three financial statements and financial ratios
3. Research into Microsoft business segments and revenue drivers
4. Cloud computing, AI infrastructure, and industry analysis
5. DCF valuation and investment scenario modelling
6. An AI assistant for financial report research
7. Management of financial reports, data sources, and research evidence
8. A structured investment research workspace

The platform serves individual investors, financial analysts, and students seeking to understand Microsoft's fundamentals, operating performance, growth drivers, capital investment, and future cash flows.

## 1.2 Core Research Objective

The website should help users answer:

**Is Microsoft's AI-Driven Growth Financially Sustainable?**

Supporting research questions include:

- What drives Microsoft's revenue growth?
- How efficiently does Microsoft convert revenue into operating profit?
- How do AI infrastructure investments influence costs and margins?
- Can Microsoft's cash generation sustain rising capital expenditure?
- What are the major risks and competitive advantages?
- How do different assumptions affect Microsoft's intrinsic value?

The website must provide data, analysis, evidence, and scenario models for independent research. It must not determine investment value from a single metric.

## 1.3 Product Design Principles

- **Research-First:** Prioritize research value over visual decoration.
- **Evidence-Based:** Every material financial fact must have a traceable source.
- **Explainable:** Explain possible causes of changes as well as showing the numbers.
- **Interactive:** Support metric selection, segment drilldowns, and valuation scenarios.
- **Reproducible:** Make data processing, calculations, and model runs reproducible.
- **Modular:** Maintain clear boundaries between pages, data, models, and components.
- **Professional:** Use the visual style of a professional investment research terminal.

# 2. Project Scope

## 2.1 Current Scope

This version supports one listed company:

Microsoft Corporation (MSFT)

Initial historical coverage includes:

- FY2024
- FY2025
- FY2026

Additional historical years and quarterly data may be added later.

All financial data must clearly distinguish between:

- Fiscal Year / Fiscal Quarter
- Reported Financial Data
- Calculated Financial Metrics
- Analyst Estimates
- Forecast / Scenario Results

## 2.2 Out of Scope

- Multi-company search and switching
- Stock trading and brokerage order placement
- Portfolio management
- Automated buy or sell signals
- Paid user subscriptions
- Native mobile applications
- Real-time collaboration between users
- High-frequency trading models

Maintain a modular architecture even though the platform covers only Microsoft. Do not place all business logic in a single page.

# 3. Technical Architecture

## 3.1 Recommended Technology Stack

### Frontend

- Next.js (App Router)
- React
- TypeScript
- Tailwind CSS
- shadcn/ui
- Apache ECharts
- Lucide Icons

### Backend

- Python
- FastAPI
- Pydantic
- Pandas
- NumPy
- SQLAlchemy

### Database

Phase 1: SQLite

Migrate to PostgreSQL later if actual requirements justify it.

### Financial Data

- SEC EDGAR API
- Microsoft Annual Reports
- Microsoft Investor Relations
- CSV / JSON data files

### AI Research

Integrate in later phases:

- LLM API
- RAG
- Document Retrieval
- Tool Calling
- Structured Output
- Evaluation Pipeline

### Deployment

- Frontend: Vercel or a comparable platform
- Backend: A hosting service with Python support
- Database: Hosting or persistent storage appropriate to the deployment environment

Store API keys in server-side environment variables. Never expose them to the browser.

## 3.2 System Structure

```
Annual Reports / SEC EDGAR / Industry Data
                    |
                    v
              Data Ingestion
                    |
                    v
        Validation & Normalization
                    |
                    v
               Database
                    |
          +---------+----------+
          |                    |
          v                    v
   Financial Engine     Research Engine
          |                    |
          v                    v
   Ratios / DCF /       RAG / Evidence /
   Forecasting          Analyst Insights
          |                    |
          +---------+----------+
                    |
                    v
                FastAPI
                    |
                    v
           Next.js Dashboard
                    |
                    v
                 Users
```

# 4. Website Structure

Use a left navigation sidebar and a global information bar at the top.

## 4.1 Left Navigation

```
MSFT INSIGHT
│
├── 01 Overview
│
├── 02 Financials
│   ├── Income Statement
│   ├── Balance Sheet
│   ├── Cash Flow
│   ├── Financial Ratios
│   └── Earnings Quality
│
├── 03 Business Analysis
│   ├── Segment Performance
│   ├── Revenue Drivers
│   ├── Business Efficiency
│   └── Segment Research
│
├── 04 Industry Intelligence
│   ├── Cloud Market
│   ├── AI Infrastructure
│   ├── Enterprise Software
│   ├── Macro & Competition
│   └── AI Investment Returns
│
├── 05 Valuation Lab
│   ├── DCF Valuation
│   ├── Relative Valuation
│   ├── Scenario Analysis
│   └── Sensitivity Analysis
│
├── 06 AI Research
│   ├── Ask MSFT
│   ├── Financial Analysis
│   └── Document Intelligence
│
├── 07 Research Library
│   ├── Annual Reports
│   ├── Financial Data
│   ├── Research Evidence
│   └── Research Reports
│
└── 08 Research Workspace
    ├── Research Projects
    ├── Hypotheses
    ├── Evidence & Analysis
    ├── Conclusions
    └── Monitoring
```

## 4.2 Global Components

All pages share the following components:

**Company Header**

Display the Microsoft name, NASDAQ: MSFT, the selected fiscal year, and the financial data cutoff date.

**Fiscal Period Selector**

Support FY2024, FY2025, FY2026, and multi-year comparisons. Do not display unavailable quarters before quarterly data is integrated.

**Metric Detail Panel**

When a financial metric is selected, show its definition, historical data, calculation methodology, trends, and original source.

**Source Inspector**

Allow users to inspect financial report page references, disclosures, data versions, and calculation steps.

**Research Context**

Preserve analysis context by passing the current metric, business segment, and research topic to related pages.

# 5. Detailed Page Requirements

## 5.1 Overview

### Page Objective

Provide a quick view of Microsoft's financial performance, growth drivers, and key research assessments.

### Page Layout

**Section A — Company Profile**

Include:

- Microsoft Corporation
- NASDAQ: MSFT
- Business Overview
- Major Business Segments
- Latest Available Reporting Period

**Section B — Financial KPI Cards**

Initially display:

- Revenue
- Operating Income
- Net Income
- Operating Cash Flow
- Cash Capital Expenditure
- Simplified Free Cash Flow
- Gross Margin
- Operating Margin

Each card displays:

- Current value
- YoY Growth
- Reporting period
- Access to metric details

**Section C — Financial Performance**

Charts:

- Revenue & Operating Income Trend
- Gross and Operating Margin Trend
- Cash Flow & Capital Expenditure Trend

**Section D — Business Highlights**

Highlight:

- Azure Growth
- Microsoft Cloud
- Microsoft 365
- AI Infrastructure Investment

**Section E — Research Insights**

Display analyst-authored:

- Key Findings
- Growth Opportunities
- Key Risks
- Unresolved Questions

**Section F — Valuation Snapshot**

Display after the valuation model is complete:

- Valuation Date
- Base Case
- Bear Case
- Bull Case
- Major Assumptions

Do not present valuation results as established conclusions unless the calculations have been verified.

## 5.2 Financials

### 5.2.1 Income Statement

Data:

- Product Revenue
- Service and Other Revenue
- Total Revenue
- Cost of Revenue
- Gross Profit
- Research and Development
- Sales and Marketing
- General and Administrative
- Operating Income
- Other Income / Expense
- Income Tax
- Net Income

Charts:

1. Revenue Growth Trend
2. Revenue vs Cost of Revenue
3. Profitability Margin Trend
4. Operating Expense Breakdown
5. Operating Income Bridge

Required capabilities:

- Multi-year fiscal comparisons
- YoY Growth
- Percentage of revenue
- Metric breakdowns
- Financial statement source inspection

### 5.2.2 Balance Sheet

Data:

- Cash and Cash Equivalents
- Short-term Investments
- Accounts Receivable
- Total Current Assets
- Property and Equipment
- Total Assets
- Current Liabilities
- Long-term Debt
- Total Liabilities
- Stockholders' Equity

Charts:

- Assets vs Liabilities vs Equity
- Cash and Debt
- Property & Equipment Growth
- Liquidity Indicators

Balance sheet values are point-in-time facts. Do not confuse them with revenue measured over a reporting period.

### 5.2.3 Cash Flow

Data:

- Operating Cash Flow
- Investing Cash Flow
- Financing Cash Flow
- Additions to Property and Equipment
- Stock Repurchases
- Dividends Paid

Core metric:

```
Simplified FCF =
Operating Cash Flow - Cash CapEx
```

Cash CapEx uses cash payments for additions to property and equipment from the cash flow statement. It does not represent all of Microsoft's AI infrastructure investment.

Charts:

- Cash Flow Trend
- OCF vs CapEx
- Simplified FCF Trend
- CapEx / Revenue
- CapEx / Operating Cash Flow

### 5.2.4 Financial Ratios

Initial metrics:

- Revenue Growth
- Gross Margin
- Operating Margin
- Net Profit Margin
- ROA
- ROE
- Current Ratio
- Debt-to-Equity Ratio
- Cash Flow Conversion
- CapEx Intensity

Each metric must provide:

- Formula
- Definition
- Input Data
- Reporting Period
- Historical Trend
- Source

Ratios using average assets or average equity require complete opening and closing balances for the relevant period.

### 5.2.5 Earnings Quality

Research focus:

- Operating Income vs Net Income
- GAAP vs Company-Reported Adjusted Net Income
- OpenAI Investment Gains and Losses
- Operating Cash Flow vs Net Income

Explicitly distinguish US GAAP financial figures from non-GAAP adjusted figures.

# 6. Business Analysis

This page examines Microsoft's operating businesses and their growth drivers.

## 6.1 Segment Performance

Use the three operating segments formally disclosed in the FY2026 annual report:

1. Productivity and Business Processes
2. Intelligent Cloud
3. More Personal Computing

Display for each segment:

- Revenue
- Revenue Growth
- Cost of Revenue
- Operating Expenses
- Operating Income
- Operating Margin
- Historical Performance

Charts:

- Segment Revenue Composition
- Segment Revenue Growth
- Segment Profitability Comparison
- Segment Contribution to Revenue Growth

Preserve historical segment classifications and recast information.

## 6.2 Revenue Drivers

Research:

**Productivity and Business Processes**

- Microsoft 365 Commercial
- Microsoft 365 Consumer
- LinkedIn
- Dynamics 365

**Intelligent Cloud**

- Azure and Other Cloud Services
- Server Products
- Enterprise and Partner Services

**More Personal Computing**

- Windows and Devices
- Xbox
- Search Advertising

Some businesses disclose only growth rates rather than complete standalone revenue amounts. Do not infer unconfirmed absolute revenue from those growth rates.

## 6.3 Business Efficiency

Focus:

- Segment Operating Margin
- Segment Gross Margin
- Cost Growth vs Revenue Growth
- R&D Intensity
- Commercial Remaining Performance Obligations

Support navigation from segment details to related financial metrics and research explanations.

# 7. Industry Intelligence

Analyze how external factors affect Microsoft's revenue, costs, profitability, and future cash flows.

## 7.1 Cloud Market

Research:

- Azure
- AWS
- Google Cloud
- Enterprise Cloud Demand
- Cloud Infrastructure Competition

## 7.2 AI Infrastructure

Research:

- AI Computing Demand
- GPU / Server Infrastructure
- Datacenter Expansion
- Energy Availability
- AI Training and Inference Costs
- Depreciation and Equipment Life

## 7.3 Enterprise Software

Research:

- Microsoft 365
- Copilot
- Enterprise AI Adoption
- Subscription Business Models
- Software Pricing

## 7.4 Macroeconomic Factors

Include:

- Interest Rates
- Foreign Exchange Rates
- Enterprise IT Spending
- Economic Growth
- Regulatory Changes

## 7.5 AI Investment Returns

Microsoft-specific research topic:

**Research Question:**

Can Microsoft's growing investment in AI infrastructure generate sustainable long-term cash returns?

Analyze:

- AI and Cloud Revenue Growth
- Cost of Revenue
- Cloud Gross Margin
- R&D Expense
- Capital Expenditure
- Depreciation
- Operating Cash Flow
- Free Cash Flow

Present verified financial facts, management explanations, and analyst assumptions separately.

Do not describe all CapEx as AI investment or claim that existing financial reports allow a precise calculation of AI-specific return on investment.

# 8. Valuation Lab

## 8.1 DCF Model

Use an FCFF DCF model as the primary valuation model.

```
Revenue Forecast
    ↓
Operating Income Forecast
    ↓
NOPAT
    ↓
+ Depreciation & Amortisation
- Capital Expenditure
- Change in Net Working Capital
    ↓
Free Cash Flow to Firm
    ↓
Discount by WACC
    ↓
Enterprise Value
    ↓
Equity Value
    ↓
Intrinsic Value per Share
```

Users can adjust:

- Revenue Growth by Segment
- Operating Margin
- Tax Rate
- Depreciation
- Capital Expenditure
- Working Capital
- WACC
- Terminal Growth Rate

The complete implementation must account for non-operating assets, interest-bearing debt, share count, and other necessary equity value adjustments.

## 8.2 Scenario Analysis

Provide three scenarios:

- Bear Case
- Base Case
- Bull Case

These scenarios must be based on explicit assumptions. Do not automatically present them as price targets investors should adopt.

## 8.3 Relative Valuation

May support:

- P/E
- EV / EBIT
- EV / FCF

Integrate comparable companies and market data later. Display unavailable when reliable pricing or valuation data is absent.

## 8.4 Sensitivity Analysis

Implement:

- WACC × Terminal Growth Rate Matrix
- Revenue Growth Sensitivity
- Operating Margin Sensitivity
- CapEx Intensity Sensitivity

The model must support saving parameters and calculation results, and identical inputs must produce identical outputs.

# 9. AI Research

This module belongs to a later development phase.

## 9.1 Ask MSFT

Users can ask research questions in natural language.

Examples:

- Why did Microsoft's gross margin decline?
- What caused the increase in Intelligent Cloud costs?
- How did Microsoft's capital expenditure change?
- How did OpenAI-related investment gains affect reported net income?
- What happens to DCF valuation if CapEx remains elevated?

## 9.2 Agent Workflow

```
User Question
    ↓
Intent Classification
    ↓
Select Appropriate Tools
    ↓
Retrieve Financial Data / Documents
    ↓
Perform Verified Calculations
    ↓
Retrieve Supporting Evidence
    ↓
Generate Structured Explanation
    ↓
Return Answer with Citations
```

## 9.3 AI Research Requirements

- Use a structured database for financial calculations.
- Use RAG to retrieve annual reports and management explanations.
- Show the financial reports and precise locations cited in each answer.
- Clearly distinguish facts, inferences, assumptions, and forecasts.
- State uncertainty when reliable evidence is missing.
- Never allow an LLM to fabricate financial data.
- Actually call the calculation engine when a user changes a model scenario.
- Maintain a financial question-answering test set to evaluate calculation accuracy and citation reliability.

# 10. Research Library

## 10.1 Document Management

Initial documents:

- Microsoft FY2024 Annual Report
- Microsoft FY2025 Annual Report
- Microsoft FY2026 Annual Report

Support adding subsequent reports.

Store:

- Document ID
- Title
- Filing Type
- Fiscal Period
- Publication Date
- Source URL
- Local File Reference
- Document Version

## 10.2 Source Inspector

Every financial fact must be traceable through:

```
Metric
Company
Period
Value
Currency
Unit
Source Document
Source Location
Accounting Concept
Verification Status
```

Calculated metrics must also provide their formulas and input facts.

## 10.3 Analyst Research Notes

Allow saving:

- Research Question
- Analyst Comment
- Evidence
- Supporting Data
- Confidence
- Date
- Revision History

Initially, research content may be managed as Markdown / JSON files in Git. A complex administrative editing system is not required.

# 11. Research Workspace

This is a key differentiating feature of the project.

It allows analysts to organize projects around a formal equity research process.

## 11.1 Research Lifecycle

```
Research Question
        ↓
Hypothesis
        ↓
Evidence Collection
        ↓
Quantitative Analysis
        ↓
Qualitative Analysis
        ↓
Counterarguments
        ↓
Scenario Modelling
        ↓
Research Conclusion
        ↓
Monitoring & Revision
```

## 11.2 Initial Microsoft Research Topics

### Research 001

**AI Infrastructure Investment Returns**

Study capital expenditure, cloud business growth, margins, and free cash flow.

### Research 002

**Azure Growth Sustainability**

Study Azure's growth drivers, profitability, and competition.

### Research 003

**Microsoft Earnings Quality**

Study core operating profit, OpenAI investment-related gains, adjusted net income, and cash flow quality.

### Research 004

**Microsoft Intrinsic Valuation**

Analyze intrinsic value using business segment forecasts, DCF, and alternative scenarios.

## 11.3 Research Conclusion Data Structure

Each conclusion must include at least:

```
Research Topic
Research Question
Claim Type
Claim
Supporting Evidence
Contradicting Evidence
Assumptions
Limitations
Status
Analyst
Created At
Updated At
```

Supported statuses:

- Draft
- Under Review
- Evidence Reviewed
- Validated
- Superseded

These statuses are internal research workflow labels, not third-party certifications.

# 12. Database Structure

Design at least the following data entities:

```
companies
filings
metric_definitions
financial_facts
business_segments
segment_facts
industry_indicators
research_topics
research_evidence
research_claims
model_assumptions
model_runs
```

Reference structure for the core financial facts table:

```
financial_facts
---------------
id
company_id
metric_id
period_start
period_end
fiscal_year
fiscal_quarter
period_type
value
unit
currency
accounting_standard
source_filing_id
source_tag
reported_at
verification_status
```

Prevent:

- Direct comparisons across different currencies
- Mixing monetary amounts and percentages
- Mixing point-in-time and period facts
- Confusing fiscal years with calendar years
- Overwriting reported data with calculated data
- Replacing historical disclosures with restated figures without preserving version history
- Automatically converting missing data to zero

<a id="13-&#31532;&#19968;&#25209;&#30495;&#23454;&#25968;&#25454;"></a>

# 13. Initial Verified Data

The following figures have been checked against the Microsoft FY2026 annual report.

Unit: USD millions.

| Metric              | FY2024 | FY2025 | FY2026 |
| ------------------- | ------ | ------ | ------ |
| Revenue             | 245122 | 281724 | 331839 |
| Cost of Revenue     | 74114  | 87831  | 106374 |
| Gross Profit        | 171008 | 193893 | 225465 |
| R&D                 | 29510  | 32488  | 35562  |
| Operating Income    | 109433 | 128528 | 155237 |
| Net Income          | 88136  | 101832 | 133749 |
| Operating Cash Flow | 118548 | 136162 | 182935 |
| Cash CapEx          | 44477  | 64551  | 115948 |

Source: Microsoft FY2026 Annual Report, Income Statements and Cash Flows Statements.

These figures may be used as initial development seed data. Their sources must be explicitly recorded in the code.

### FY2026 Operating Segment Data

| Segment                             | Revenue | Operating Income |
| ----------------------------------- | ------- | ---------------- |
| Productivity and Business Processes | 139996  | 83879            |
| Intelligent Cloud                   | 137791  | 56972            |
| More Personal Computing             | 54052   | 14386            |

Unit: USD millions.

Clearly label all demonstration and simulated data. Do not mix it with reported financial data.

# 14. UI / UX Design Standards

## 14.1 Design Direction

Use a modern, professional financial analysis terminal design.

Visual keywords:

- Institutional
- Analytical
- Modern
- Minimal
- Data-Dense
- Trustworthy

## 14.2 Color Palette

- Primary Navy：#102341
- Accent Blue：#2563EB
- Page Background：#F7F9FC
- Card Background：#FFFFFF
- Primary Text：#0F172A
- Secondary Text：#64748B
- Positive：#15803D
- Negative：#DC2626

For accessibility, use text or icons alongside colors to communicate increases and decreases.

## 14.3 Page Layout

Desktop-first：

- Fixed left navigation
- Top information bar
- Main analysis area
- KPI Cards
- Chart Panels
- Research Insight Panels
- Source Drawer

Adapt to tablets and phones while prioritizing the desktop research experience.

## 14.4 Chart Requirements

- Show detailed values on hover.
- Support toggling series through the legend.
- Allow selection of available reporting periods.
- Display units and data sources.
- Use consistent decimal precision and unit conversions.
- Provide access to metric details.
- Do not mislead users with truncated vertical axes.
- Support exporting data for research.
- Show clear states for missing data, loading failures, and data conflicts.

# 15. Backend API Standards

Suggested initial endpoints:

```
GET /api/company

GET /api/financials/income-statement
GET /api/financials/balance-sheet
GET /api/financials/cash-flow
GET /api/financials/ratios

GET /api/segments
GET /api/segments/{segment_id}

GET /api/metrics/{metric_id}
GET /api/metrics/{metric_id}/sources

GET /api/industry/drivers

GET /api/research/topics
GET /api/research/topics/{topic_id}

POST /api/valuation/dcf
POST /api/valuation/scenarios

POST /api/ai/research
```

All endpoints require:

- Parameter validation
- A standardized response structure
- Error handling
- Type definitions
- Explicit time and unit fields

Never present unverified model output as reported financial data.

# 16. Development Phases

## Phase 1 — Project Foundation

Objective:

Complete the project structure, application shell, and foundational financial data.

Development tasks:

- Initialize Next.js and FastAPI
- Create page routes and navigation
- Implement the global UI Design System
- Import foundational Microsoft data
- Create the database and metric definitions
- Implement core Financials APIs

Acceptance criteria:

- The project starts locally.
- Core routes work correctly.
- FY2024–FY2026 financial data loads correctly.
- Core amounts match the source annual report.

## Phase 2 — Financial Dashboard

Objective:

Deliver a usable financial analysis tool.

Development tasks:

- Overview
- Income Statement
- Balance Sheet
- Cash Flow
- Ratios
- Earnings Quality
- KPI Cards
- Interactive Charts
- Source Inspector

Acceptance criteria:

Users can inspect financial metrics, historical trends, calculation steps, and sources.

## Phase 3 — Business & Industry Research

Develop:

- Segment Analysis
- Revenue Drivers
- Cloud Business Analysis
- AI Infrastructure Analysis
- Industry Intelligence
- Research Insights

Acceptance criteria:

Users can investigate business and industry drivers behind financial changes, supported by sources.

## Phase 4 — Valuation & Research Workspace

Develop:

- FCFF DCF
- Sensitivity Matrix
- Scenario Analysis
- Research Topic Management
- Evidence and Conclusions

Acceptance criteria:

Valuation calculations are correct and reproducible, and research topics have complete evidence chains.

## Phase 5 — AI Research

Develop:

- Document Indexing
- RAG
- Financial Tool Calling
- AI Research Interface
- Citation Verification
- Question Evaluation

Acceptance criteria:

AI correctly retrieves annual reports, calls calculation tools, and produces verifiable answers without inventing undisclosed figures.

# 17. Development Quality and Testing

All core calculations require unit tests.

Cover at least:

- Revenue growth calculations
- Profit margin calculations
- FCF calculations
- Fiscal year selection
- Segment aggregation
- DCF discounting calculations
- Data source associations
- Null handling
- Unit handling

Check material financial statement amounts against official reports. Define permitted tolerances explicitly from the monetary units and display precision.

Test valuation model identities, boundary assumptions, unit consistency, and sensitivities separately.

For AI Research, maintain a fixed question-answering test set covering numbers, citations, support for conclusions, and tool results.

# 18. AI Coding Agent Requirements

Act as the Senior Full-Stack Engineer, Data Engineer, and AI Application Architect for this project.

Follow these principles.

### 1. Establish a Stable Foundation First

Do not attempt to develop all eight modules at the outset.

Prioritize:

1. Project initialization
2. Shared layout
3. Financial database
4. Financial metric calculations
5. Financials Page
6. Overview

### 2. Use a Modular Architecture

- Keep financial calculations out of UI components.
- Separate data access from business logic.
- Access all metrics through a consistent data model.
- Use reusable chart components.
- Apply strict type definitions to model inputs and outputs.

### 3. Never Fabricate Financial Data

Never present mock data as reported Microsoft data.

Return Missing / Unavailable when data is absent.

Label simulated valuation data as Illustration or Scenario.

### 4. Maintain the Codebase

- Use a clear directory structure.
- Give each component a single responsibility.
- Avoid duplicate code.
- Avoid complex dependencies without a concrete need.
- Keep configuration, styling, and components consistent.

### 5. Keep Every Phase Runnable

After completing each feature, verify that:

- The code compiles
- APIs can be called successfully
- Pages render correctly
- Financial calculations and units are consistent
- There are no obvious layout defects

### 6. Keep to the Authorized Product Scope

Do not add the following unless explicitly requested:

- A user authentication system
- Payment systems
- Trade execution
- Portfolios
- Multi-company support
- Features unrelated to the current objective

### 7. Project Startup and Delivery

Start by:

1. Reading this product requirements document.
2. Proposing a suitable directory structure.
3. Creating a development task list.
4. Initializing the project.
5. Implementing a runnable application layout and navigation.
6. Completing the foundational Financials page and data loading.

Do not attempt to complete all AI, DCF, and industry models in the initial phase.

At the end of each phase, report completed work, test results, remaining functionality, and recommended next steps.

# 19. Project Success Criteria

The completed MSFT Insight platform should:

1. Accurately present Microsoft's historical financial performance.
2. Explain the main business drivers behind changes in financial metrics.
3. Trace financial facts and research assessments to their sources.
4. Provide professional interactive financial charts.
5. Analyze Microsoft's cloud business and AI infrastructure investment.
6. Support valuation and scenario modelling with explicit assumptions.
7. Use AI to assist with financial report retrieval and research questions.
8. Support ongoing revision of research conclusions.
9. Deliver a professional, visually coherent product experience.
10. Serve as a complete fintech and AI application portfolio project.

**Final Product Positioning:**

MSFT Insight is an evidence-based, interactive equity research platform dedicated to Microsoft Corporation. It combines financial statement analysis, business intelligence, industry research, valuation modelling, and AI-assisted research to help users understand the company's financial performance, growth drivers, risks, and long-term investment scenarios.
