"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState } from "react";
import { BookOpen, Check, ChevronDown, Menu, ShieldCheck } from "lucide-react";
import { navigation } from "@/lib/navigation";
import { cn } from "@/lib/utils";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Sheet, SheetContent, SheetDescription, SheetTitle, SheetTrigger } from "@/components/ui/sheet";
import { ResearchProvider, useResearch } from "./research-context";

function Brand() {
  return <Link href="/overview" className="flex items-center gap-3" aria-label="MSFT Insight home">
    <div className="flex size-10 items-center justify-center rounded-xl bg-primary text-white"><BookOpen className="size-5" strokeWidth={1.8} /></div>
    <div><div className="text-[17px] font-bold tracking-[-0.5px] text-primary">MSFT <span className="font-normal">INSIGHT</span></div><div className="mt-0.5 text-xs tracking-wide text-muted-foreground">Microsoft equity research</div></div>
  </Link>;
}

function SidebarContent({ onNavigate }: { onNavigate?: () => void }) {
  const pathname = usePathname();
  return <div className="flex h-full flex-col">
    <div className="px-6 pb-10 pt-8"><Brand /></div>
    <div className="px-6 pb-3 text-xs font-semibold tracking-[0.12em] text-slate-400">RESEARCH PLATFORM</div>
    <nav className="space-y-1 px-3" aria-label="Main navigation">
      {navigation.map(item => {
        const active = item.label === "Financials" ? pathname.startsWith("/financials") : pathname === item.href;
        return <Link key={item.href} href={item.href} onClick={onNavigate} aria-current={active ? "page" : undefined} className={cn("flex min-h-11 items-center gap-3 rounded-lg px-3 text-sm transition-colors", active ? "bg-blue-50 font-semibold text-blue-700" : "text-slate-600 hover:bg-slate-50 hover:text-slate-950")}>
          <item.icon className="size-[18px] shrink-0" strokeWidth={1.7} /><span>{item.label}</span>{active && <span className="ml-auto h-4 w-0.5 rounded-full bg-blue-600" />}
        </Link>;
      })}
    </nav>
    <div className="mt-auto px-6 pb-6 pt-10"><div className="rounded-lg border border-slate-200 bg-slate-50 p-4"><div className="flex items-center gap-2 text-sm font-medium text-primary"><ShieldCheck className="size-4" /> Evidence first</div><p className="mt-2 text-xs leading-relaxed text-muted-foreground">Financial facts linked to original company disclosures.</p></div><div className="mt-5 flex items-center justify-between text-xs text-slate-400"><span>Financial Intelligence</span><span>v0.2</span></div></div>
  </div>;
}

function CompanyHeader() {
  const { company, companyError, period, setPeriod } = useResearch();
  const [mobileOpen, setMobileOpen] = useState(false);
  return <header className="company-header">
    <div className="flex min-w-0 items-center gap-3">
      <Sheet open={mobileOpen} onOpenChange={setMobileOpen}><SheetTrigger asChild><Button variant="ghost" size="icon" className="lg:hidden" aria-label="Open navigation"><Menu /></Button></SheetTrigger><SheetContent side="left" className="max-w-72 p-0"><SheetTitle className="sr-only">Research navigation</SheetTitle><SheetDescription className="sr-only">Browse the eight research modules.</SheetDescription><SidebarContent onNavigate={() => setMobileOpen(false)} /></SheetContent></Sheet>
      <div className="microsoft-mark" aria-hidden="true"><i /><i /><i /><i /></div>
      <div className="min-w-0"><div className="truncate text-[15px] font-semibold text-primary">{company?.name ?? "Microsoft Corporation"}</div><div className="mt-0.5 text-xs text-muted-foreground">NASDAQ: MSFT <span className="mx-1.5 text-slate-300">/</span> Fiscal year ends June 30</div></div>
    </div>
    <div className="flex flex-wrap items-center justify-end gap-5">
      <div className="hidden text-right xl:block"><div className="text-xs text-muted-foreground">Financial data through</div><div className="mt-0.5 text-sm font-medium">{company ? new Date(`${company.data_as_of}T00:00:00Z`).toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric", timeZone: "UTC" }) : "Unavailable"}</div></div>
      <div className="relative"><label htmlFor="fiscal-period" className="sr-only">Fiscal period</label><select id="fiscal-period" value={period} onChange={e => setPeriod(e.target.value)} disabled={!company} className="h-10 min-w-40 appearance-none rounded-lg border border-border bg-white py-2 pl-3 pr-9 text-sm font-medium text-primary focus:outline-2 focus:outline-blue-500 disabled:opacity-50"><option value="all">{company ? `FY${company.available_fiscal_years[0]}–${company.available_fiscal_years.at(-1)}` : "Loading periods…"}</option>{company?.available_fiscal_years.map(year => <option key={year} value={year}>FY{year}</option>)}</select><ChevronDown className="pointer-events-none absolute right-3 top-3 size-4 text-slate-500" /></div>
    </div>
    {companyError && <div role="status" className="w-full text-xs text-red-700">Company data unavailable. Check the financial data service.</div>}
  </header>;
}

export function AppShell({ children }: { children: React.ReactNode }) {
  return <ResearchProvider><a href="#main-content" className="skip-link">Skip to content</a><aside className="desktop-sidebar"><SidebarContent /></aside><div className="app-body"><CompanyHeader /><main id="main-content" className="main-content">{children}<footer className="page-footer"><span>MSFT Insight <span className="mx-2 text-slate-300">/</span> Microsoft financial intelligence</span><span className="flex items-center gap-1.5"><Check className="size-3.5" /> Reported facts and calculated metrics labeled separately</span></footer></main></div></ResearchProvider>;
}
