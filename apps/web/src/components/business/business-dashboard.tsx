"use client";

import { useEffect, useMemo, useState } from "react";
import { ChevronDown, Download, Info, LoaderCircle, RefreshCw, ShieldCheck } from "lucide-react";
import { getApi } from "@/lib/api";
import { exportMetricsCsv } from "@/lib/financial-data";
import type { BusinessData, BusinessSegment, Metric } from "@/lib/types";
import { cn, metricFormat, percent } from "@/lib/utils";
import { useResearch } from "@/components/layout/research-context";
import { FinancialChart } from "@/components/financials/financial-chart";
import { MetricTable } from "@/components/financials/metric-table";
import { SourcePanel } from "@/components/financials/source-panel";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { ResearchEvidenceCard } from "./research-evidence";

const views = [
  { id: "performance", label: "Segment Performance" },
  { id: "drivers", label: "Revenue Drivers" },
  { id: "efficiency", label: "Business Efficiency" },
  { id: "research", label: "Segment Research" },
] as const;
type View = typeof views[number]["id"];
const shortNames: Record<string, string> = {
  "productivity-business-processes": "PBP", "intelligent-cloud": "Intelligent Cloud", "more-personal-computing": "MPC",
};
const identifier = (segment: BusinessSegment, measure: string) => `segment.${segment.id}.${measure}`;
const metricOf = (segment: BusinessSegment, measure: string) => segment.metrics.find(metric => metric.id === identifier(segment, measure));
const valueOf = (metric: Metric | undefined, year: number | undefined) => metric?.values.find(value => value.fiscal_year === year);
const tableMetrics = (segment: BusinessSegment, measures: string[], archive = false) =>
  (archive ? segment.archive_metrics : segment.metrics).filter(metric => measures.includes(metric.id.split(".").at(-1)!))
    .map(metric => ({ ...metric, label: metric.label.split(" — ").at(-1)! }));

export function BusinessDashboard() {
  const { period, refreshCompany } = useResearch();
  const [data, setData] = useState<BusinessData | null>(null);
  const [view, setView] = useState<View>("performance");
  const [segmentFilter, setSegmentFilter] = useState("all");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [attempt, setAttempt] = useState(0);
  const [selected, setSelected] = useState<string | null>(null);
  const [sourcePeriod, setSourcePeriod] = useState<string | null>(null);

  useEffect(() => {
    const controller = new AbortController();
    getApi<BusinessData>("/business-analysis", controller.signal)
      .then(result => { setData(result.data); setError(null); setLoading(false); })
      .catch(error => { if (error.name !== "AbortError") { setError(error.message); setLoading(false); } });
    return () => controller.abort();
  }, [attempt]);

  const years = data?.fiscal_years.filter(year => period === "all" || String(year) === period) ?? [];
  const focusYear = years.at(-1);
  const segments = data?.segments.filter(segment => segmentFilter === "all" || segment.id === segmentFilter) ?? [];
  const drivers = data?.drivers.filter(driver => segmentFilter === "all" || driver.segment_key === segmentFilter) ?? [];
  const exportMetrics = useMemo(() => [
    ...(data?.segments.filter(segment => segmentFilter === "all" || segment.id === segmentFilter).flatMap(segment => segment.metrics) ?? []),
    ...(data?.drivers.filter(driver => segmentFilter === "all" || driver.segment_key === segmentFilter).flatMap(driver => [driver.growth, driver.revenue]) ?? []),
  ], [data, segmentFilter]);

  const openMetric = (id: string, fiscalYear?: string) => { setSelected(id); setSourcePeriod(fiscalYear ?? null); };
  const series = (measure: string) => segments.map(segment => ({
    id: identifier(segment, measure), name: shortNames[segment.id],
    values: years.map(year => valueOf(metricOf(segment, measure), year)?.value ?? null),
  }));
  const sourceCaption = `Source: Microsoft annual reports · FY2025 composition · ${years.map(year => `FY${year}`).join(" / ")}`;

  const financialTable = (segment: BusinessSegment, measures: string[], title: string) => <MetricTable
    key={`${view}-${segment.id}`} metrics={tableMetrics(segment, measures)} years={years}
    title={`${segment.name} — ${title}`} onSelect={openMetric} />;

  return <>
    <div className="page-heading flex flex-wrap items-end justify-between gap-5">
      <div><div className="eyebrow">BUSINESS INTELLIGENCE</div><h1>Business Analysis</h1><p>Understand the segments, growth drivers and operating economics behind Microsoft.</p></div>
      <div className="flex flex-wrap items-center gap-2"><Badge className="bg-white">Annual · FY2024–FY2026</Badge>
        {data && !error && <Button variant="outline" size="sm" onClick={() => exportMetricsCsv(exportMetrics, years, "business-analysis", true)}><Download /> Export CSV</Button>}
      </div>
    </div>

    <nav className="financial-tabs" aria-label="Business analysis views">
      {views.map(item => <button key={item.id} onClick={() => setView(item.id)} aria-pressed={view === item.id}
        className={cn("shrink-0 border-b-2 pb-3 text-sm", view === item.id ? "border-blue-600 font-semibold text-blue-700" : "border-transparent text-muted-foreground hover:text-primary")}>{item.label}</button>)}
    </nav>

    {loading ? <div className="data-state" role="status"><LoaderCircle className="size-6 animate-spin text-blue-600" /><h2>Loading business disclosures</h2><p>Reading comparable segment data and annual report evidence.</p></div>
      : error ? <div className="data-state" role="alert"><Info className="size-7 text-red-600" /><h2>Business data unavailable</h2><p>{error}</p><Button variant="outline" onClick={() => { setLoading(true); setAttempt(value => value + 1); refreshCompany(); }}><RefreshCw /> Retry data connection</Button></div>
      : data && <>
        <div className="data-provenance"><ShieldCheck className="size-4 shrink-0 text-blue-600" /><p><span className="font-medium text-primary">Comparable reporting basis.</span> {data.basis_note}</p></div>
        <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
          <p className="text-sm text-muted-foreground">{period === "all" ? `Charts cover all three years; summary cards use FY${focusYear}.` : `FY${focusYear} selected.`} Amounts in USD millions.</p>
          <div className="flex items-center gap-3"><label htmlFor="business-segment" className="text-sm text-slate-600">Segment</label>
            <div className="relative"><select id="business-segment" value={segmentFilter} onChange={event => setSegmentFilter(event.target.value)} className="max-w-[245px] appearance-none rounded-lg border border-border bg-white py-2 pl-3 pr-9 text-sm text-primary">
              <option value="all">All segments</option>{data.segments.map(segment => <option key={segment.id} value={segment.id}>{segment.name}</option>)}
            </select><ChevronDown className="pointer-events-none absolute right-3 top-3 size-4 text-slate-500" /></div></div>
        </div>

        <div className="grid gap-4 xl:grid-cols-3">
          {segments.map(segment => {
            const revenue = valueOf(metricOf(segment, "revenue"), focusYear);
            const operating = valueOf(metricOf(segment, "operating_income"), focusYear);
            const margin = valueOf(metricOf(segment, "operating_margin"), focusYear);
            return <Card className="kpi-card" key={segment.id}><CardContent className="p-5">
              <div className="flex items-start justify-between gap-3"><h2 className="min-h-11 text-sm font-semibold leading-6 text-primary">{segment.name}</h2><Badge>FY{focusYear}</Badge></div>
              <div className="mt-3 text-xs text-muted-foreground">Reported Fact · Revenue</div>
              <button className="mt-2 font-mono text-[29px] font-semibold tracking-tight text-primary hover:text-blue-700" aria-label={`View ${segment.name} revenue details`} onClick={() => openMetric(identifier(segment, "revenue"), String(focusYear))}>${metricFormat(revenue?.value ?? null, "USD_millions")}</button>
              <div className="mt-2 text-sm text-muted-foreground">{percent(revenue?.yoy_percent ?? null, true)} YoY · Comparable basis</div>
              <div className="mt-5 grid grid-cols-2 gap-3 border-t border-border pt-4"><div><div className="text-xs text-muted-foreground">Operating income</div><button className="mt-2 font-mono text-lg font-semibold text-primary hover:text-blue-700" aria-label={`View ${segment.name} operating income details`} onClick={() => openMetric(identifier(segment, "operating_income"), String(focusYear))}>{metricFormat(operating?.value ?? null, "USD_millions")}</button></div>
                <div><div className="text-xs text-muted-foreground">Calculated operating margin</div><button className="mt-2 font-mono text-lg font-semibold text-blue-700 hover:underline" aria-label={`View ${segment.name} operating margin calculation`} onClick={() => openMetric(identifier(segment, "operating_margin"), String(focusYear))}>{metricFormat(margin?.value ?? null, "percent")}</button></div></div>
            </CardContent></Card>;
          })}
        </div>

        <div className="my-5 flex flex-wrap gap-x-5 gap-y-2 text-xs text-muted-foreground"><span><strong className="font-medium text-primary">PBP</strong> — Productivity and Business Processes</span><span><strong className="font-medium text-primary">MPC</strong> — More Personal Computing</span><span>Click a metric or chart mark for its formula and evidence.</span></div>

        <section aria-label={views.find(item => item.id === view)?.label}>
          {view === "performance" && <>
            <div className="grid gap-5 xl:grid-cols-2">
              <FinancialChart title="Segment revenue composition" description={`${sourceCaption}. Bars stack disclosed revenue; lines compare individual segments.`} years={years} series={series("revenue")} unit="USD_millions" stacked onSelect={openMetric} />
              <FinancialChart title="Revenue growth comparison" description={sourceCaption} years={years} series={series("revenue_growth")} unit="percent" fixedPercentageScale={false} onSelect={openMetric} />
              <FinancialChart title="Operating margin trends" description={sourceCaption} years={years} series={series("operating_margin")} unit="percent" defaultType="line" onSelect={openMetric} />
              <Card><CardHeader><CardTitle>How to read segment results</CardTitle><CardDescription>Reported amounts and reproducible calculations.</CardDescription></CardHeader><CardContent className="space-y-4 text-sm leading-7 text-slate-600"><p>Segment revenue, cost of revenue, operating expenses and operating income come from Microsoft’s segment disclosures. Margins and growth are calculated in the backend.</p><p>FY2024 uses the recast composition presented in the FY2026 report. Its growth baseline uses the comparable FY2023 figures in the FY2025 report. Original FY2024 figures remain in Source Inspector and Segment Research.</p><p>Management’s segment allocation policies do not represent standalone subsidiary accounts.</p></CardContent></Card>
            </div>
            {segments.map(segment => financialTable(segment, ["revenue", "cost_of_revenue", "operating_expenses", "operating_income", "operating_margin", "revenue_share"], "performance"))}
          </>}

          {view === "drivers" && <>
            <div className="grid gap-5 xl:grid-cols-2"><FinancialChart title="Contribution to revenue growth" description={sourceCaption} years={years} series={series("growth_contribution_pp")} unit="percentage_points" onSelect={openMetric} />
              <Card><CardHeader><CardTitle>Growth contribution, with a clear denominator</CardTitle><CardDescription>Percentage points and shares answer different questions.</CardDescription></CardHeader><CardContent className="space-y-4 text-sm leading-7 text-slate-600"><p>Contribution in percentage points is each segment’s revenue increase divided by prior consolidated revenue. The three contributions reconcile to consolidated revenue growth.</p><p>Share of the revenue increase divides the segment change by the consolidated change. A contracting segment can have a negative contribution.</p><p>Product growth rates are separate reported disclosures. Azure growth does not disclose Azure’s exact revenue or its dollar contribution to Microsoft’s growth.</p></CardContent></Card></div>
            {segments.map(segment => financialTable(segment, ["revenue_growth", "revenue_growth_amount", "growth_contribution_pp", "growth_contribution_share"], "growth contribution"))}
            <Card className="mt-5 overflow-hidden"><CardHeader><CardTitle>Reported business drivers</CardTitle><CardDescription>Nominal annual growth, as reported. Exact revenue is shown only for a matching disclosed product scope.</CardDescription></CardHeader>
              <div className="mx-5 mb-5 rounded-lg border border-amber-200 bg-amber-50 p-4 text-sm leading-7 text-amber-900">FY2024 Office 365 Commercial and FY2025–FY2026 Microsoft 365 Commercial cloud have different definitions. Gaming is labelled XBOX in FY2026. Acquisition effects are included in reported growth. No absolute amount is inferred from any rate.</div>
              <div className="overflow-x-auto"><table className="statement-table"><caption className="sr-only">Product revenue drivers, reported growth percentages and exact revenue in USD millions.</caption><thead><tr><th scope="col">Reported business scope</th>{years.map(year => <th key={year} scope="col">FY{year}<span>Growth % / exact revenue, USD millions</span></th>)}</tr></thead><tbody>{drivers.map(driver => <tr key={driver.id}><th scope="row"><div className="font-medium text-primary">{driver.name}</div><span className="mt-1 block text-xs text-muted-foreground">Reported Fact</span></th>{years.map(year => {
                const growth = valueOf(driver.growth, year), revenue = valueOf(driver.revenue, year);
                return <td key={year}><button className="font-mono text-base text-blue-700 hover:underline" aria-label={`Inspect ${driver.name} growth FY${year}`} onClick={() => openMetric(driver.growth.id, String(year))}>{metricFormat(growth?.value ?? null, "percent")}</button>
                  {driver.id === "commercial-cloud" && <div className="mt-1 text-xs text-muted-foreground">{year === 2024 ? "Office 365 Commercial" : "Microsoft 365 Commercial cloud"}</div>}
                  {revenue?.value !== null && revenue?.value !== undefined ? <div className="mt-2"><button className="font-mono text-sm text-slate-600 hover:text-blue-700 hover:underline" aria-label={`Inspect ${driver.name} revenue FY${year}`} onClick={() => openMetric(driver.revenue.id, String(year))}>{metricFormat(revenue.value, "USD_millions")} USD million</button></div> : <div className="mt-2 text-xs text-muted-foreground" title={revenue?.unavailable_reason ?? "Exact revenue unavailable"}>Exact revenue unavailable</div>}</td>;
              })}</tr>)}</tbody></table></div>
            </Card>
          </>}

          {view === "efficiency" && <>
            <div className="mb-5 rounded-lg border border-border bg-white p-4 text-sm leading-7 text-muted-foreground">Revenue less cost growth is measured in percentage points. Gross margin excludes operating expenses; the operating expense ratio includes allocated operating expenses. These calculations describe disclosed segment performance, without estimating AI-specific profitability.</div>
            <div className="grid gap-5 xl:grid-cols-2"><FinancialChart title="Revenue less cost growth" description={sourceCaption} years={years} series={series("growth_spread")} unit="percentage_points" defaultType="line" onSelect={openMetric} />
              {segments.map(segment => <FinancialChart key={segment.id} title={`${shortNames[segment.id]} revenue and cost`} description={sourceCaption} years={years} unit="USD_millions" onSelect={openMetric}
                series={["revenue", "cost_of_revenue"].map(measure => ({ id: identifier(segment, measure), name: measure === "revenue" ? "Revenue" : "Cost of revenue", values: years.map(year => valueOf(metricOf(segment, measure), year)?.value ?? null) }))} />)}
            </div>
            {segments.map(segment => financialTable(segment, ["revenue_growth", "cost_growth", "growth_spread", "gross_profit", "gross_margin", "operating_expenses", "expense_ratio", "expense_growth"], "efficiency"))}
          </>}

          {view === "research" && <>
            <div className="mb-5 grid gap-3 md:grid-cols-3">{[
              ["Reported Fact", data.research_status.reported_fact], ["Management Explanation", data.research_status.management_explanation], ["Analyst Interpretation", data.research_status.analyst_interpretation],
            ].map(([title, text]) => <div className="rounded-lg border border-border bg-white p-4" key={title}><div className="text-sm font-semibold text-primary">{title}</div><p className="mt-2 text-sm leading-7 text-muted-foreground">{text}</p></div>)}</div>
            <p className="mb-5 text-sm text-muted-foreground">Management commentary below is for FY{focusYear}{period === "all" ? "; choose a fiscal year to read an earlier period" : ""}. Source verification establishes attribution, not an analyst conclusion.</p>
            {segments.map(segment => <section className="mb-6" key={segment.id} aria-label={`${segment.name} research`}>
              {financialTable(segment, ["revenue", "cost_of_revenue", "operating_expenses", "operating_income"], "reported facts")}
              <details className="mt-4 rounded-lg border border-border bg-white p-5"><summary className="cursor-pointer text-sm font-semibold text-primary">FY{focusYear} management explanations — {segment.name}</summary><div className="mt-4 space-y-3">{segment.evidence.filter(evidence => evidence.fiscal_year === focusYear).map(evidence => <ResearchEvidenceCard key={evidence.id} evidence={evidence} />)}</div></details>
              <details className="mt-4 rounded-lg border border-amber-200 bg-white p-5"><summary className="cursor-pointer text-sm font-semibold text-primary">Original FY2024 disclosure archive — different composition</summary><p className="mt-3 text-sm leading-7 text-muted-foreground">These original figures are not used in the comparable charts. Original segment cost of revenue and operating expenses were not separately disclosed as absolute amounts and remain unavailable.</p>
                <MetricTable metrics={tableMetrics(segment, ["revenue", "cost_of_revenue", "operating_expenses", "operating_income"], true)} years={[2024]} title="Original FY2024 composition" onSelect={id => openMetric(id, "2024")} />
              </details>
            </section>)}
            <div className="rounded-lg border border-dashed border-slate-300 bg-white p-5"><Badge>Analyst Interpretation · Review pending</Badge><p className="mt-3 text-sm leading-7 text-muted-foreground">No researcher-reviewed analyst conclusion has been published for these segments. Reported changes, calculated metrics and management explanations above retain their own evidence labels.</p></div>
          </>}
        </section>
        <SourcePanel metricId={selected} onClose={() => setSelected(null)} period={sourcePeriod ?? period} />
      </>}
  </>;
}
