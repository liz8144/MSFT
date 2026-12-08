export type DashboardPage = "overview" | "balance-sheet" | "cash-flow" | "ratios" | "earnings-quality";
interface ChartDefinition { title:string; ids:string[]; unit:string; type?:"bar"|"line"; }
interface PageDefinition {title:string;description:string;kpis:string[];charts:ChartDefinition[];notice:string;coreIds?:string[];}

export const dashboardConfig:Record<DashboardPage,PageDefinition>={
  "overview":{
    title:"Microsoft at a glance",description:"A connected view of earnings, capital investment and cash generation.",
    kpis:["revenue","operating_income","net_income","operating_cash_flow","cash_capex","simplified_fcf","gross_margin","operating_margin"],
    charts:[
      {title:"Revenue & profit trends",ids:["revenue","operating_income","net_income"],unit:"USD_millions"},
      {title:"Profitability margins",ids:["gross_margin","operating_margin","net_margin"],unit:"percent",type:"line"},
      {title:"Cash generation & investment",ids:["operating_cash_flow","cash_capex","simplified_fcf"],unit:"USD_millions"},
    ],
    notice:"Reported financial facts and backend calculations. Research conclusions are published only after evidence review.",
  },
  "balance-sheet":{
    title:"Balance Sheet",description:"Explore the assets, obligations and capital supporting the business.",
    kpis:["total_assets","total_liabilities","stockholders_equity","current_ratio"],
    charts:[
      {title:"Assets, liabilities & equity",ids:["total_assets","total_liabilities","stockholders_equity"],unit:"USD_millions"},
      {title:"Cash & borrowings",ids:["cash_and_investments","interest_bearing_debt"],unit:"USD_millions"},
      {title:"Property & equipment growth",ids:["property_equipment_growth"],unit:"percent",type:"line"},
      {title:"Liquidity & leverage",ids:["current_ratio","debt_to_equity"],unit:"multiple",type:"line"},
    ],
    notice:"Balances are measured at June 30. Borrowings exclude lease liabilities. FY2026 short-term debt is not separately disclosed and remains unavailable; borrowings use the explicit Note 10 total.",
    coreIds:["cash_equivalents","short_term_investments","cash_and_investments","accounts_receivable","current_assets","property_equipment","total_assets","current_liabilities","short_term_debt","current_long_term_debt","long_term_debt","total_liabilities","stockholders_equity"],
  },
  "cash-flow":{
    title:"Cash Flow",description:"Follow cash generation, reinvestment and returns to shareholders.",
    kpis:["operating_cash_flow","cash_capex","simplified_fcf","capex_intensity"],
    charts:[
      {title:"Operating, investing & financing",ids:["operating_cash_flow","investing_cash_flow","financing_cash_flow"],unit:"USD_millions"},
      {title:"Operating cash flow vs cash CapEx",ids:["operating_cash_flow","cash_capex"],unit:"USD_millions"},
      {title:"Simplified free cash flow",ids:["simplified_fcf"],unit:"USD_millions",type:"line"},
      {title:"Capital expenditure intensity",ids:["capex_intensity"],unit:"percent",type:"line"},
    ],
    notice:"Cash CapEx is displayed as a positive cash outflow magnitude. Other cash flow lines retain reported signs. Simplified FCF = OCF − cash CapEx; neither measure is AI-specific investment or return.",
    coreIds:["net_income","operating_cash_flow","cash_capex","investing_cash_flow","financing_cash_flow","stock_repurchases","dividends_paid","net_change_cash","cash_ending"],
  },
  "ratios":{
    title:"Financial Ratios",description:"Compare growth, profitability, liquidity and capital efficiency with visible inputs.",
    kpis:["revenue_growth","gross_margin","roa","current_ratio"],
    charts:[
      {title:"Growth",ids:["revenue_growth","property_equipment_growth"],unit:"percent",type:"line"},
      {title:"Profitability",ids:["gross_margin","operating_margin","net_margin"],unit:"percent",type:"line"},
      {title:"Capital returns",ids:["roa","roe"],unit:"percent",type:"line"},
      {title:"Liquidity & leverage",ids:["current_ratio","debt_to_equity"],unit:"multiple",type:"line"},
    ],
    notice:"ROA and ROE use average opening/closing balances, including verified June 2023 balances for FY2024. Debt-to-equity uses interest-bearing borrowings, excluding operating and finance lease liabilities.",
  },
  "earnings-quality":{
    title:"Earnings Quality",description:"Separate operating performance, investment effects and cash conversion.",
    kpis:["net_income","adjusted_net_income","openai_adjustment_after_tax","cash_flow_conversion"],
    charts:[
      {title:"Operating income vs net income",ids:["operating_income","net_income"],unit:"USD_millions"},
      {title:"GAAP vs Microsoft-adjusted income",ids:["net_income","adjusted_net_income"],unit:"USD_millions"},
      {title:"OpenAI exclusion adjustments",ids:["openai_adjustment_pre_tax","openai_adjustment_after_tax"],unit:"USD_millions"},
      {title:"Operating cash flow vs net income",ids:["operating_cash_flow","net_income"],unit:"USD_millions"},
    ],
    notice:"Non-GAAP amounts use Microsoft's FY2026 OpenAI-exclusion reconciliation for FY2024–FY2026. Signed adjustments add to GAAP net income: negative removes gains; positive adds back losses. These are company disclosures, not analyst estimates.",
  },
};
