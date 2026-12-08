import Link from "next/link";
import { Layers3, ChartNoAxesCombined } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { FinancialTabs } from "@/components/layout/financial-tabs";

export function PlaceholderPage({ title, description, phase, financial = false }: { title: string; description: string; phase: number; financial?: boolean }) {
  return <><div className="page-heading"><div className="eyebrow">{financial ? "FINANCIAL STATEMENTS" : "MICROSOFT RESEARCH"}</div><h1>{title}</h1><p>{description}</p></div>{financial && <FinancialTabs />}<section className="empty-state"><div className="mb-6 flex size-16 items-center justify-center rounded-2xl border border-blue-100 bg-blue-50 text-blue-600"><Layers3 className="size-7" strokeWidth={1.4} /></div><Badge>Planned · Phase {phase}</Badge><h2 className="mt-5 text-xl font-semibold text-primary">This research module is taking shape</h2><p className="mx-auto mt-3 max-w-md text-sm leading-7 text-muted-foreground">This page is not implemented in Project Foundation. Financial content will appear once its data and calculations have been verified.</p><Button asChild className="mt-7"><Link href="/financials/income-statement"><ChartNoAxesCombined /> Explore the income statement</Link></Button></section></>;
}
