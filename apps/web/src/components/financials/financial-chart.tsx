"use client";

import { useEffect, useRef, useState } from "react";
import { init, use, type EChartsCoreOption } from "echarts/core";
import { BarChart, LineChart } from "echarts/charts";
import { AriaComponent, GridComponent, LegendComponent, TooltipComponent } from "echarts/components";
import { SVGRenderer } from "echarts/renderers";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { metricFormat, cn } from "@/lib/utils";

use([BarChart,LineChart,AriaComponent,GridComponent,LegendComponent,TooltipComponent,SVGRenderer]);
export interface ChartSeries {id:string; name:string; values:(number|null)[];}

export function FinancialChart({title,description,years,series,unit,onSelect,defaultType="bar",stacked=false,fixedPercentageScale=true}: {
  title:string;description:string;years:number[];series:ChartSeries[];unit:string;
  onSelect:(id:string)=>void;defaultType?:"bar"|"line";
  stacked?:boolean;fixedPercentageScale?:boolean;
}) {
  const element=useRef<HTMLDivElement>(null);
  const callback=useRef(onSelect); callback.current=onSelect;
  const [type,setType]=useState(defaultType);
  const [error,setError]=useState(false);
  const signature=JSON.stringify({years,series,unit,stacked,fixedPercentageScale});
  useEffect(()=>{
    if(!element.current)return;
    const chart=init(element.current,undefined,{renderer:"svg"});
    const data=JSON.parse(signature) as {years:number[];series:ChartSeries[];unit:string;stacked:boolean;fixedPercentageScale:boolean};
    try {
      const option:EChartsCoreOption={
        color:["#2563EB","#102341","#0D9488","#D97706"],
        aria:{enabled:true,label:{description:`${title}. ${data.unit}. ${data.series.map(series=>`${series.name}: ${series.values.map((value,index)=>`FY${data.years[index]} ${metricFormat(value,data.unit)}`).join(", ")}`).join(". ")}. Data and sources are available below.`}},animationDuration:200,
        textStyle:{fontFamily:"Arial, sans-serif",fontSize:12},
        grid:{left:data.unit==="USD_millions"?66:48,right:20,top:20,bottom:62},
        legend:{bottom:0,itemWidth:10,itemHeight:8,itemGap:14,textStyle:{color:"#64748B",fontSize:12}},
        tooltip:{trigger:"axis",confine:true,valueFormatter:(value:unknown)=>typeof value!=="number"||!Number.isFinite(value)?"Unavailable":`${metricFormat(value,data.unit)} ${data.unit==="USD_millions"?"USD million":""}`},
        xAxis:{type:"category",data:data.years.map(year=>`FY${year}`),axisTick:{show:false},axisLine:{lineStyle:{color:"#E2E8F0"}},axisLabel:{color:"#64748B",margin:14}},
        yAxis:{type:"value",min:(extent:{min:number})=>Math.min(0,extent.min),...(data.fixedPercentageScale&&data.unit==="percent"&&data.series.every(s=>s.values.every(v=>v===null||v>=0&&v<=100))?{max:100}:{}),
          axisLabel:{color:"#94A3B8",formatter:(value:number)=>data.unit==="USD_millions"?new Intl.NumberFormat("en-US",{notation:"compact"}).format(value):`${value}${data.unit==="percent"?"%":data.unit==="multiple"?"×":data.unit==="percentage_points"?" pp":""}`},splitLine:{lineStyle:{type:"dashed",color:"#EEF2F6"}}},
        series:data.series.map(s=>({name:s.name,type,data:s.values,stack:data.stacked&&type==="bar"?"segments":undefined,barMaxWidth:32,symbol:"circle",symbolSize:7,connectNulls:false,itemStyle:{borderRadius:type==="bar"?[3,3,0,0]:undefined},lineStyle:{width:2.5}}))
      };
      chart.setOption(option);
      chart.on("click",(params:unknown)=>{const index=(params as {seriesIndex?:number}).seriesIndex;if(index!==undefined&&data.series[index])callback.current(data.series[index].id);});
      chart.getZr().setCursorStyle("pointer");
      const observer=new ResizeObserver(()=>chart.resize()); observer.observe(element.current);
      return ()=>{observer.disconnect();chart.dispose();};
    }catch{setError(true);chart.dispose();}
  },[signature,type]);
  return <Card><CardHeader><div className="flex flex-wrap items-start justify-between gap-3"><div><CardTitle>{title}</CardTitle><CardDescription>{description}</CardDescription></div><div className="flex rounded-md bg-slate-100 p-0.5" role="group" aria-label={`${title} chart type`}>{(["bar","line"] as const).map(value=><button key={value} aria-pressed={type===value} onClick={()=>setType(value)} className={cn("rounded px-2 py-1 text-xs",type===value?"bg-white text-primary shadow-sm":"text-muted-foreground")}>{value==="bar"?"Bars":"Lines"}</button>)}</div></div></CardHeader><CardContent className="px-3 pb-4"><div className="px-3 text-xs text-muted-foreground">{unit==="USD_millions"?"USD millions":unit==="percent"?"Percent":unit==="percentage_points"?"Percentage points":"Times (×)"} · Click a data point for evidence</div>{error?<p role="status" className="p-6 text-sm">Chart unavailable. Use the data table below.</p>:<div ref={element} className="h-[260px] w-full" role="img" aria-label={`${title}. ${unit}. ${years.map(y=>`FY${y}`).join(", ")}. Data and sources available below.`} />}
      <details className="mt-2 px-3 text-xs text-muted-foreground"><summary className="cursor-pointer">Chart data and sources</summary><div className="overflow-x-auto"><table className="mt-3 w-full text-left"><caption className="sr-only">{title}, {unit}</caption><thead><tr><th>Metric</th>{years.map(year=><th className="px-2" key={year}>FY{year}</th>)}</tr></thead><tbody>{series.map(s=><tr key={s.id}><th className="py-2 font-normal"><button className="text-left text-blue-700 hover:underline" onClick={()=>onSelect(s.id)}>{s.name}</button></th>{s.values.map((value,index)=><td className="px-2 font-mono" key={years[index]}>{metricFormat(value,unit)}</td>)}</tr>)}</tbody></table></div></details>
    </CardContent></Card>;
}
