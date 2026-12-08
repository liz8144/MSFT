"use client";

import { createContext, useContext, useEffect, useState } from "react";
import { getApi } from "@/lib/api";
import type { Company } from "@/lib/types";

interface ResearchContextValue {
  period: string; setPeriod: (period: string) => void;
  company: Company | null; companyError: string | null; refreshCompany: () => void;
}
const ResearchContext = createContext<ResearchContextValue | null>(null);

export function ResearchProvider({ children }: { children: React.ReactNode }) {
  const [period, setPeriod] = useState("all");
  const [company, setCompany] = useState<Company | null>(null);
  const [companyError, setCompanyError] = useState<string | null>(null);
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    getApi<Company>("/company", controller.signal).then(result => { setCompany(result.data); setCompanyError(null); }).catch(error => {
      if (error.name !== "AbortError") setCompanyError(error.message);
    });
    return () => controller.abort();
  }, [attempt]);
  return <ResearchContext.Provider value={{ period, setPeriod, company, companyError, refreshCompany: () => setAttempt(value => value + 1) }}>{children}</ResearchContext.Provider>;
}
export function useResearch() {
  const value = useContext(ResearchContext);
  if (!value) throw new Error("ResearchProvider is required");
  return value;
}
