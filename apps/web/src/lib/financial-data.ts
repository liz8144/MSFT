import type { Calculation, Metric } from "./types";

// Transform API shapes for presentation; all numerical results are calculated by FastAPI.
export function calculationMetrics(rows: Calculation[]): Metric[] {
  const groups = new Map<string, Metric>();
  for (const row of rows) {
    if (!groups.has(row.id)) groups.set(row.id, { id:row.id, label:row.label, definition:row.definition,
      statement:"Calculated Metrics", kind:"calculated", unit:row.unit, formula:row.formula, category:row.category, values:[] });
    groups.get(row.id)!.values.push({ fiscal_year:row.fiscal_year, period_start:row.period_start, period_end:row.period_end,
      value:row.value, yoy_percent:row.yoy_percent, yoy_unavailable_reason:null, percent_of_revenue:null,
      source:null, yoy_input_fact_ids:[], revenue_input_fact_id:null, inputs:row.inputs, versions:[],
      unavailable_reason:row.unavailable_reason, notes:row.notes });
  }
  return [...groups.values()];
}

export function exportMetricsCsv(metrics: Metric[], years: number[], name: string, businessEvidence = false) {
  const columns = ["metric","kind","fiscal_year","period_start","period_end","value","reported_value","normalization","unit","currency","yoy_percent","formula","source_urls","source_locations","source_versions","input_fact_ids","unavailable_reason"];
  if (businessEvidence) columns.push("classification_basis","source_fact_types","evidence_type","management_evidence_ids");
  const rows = metrics.flatMap(metric => metric.values.filter(value => years.includes(value.fiscal_year)).map(value => {
    const sources = value.source ? [value.source] : value.inputs;
    return [metric.label,metric.kind,value.fiscal_year,value.period_start,value.period_end,value.value ?? "",value.source?.reported_value??"",value.source?.normalization??"",metric.unit,metric.unit==="USD_millions"?"USD":"not_applicable",
      value.yoy_percent ?? "",metric.formula ?? "",sources.map(source=>source.url).join("; "),
      sources.map(source=>source.evidence_location ?? source.location).join("; "),sources.map(source=>source.version).join("; "),
      sources.map(source=>source.fact_id).join("; "),value.unavailable_reason ?? "",
      ...(businessEvidence ? [Array.from(new Set(sources.map(source=>source.classification_basis).filter(Boolean))).join("; "),
        sources.map(source=>source.fact_type).join("; "),metric.kind==="reported"?"Reported Fact":"Calculated from reported facts",
        metric.research_evidence?.filter(evidence=>evidence.fiscal_year===value.fiscal_year).map(evidence=>evidence.id).join("; ")??""] : [])];
  }));
  const csv = [columns,...rows].map(row=>row.map(value=>`"${String(value).replaceAll('"','""')}"`).join(",")).join("\r\n");
  const url=URL.createObjectURL(new Blob([csv],{type:"text/csv;charset=utf-8;"}));
  const link=document.createElement("a"); link.href=url; link.download=`MSFT-${name}-${years.join("-")}.csv`; link.click();
  setTimeout(()=>URL.revokeObjectURL(url),1000);
}
