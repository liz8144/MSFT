"use client";

import { useCallback, useEffect, useState } from "react";
import { ArrowDownRight, ArrowUpRight, Download, ExternalLink, FileText, Info, LoaderCircle, RefreshCw, ShieldCheck } from "lucide-react";
import { useResearch } from "@/components/layout/research-context";
import { FinancialTabs } from "@/components/layout/financial-tabs";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { getApi } from "@/lib/api";
import type { Calculation, Metric, Statement } from "@/lib/types";
import { cn, money, percent } from "@/lib/utils";
import { TrendChart } from "./trend-chart";
import { SourcePanel } from "./source-panel";

function Growth({ value, reason }: { value: number | null; reason?: string | null }) {
  return <span title={reason ?? "Year-over-year change"} className={cn("inline-flex items-center gap-1 text-xs font-medium", value === null ? "text-slate-400" : value >= 0 ? "text-green-700" : "text-red-600")}>{value !== null && (value >= 0 ? <ArrowUpRight className="size-3.5" /> : <ArrowDownRight className="size-3.5" />)}{value === null ? "YoY unavailable" : `${percent(value, true)} YoY`}</span>;
}

function downloadCsv(statement: Statement, years: number[]) {
  const columns = ["metric", "fiscal_year", "period_start", "period_end", "reported_value", "currency", "unit", "yoy_percent", "percent_of_revenue", "source_url", "source_location", "source_version"];
  const rows = statement.metrics.flatMap(metric => metric.values.filter(value => years.includes(value.fiscal_year)).map(value => [metric.label, value.fiscal_year, value.period_start, value.period_end, value.value ?? "", value.source?.currency ?? "", value.source?.unit ?? "", value.yoy_percent ?? "", value.percent_of_revenue ?? "", value.source?.url ?? "", value.source?.location ?? "", value.source?.version ?? ""]));
  const csv = [columns, ...rows].map(row => row.map(value => `"${String(value).replaceAll('"', '""')}"`).join(",")).join("\r\n");
  const url = URL.createObjectURL(new Blob([csv], { type: "text/csv;charset=utf-8;" }));
  const link = document.createElement("a"); link.href = url; link.download = `MSFT-income-statement-${years.join("-")}.csv`; link.click(); URL.revokeObjectURL(url);
}

export function IncomeStatement() {
  const { period, refreshCompany } = useResearch();
  const [statement, setStatement] = useState<Statement | null>(null);
  const [ratios, setRatios] = useState<Calculation[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [attempt, setAttempt] = useState(0);
  const [display, setDisplay] = useState<"amount" | "share">("amount");
  const [selectedMetric, setSelectedMetric] = useState<string | null>(null);
  const closeSource = useCallback(() => setSelectedMetric(null), []);
  useEffect(() => {
    const controller = new AbortController();
    Promise.all([getApi<Statement>("/financials/income-statement", controller.signal), getApi<Calculation[]>("/financials/ratios", controller.signal)]).then(([income, ratios]) => {
      setStatement(income.data); setRatios(ratios.data); setError(null); setLoading(false);
    }).catch(error => { if (error.name !== "AbortError") { setError(error.message); setLoading(false); } });
    return () => controller.abort();
  }, [attempt]);
  const years = statement?.fiscal_years.filter(year => period === "all" || String(year) === period) ?? [];
  const focusYear = years.at(-1);
  const metricValue = (metric: Metric) => metric.values.find(value => value.fiscal_year === focusYear);
  const highlights = statement?.metrics.filter(metric => ["revenue", "operating_income", "net_income"].includes(metric.id)) ?? [];
  const reportUrl = statement?.metrics[0]?.values[0]?.source?.url;

  return <>
    <div className="page-heading flex flex-wrap items-end justify-between gap-5"><div><div className="eyebrow">FINANCIAL STATEMENTS</div><h1>Income Statement</h1><p>Understand the earnings behind Microsoft’s growth.</p></div><div className="flex items-center gap-2"><Badge className="bg-white">Annual · US GAAP</Badge>{statement && <Button variant="outline" size="sm" onClick={() => downloadCsv(statement, years)}><Download /> Export CSV</Button>}</div></div>
    <FinancialTabs />
    {loading ? <div className="data-state" role="status"><LoaderCircle className="size-6 animate-spin text-blue-600" /><h2>Loading financial statements</h2><p>Reading reported data and verified calculations.</p></div> : error ? <div className="data-state" role="alert"><Info className="size-7 text-red-600" /><h2>Financial data unavailable</h2><p>{error}</p><Button variant="outline" onClick={() => { setLoading(true); setAttempt(value => value + 1); refreshCompany(); }}><RefreshCw /> Retry data connection</Button></div> : statement && <>
      <div className="data-provenance"><div className="flex items-start gap-2.5"><ShieldCheck className="mt-0.5 size-4 shrink-0 text-blue-600" /><p><span className="font-medium text-primary">Original disclosures. Traceable numbers.</span> <span className="text-muted-foreground">FY2026 annual report · Three-year comparative presentation · USD millions</span></p></div>{reportUrl && <a href={reportUrl} target="_blank" rel="noreferrer" className="flex shrink-0 items-center gap-1.5 text-xs font-medium text-blue-700 hover:underline">View annual report <ExternalLink className="size-3.5" /></a>}</div>
      <div className="grid gap-4 md:grid-cols-3">{highlights.map(metric => {
        const value = metricValue(metric);
        return <Card key={metric.id} className="kpi-card"><CardContent className="p-5"><div className="flex items-center justify-between"><span className="text-sm text-muted-foreground">{metric.label}</span><span className="text-xs text-slate-400">FY{focusYear}</span></div><button onClick={() => setSelectedMetric(metric.id)} className="mt-3 text-left font-mono text-[30px] font-semibold tracking-[-1.5px] text-primary hover:text-blue-700 focus-visible:rounded focus-visible:outline-2 focus-visible:outline-blue-600" aria-label={`View ${metric.label} details and source`}>${money(value?.value ?? null)}</button><div className="mt-3 flex items-center justify-between gap-2"><Growth value={value?.yoy_percent ?? null} reason={value?.yoy_unavailable_reason} /><span className="text-xs text-slate-400">USD millions</span></div></CardContent></Card>;
      })}</div>
      <div className="mt-5 grid gap-5 xl:grid-cols-2"><Card><CardHeader><div className="flex items-start justify-between gap-4"><div><CardTitle>Revenue & operating income</CardTitle><CardDescription>Historical context · FY2024–FY2026</CardDescription></div><span className="pt-1 text-xs text-muted-foreground">USD millions</span></div></CardHeader><CardContent className="px-3 pb-4"><TrendChart statement={statement} ratios={ratios} type="performance" /></CardContent></Card><Card><CardHeader><div className="flex items-start justify-between gap-3"><div><CardTitle>Profitability margins</CardTitle><CardDescription>Calculated from reported income and revenue</CardDescription></div><Badge className="text-[11px]">Calculated</Badge></div></CardHeader><CardContent className="px-3 pb-4"><TrendChart statement={statement} ratios={ratios} type="margins" /><details className="mt-2 px-3 text-xs text-muted-foreground"><summary className="cursor-pointer">View accessible margin data and formulas</summary><table className="mt-3 w-full text-left"><caption className="sr-only">Backend-calculated profit margins</caption><thead><tr><th>Metric</th><th>Fiscal year</th><th>Margin</th></tr></thead><tbody>{ratios.filter(ratio => ["gross_margin","operating_margin","net_margin"].includes(ratio.id)).map(ratio => <tr key={`${ratio.id}-${ratio.fiscal_year}`}><th className="py-1 font-normal" title={ratio.formula}>{ratio.label}</th><td>FY{ratio.fiscal_year}</td><td>{percent(ratio.value)}</td></tr>)}</tbody></table><p className="mt-2">Each margin = corresponding profit / revenue × 100.</p></details></CardContent></Card></div>
      <Card className="mt-5 overflow-hidden"><CardHeader className="flex flex-wrap items-center justify-between gap-4 border-b border-border pb-5"><div><CardTitle>Consolidated income statement</CardTitle><CardDescription>Year ended June 30 · Click a line item to inspect its source.</CardDescription></div><div className="flex rounded-lg bg-slate-100 p-1" role="group" aria-label="Statement display"><button onClick={() => setDisplay("amount")} aria-pressed={display === "amount"} className={cn("rounded-md px-3 py-1.5 text-xs font-medium", display === "amount" ? "bg-white text-primary shadow-sm" : "text-muted-foreground")}>USD millions</button><button onClick={() => setDisplay("share")} aria-pressed={display === "share"} className={cn("rounded-md px-3 py-1.5 text-xs font-medium", display === "share" ? "bg-white text-primary shadow-sm" : "text-muted-foreground")}>% of revenue</button></div></CardHeader>
        <div className="overflow-x-auto"><table className="statement-table"><caption className="sr-only">Microsoft consolidated income statement in {display === "amount" ? "USD millions" : "percent of revenue"}, {years.map(year => `FY${year}`).join(", ")}. YoY figures are calculated by the backend.</caption><thead><tr><th scope="col">Financial metric</th>{years.map(year => <th scope="col" key={year}>FY{year}<span>Jul {year - 1} – Jun {year}</span></th>)}</tr></thead><tbody>{statement.metrics.map(metric => <tr key={metric.id} className={cn(["revenue", "gross_profit", "operating_income", "net_income"].includes(metric.id) && "total-row")}><th scope="row"><button onClick={() => setSelectedMetric(metric.id)} className="group inline-flex items-center gap-2 text-left hover:text-blue-700 focus-visible:rounded focus-visible:outline-2 focus-visible:outline-blue-600">{metric.label}<FileText className="size-3.5 shrink-0 text-slate-300 group-hover:text-blue-600" /></button></th>{years.map(year => { const value = metric.values.find(value => value.fiscal_year === year); return <td key={year}><div className="font-mono text-sm tabular-nums">{display === "amount" ? money(value?.value ?? null) : percent(value?.percent_of_revenue ?? null)}</div><div className="mt-1"><Growth value={value?.yoy_percent ?? null} reason={value?.yoy_unavailable_reason} /></div></td>; })}</tr>)}</tbody></table></div>
        <div className="flex items-start gap-2 border-t border-border bg-slate-50/60 px-6 py-4 text-xs leading-relaxed text-muted-foreground"><Info className="mt-0.5 size-3.5 shrink-0" /><p>Amounts are reported under US GAAP. YoY and revenue shares are calculated metrics. FY2024 revenue growth uses the verified FY2023 baseline; other missing baselines remain unavailable. Percentage growth is not shown for non-positive prior values.</p></div>
      </Card>
      <div className="mt-5 flex flex-wrap items-center justify-between gap-3 text-xs text-muted-foreground"><span className="flex items-center gap-2"><FileText className="size-3.5" /> Source: Microsoft FY2026 Annual Report · Income Statements</span><span>Fiscal years, not calendar years</span></div>
      <SourcePanel metricId={selectedMetric} onClose={closeSource} period={period} formulas={statement} />
    </>}
  </>;
}
