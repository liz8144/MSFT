import { LayoutDashboard, ChartNoAxesCombined, Building2, Globe2, Calculator, Sparkles, LibraryBig, NotebookPen } from "lucide-react";

export const navigation = [
  { label: "Overview", href: "/overview", icon: LayoutDashboard, phase: 2, description: "A consolidated view of financial performance, business highlights and research findings." },
  { label: "Financials", href: "/financials/income-statement", icon: ChartNoAxesCombined, phase: 1, description: "Explore financial statements and the numbers behind the business." },
  { label: "Business Analysis", href: "/business-analysis", icon: Building2, phase: 3, description: "Explore segment performance, revenue drivers and operating efficiency." },
  { label: "Industry Intelligence", href: "/industry-intelligence", icon: Globe2, phase: 3, description: "Connect cloud, enterprise software and AI infrastructure trends to Microsoft's financial performance." },
  { label: "Valuation Lab", href: "/valuation-lab", icon: Calculator, phase: 4, description: "Explore intrinsic value through explicit assumptions, DCF models and sensitivity analysis." },
  { label: "AI Research", href: "/ai-research", icon: Sparkles, phase: 5, description: "Ask research questions with verified calculations and citations to original disclosures." },
  { label: "Research Library", href: "/research-library", icon: LibraryBig, phase: 3, description: "Organize annual reports, financial data and supporting research evidence." },
  { label: "Research Workspace", href: "/research-workspace", icon: NotebookPen, phase: 4, description: "Develop hypotheses, compare evidence and keep research conclusions under review." },
];

export const financialTabs = [
  { label: "Income Statement", href: "/financials/income-statement" },
  { label: "Balance Sheet", href: "/financials/balance-sheet" },
  { label: "Cash Flow", href: "/financials/cash-flow" },
  { label: "Financial Ratios", href: "/financials/ratios" },
  { label: "Earnings Quality", href: "/financials/earnings-quality" },
];
