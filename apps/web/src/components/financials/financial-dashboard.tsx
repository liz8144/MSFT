"use client";

import { useEffect, useMemo, useState } from "react";
import { Download, ExternalLink, FileText, Info, LoaderCircle, RefreshCw, ShieldCheck } from "lucide-react";
import { getApi } from "@/lib/api";
import { dashboardConfig, type DashboardPage } from "@/lib/dashboard-config";
import { calculationMetrics, exportMetricsCsv } from "@/lib/financial-data";
import type { DashboardData, Metric } from "@/lib/types";
import { metricFormat, percent } from "@/lib/utils";
import { useResearch } from "@/components/layout/research-context";
import { FinancialTabs } from "@/components/layout/financial-tabs";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { FinancialChart } from "./financial-chart";
import { MetricTable } from "./metric-table";
import { SourcePanel } from "./source-panel";

export function FinancialDashboard({page}:{page:DashboardPage}) {
  const {period,refreshCompany}=useResearch();
  const [data,setData]=useState<DashboardData|null>(null);
  const [loading,setLoading]=useState(true);
  const [error,setError]=useState<string|null>(null);
  const [attempt,setAttempt]=useState(0);
  const [selected,setSelected]=useState<string|null>(null);
  const [sourcePeriod,setSourcePeriod]=useState<string|null>(null);
  const config=dashboardConfig[page];
  useEffect(()=>{
    const controller=new AbortController();
    getApi<DashboardData>("/overview",controller.signal).then(result=>{setData(result.data);setError(null);setLoading(false);}).catch(error=>{if(error.name!=="AbortError"){setError(error.message);setLoading(false);}});
    return()=>controller.abort();
  },[attempt]);
  const computed=useMemo(()=>calculationMetrics(data?.ratios??[]),[data]);
  const all=useMemo(()=>new Map<string,Metric>([...(data?.income.metrics??[]),...(data?.balance_sheet.metrics??[]),...(data?.cash_flow.metrics??[]),...(data?.earnings_quality.metrics??[]),...(data?.highlights.metrics??[]),...computed].map(metric=>[metric.id,metric])),[data,computed]);
  const years=data?.income.fiscal_years.filter(year=>period==="all"||String(year)===period)??[];
  const focusYear=years.at(-1);
  const openMetric=(id:string)=>{setSourcePeriod(null);setSelected(id);};
  const chartSeries=(ids:string[])=>ids.map(id=>({id,name:all.get(id)?.label??id,values:years.map(year=>all.get(id)?.values.find(value=>value.fiscal_year===year)?.value??null)}));
  const tableMetrics=page==="balance-sheet"?data?.balance_sheet.metrics??[]:page==="cash-flow"?data?.cash_flow.metrics??[]:page==="earnings-quality"?data?.earnings_quality.metrics??[]:page==="ratios"?computed.filter(metric=>metric.unit!=="USD_millions"):config.kpis.map(id=>all.get(id)).filter((metric):metric is Metric=>!!metric);
  const exportExtras=page==="balance-sheet"?computed.filter(metric=>["interest_bearing_debt","property_equipment_growth","current_ratio","debt_to_equity"].includes(metric.id)):page==="cash-flow"?computed.filter(metric=>["simplified_fcf","capex_intensity","cash_flow_conversion"].includes(metric.id)):page==="earnings-quality"?computed.filter(metric=>metric.id==="cash_flow_conversion"):page==="overview"?data?.highlights.metrics??[]:[];
  const exportMetrics=[...new Map([...tableMetrics,...exportExtras].map(metric=>[metric.id,metric])).values()];
  const renderKpi=(id:string)=>{
    const metric=all.get(id);
    const value=metric?.values.find(value=>value.fiscal_year===focusYear);
    if(!metric)return null;
    return <Card className="kpi-card" key={id}><CardContent className="p-5"><div className="flex items-start justify-between gap-3"><span className="text-sm text-muted-foreground">{metric.label}</span><span className="shrink-0 text-xs text-slate-400">FY{focusYear}</span></div><button className="mt-3 text-left font-mono text-[27px] font-semibold tracking-[-1px] text-primary hover:text-blue-700" onClick={()=>openMetric(id)} aria-label={`View ${metric.label} details and source`}>{value?.value!==null&&value?.value!==undefined&&metric.unit==="USD_millions"?"$":""}{metricFormat(value?.value??null,metric.unit)}</button><div className="mt-3 flex flex-wrap items-center justify-between gap-2 text-xs text-muted-foreground"><span>{value?.yoy_percent!==null&&value?.yoy_percent!==undefined?`${percent(value.yoy_percent,true)} YoY`:metric.kind==="calculated"?"Backend calculation":"Reported disclosure"}</span><span>{metric.unit==="USD_millions"?"USD millions":metric.unit==="percent"?"Percent":"Times (×)"}</span></div></CardContent></Card>;
  };

  return <><div className="page-heading flex flex-wrap items-end justify-between gap-5"><div><div className="eyebrow">{page==="overview"?"FINANCIAL INTELLIGENCE":"FINANCIAL STATEMENTS"}</div><h1>{config.title}</h1><p>{config.description}</p></div><div className="flex items-center gap-2"><Badge className="bg-white">Annual · FY2024–FY2026</Badge>{data&&!error&&<Button variant="outline" size="sm" onClick={()=>exportMetricsCsv(exportMetrics,years,page)}><Download /> Export CSV</Button>}</div></div>{page!=="overview"&&<FinancialTabs />}
    {loading?<div className="data-state" role="status"><LoaderCircle className="size-6 animate-spin text-blue-600" /><h2>Loading financial intelligence</h2><p>Reading verified disclosures and backend calculations.</p></div>:error?<div className="data-state" role="alert"><Info className="size-7 text-red-600" /><h2>Financial data unavailable</h2><p>{error}</p><Button variant="outline" onClick={()=>{setLoading(true);setAttempt(value=>value+1);refreshCompany();}}><RefreshCw /> Retry data connection</Button></div>:data&&<>
      <div className={`data-provenance ${page==="overview"?"mt-6":""}`}><div className="flex items-start gap-2.5"><ShieldCheck className="mt-0.5 size-4 shrink-0 text-blue-600" /><p><span className="font-medium text-primary">Source-verified financial intelligence.</span> <span className="text-muted-foreground">Latest available report presentation · Historical versions preserved · No estimates</span></p></div></div>
      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">{config.kpis.map(renderKpi)}</div>
      <div className="my-5 flex items-start gap-2 rounded-lg border border-border bg-white p-4 text-xs leading-6 text-muted-foreground"><Info className="mt-1 size-4 shrink-0" /><p>{config.notice}</p></div>
      <div className="grid gap-5 xl:grid-cols-2">{config.charts.map(chart=><FinancialChart key={`${page}-${chart.title}`} title={chart.title} description={`Source: Microsoft annual reports · ${years.map(y=>`FY${y}`).join(" / ")}`} years={years} series={chartSeries(chart.ids)} unit={chart.unit} defaultType={chart.type} onSelect={openMetric} />)}
        {page==="overview"&&<Card><CardHeader><CardTitle>Business growth highlights</CardTitle><CardDescription>Company-reported growth; inspect the source for product definitions.</CardDescription></CardHeader><CardContent className="space-y-4">{data.highlights.metrics.map(metric=>{const value=metric.values.find(value=>value.fiscal_year===focusYear);return <button key={metric.id} className="flex w-full items-center justify-between gap-4 rounded-lg border border-border p-4 text-left hover:border-blue-300 hover:bg-blue-50/30" onClick={()=>openMetric(metric.id)}><div><div className="text-sm font-medium text-primary">{metric.id==="azure_growth_reported"?"Azure & other cloud services":focusYear===2024?"Office 365 Commercial":"Microsoft 365 Commercial cloud"}</div><div className="mt-1 text-xs text-muted-foreground">FY{focusYear} · Reported nominal YoY growth</div></div><span className="font-mono text-2xl font-semibold text-blue-700">{metricFormat(value?.value??null,"percent")}</span></button>;})}<p className="text-xs leading-relaxed text-muted-foreground">FY2024 Office 365 and later Microsoft 365 Commercial cloud use their respective report definitions. Growth rates are not converted into inferred revenue.</p></CardContent></Card>}
      </div>
      {page==="overview"?<Card className="mt-5"><CardHeader><div className="flex items-center justify-between gap-3"><CardTitle>Research insights preview</CardTitle><Badge>Evidence review pending</Badge></div><CardDescription>Research conclusions have not been published. These questions remain open.</CardDescription></CardHeader><CardContent className="grid gap-4 md:grid-cols-2">{[{title:"AI infrastructure investment returns",text:"Can future cash generation support sustained infrastructure investment?"},{title:"Azure growth sustainability",text:"Which operating and competitive factors can sustain cloud growth?"}].map(topic=><div key={topic.title} className="rounded-lg border border-dashed border-slate-300 p-4"><div className="text-sm font-medium text-primary">{topic.title}</div><p className="mt-2 text-sm leading-relaxed text-muted-foreground">{topic.text}</p><div className="mt-3 text-xs text-slate-400">Research pending · No analyst conclusion</div></div>)}</CardContent></Card>:<MetricTable metrics={tableMetrics} years={years} title={page==="ratios"?"Financial ratios & calculation definitions":page==="earnings-quality"?"Reported earnings and company adjustments":`Consolidated ${page==="balance-sheet"?"balance sheet":"cash flow statement"}`} onSelect={openMetric} coreIds={config.coreIds} />}
      {page==="cash-flow"&&<MetricTable metrics={computed.filter(metric=>["simplified_fcf","capex_intensity","cash_flow_conversion"].includes(metric.id))} years={years} title="Cash flow calculations" onSelect={openMetric} />}
      {page==="earnings-quality"&&<><MetricTable metrics={computed.filter(metric=>metric.id==="cash_flow_conversion")} years={years} title="Cash conversion" onSelect={openMetric} /><div className="mt-5 rounded-lg border border-border bg-white p-5 text-sm leading-relaxed text-muted-foreground"><p>Microsoft’s FY2024 original non-GAAP definition addressed severance, hardware impairment and lease consolidation. The FY2026 comparison above instead excludes OpenAI investment effects; the original FY2024 disclosure is retained separately.</p><Button variant="outline" className="mt-3" onClick={()=>{setSourcePeriod("2024");setSelected("adjusted_net_income_legacy");}}><FileText /> Inspect original FY2024 adjustment basis</Button></div></>}
      <div className="mt-6 flex flex-wrap items-center justify-between gap-3 text-xs text-muted-foreground"><span>Fiscal years, not calendar years · Click metrics to inspect data and calculations</span><div className="flex flex-wrap gap-3">{data.highlights.metrics[0]?.values.map(value=>value.source&&<a key={value.fiscal_year} href={value.source.url} target="_blank" rel="noreferrer" className="flex items-center gap-1 text-blue-700 hover:underline">FY{value.fiscal_year} report <ExternalLink className="size-3" /></a>)}</div></div>
      <SourcePanel metricId={selected} onClose={()=>setSelected(null)} period={sourcePeriod??period} />
    </>}
  </>;
}
