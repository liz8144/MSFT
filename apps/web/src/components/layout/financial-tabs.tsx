"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { financialTabs } from "@/lib/navigation";
import { cn } from "@/lib/utils";

export function FinancialTabs() {
  const pathname = usePathname();
  return <nav aria-label="Financial statements" className="financial-tabs">{financialTabs.map(tab => <Link key={tab.href} href={tab.href} aria-current={pathname === tab.href ? "page" : undefined} className={cn("whitespace-nowrap border-b-2 px-1 pb-3 pt-1 text-sm font-medium", pathname === tab.href ? "border-blue-600 text-blue-700" : "border-transparent text-muted-foreground hover:text-primary")}>{tab.label}</Link>)}</nav>;
}
