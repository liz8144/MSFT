"use client";

import { useEffect, useRef, useState } from "react";
import { init, use, type ComposeOption } from "echarts/core";
import { BarChart, LineChart, type BarSeriesOption, type LineSeriesOption } from "echarts/charts";
import { GridComponent, TooltipComponent, LegendComponent, AriaComponent, type GridComponentOption, type TooltipComponentOption, type LegendComponentOption } from "echarts/components";
import { SVGRenderer } from "echarts/renderers";
import type { Calculation, Statement } from "@/lib/types";

use([BarChart, LineChart, GridComponent, TooltipComponent, LegendComponent, AriaComponent, SVGRenderer]);
type Option = ComposeOption<BarSeriesOption | LineSeriesOption | GridComponentOption | TooltipComponentOption | LegendComponentOption>;

export function TrendChart({ statement, ratios, type }: { statement: Statement; ratios: Calculation[]; type: "performance" | "margins" }) {
  const ref = useRef<HTMLDivElement>(null);
  const [error, setError] = useState(false);
  useEffect(() => {
    if (!ref.current) return;
    let chart: ReturnType<typeof init> | undefined;
    let observer: ResizeObserver | undefined;
    try {
      chart = init(ref.current, undefined, { renderer: "svg" });
      const colors = ["#2563EB", "#102341", "#0D9488"];
      const definitions = type === "performance"
        ? [{ id: "revenue", name: "Revenue" }, { id: "operating_income", name: "Operating income" }]
        : [{ id: "gross_margin", name: "Gross margin" }, { id: "operating_margin", name: "Operating margin" }, { id: "net_margin", name: "Net margin" }];
      const option: Option = {
        color: colors,
        textStyle: { fontFamily: "Arial, sans-serif", fontSize: 12, color: "#64748B" },
        aria: { enabled: true },
        animationDuration: 350,
        tooltip: { trigger: "axis", confine: true, backgroundColor: "#FFFFFF", borderColor: "#E2E8F0", textStyle: { color: "#0F172A", fontSize: 13 }, valueFormatter: value => value === null ? "Unavailable" : `${new Intl.NumberFormat("en-US", { maximumFractionDigits: 1 }).format(Number(value))}${type === "margins" ? "%" : " million USD"}` },
        legend: { bottom: 0, left: "center", icon: "roundRect", itemWidth: 10, itemHeight: 8, itemGap: 18, textStyle: { fontSize: 12, color: "#475569" } },
        grid: { left: type === "performance" ? 65 : 44, right: 18, top: 22, bottom: 56 },
        xAxis: { type: "category", data: statement.fiscal_years.map(year => `FY${year}`), axisLine: { lineStyle: { color: "#E2E8F0" } }, axisTick: { show: false }, axisLabel: { margin: 14, color: "#64748B", fontSize: 12 } },
        yAxis: { type: "value", min: 0, ...(type === "margins" ? { max: 100, interval: 25 } : {}), axisLabel: { formatter: value => type === "margins" ? `${value}%` : new Intl.NumberFormat("en-US", { notation: "compact", maximumFractionDigits: 0 }).format(value), color: "#94A3B8" }, splitLine: { lineStyle: { color: "#EEF2F6", type: "dashed" } } },
        series: definitions.map(def => ({
          name: def.name, type: type === "performance" ? "bar" : "line",
          data: statement.fiscal_years.map(year => type === "performance" ? statement.metrics.find(metric => metric.id === def.id)?.values.find(value => value.fiscal_year === year)?.value ?? null : ratios.find(ratio => ratio.id === def.id && ratio.fiscal_year === year)?.value ?? null),
          ...(type === "performance" ? { barMaxWidth: 34, barGap: "25%", itemStyle: { borderRadius: [4, 4, 0, 0] } } : { symbol: "circle", symbolSize: 7, lineStyle: { width: 2.5 }, connectNulls: false }),
        })) as (BarSeriesOption | LineSeriesOption)[],
      };
      chart.setOption(option);
      observer = new ResizeObserver(() => chart?.resize());
      observer.observe(ref.current);
    } catch { setError(true); }
    return () => { observer?.disconnect(); chart?.dispose(); };
  }, [statement, ratios, type]);
  return <>{error && <p role="status" className="p-4 text-sm text-muted-foreground">Chart unavailable. All underlying values remain available in the statement below.</p>}<div ref={ref} className="h-[270px] w-full" role="img" aria-label={type === "performance" ? "Annual revenue and operating income trend, in USD millions. Exact values are in the table below." : "Annual gross, operating and net profit margins. Calculated by the financial data service."} /></>;
}
