export interface ApiResponse<T> {
  data: T;
  meta: { status: "available" | "unavailable"; unit: string; currency: string; accounting_standard: string; period_type: string; dataset_version: string; presentation: string; message: string | null };
}
export interface Company {
  id: string; name: string; ticker: string; exchange: string; cik: string;
  fiscal_year_end: string; available_fiscal_years: number[]; data_as_of: string;
}
export interface Source {
  fact_id: number; metric_id: string; fiscal_year: number; period_start: string; period_end: string;
  value: number; reported_value: number; currency: string; unit: string; period_type: string;
  accounting_standard: string; filing_id: string; title: string; url: string; sec_url: string;
  location: string; accounting_concept: string; version: string; reported_at: string;
  verified_at: string; verification_status: string; normalization: string;
  local_document_url: string | null; document_sha256: string | null;
  evidence_location: string | null; excerpt: string | null; note: string | null;
}
export interface PeriodValue {
  fiscal_year: number; period_start: string; period_end: string; value: number | null;
  yoy_percent: number | null; yoy_unavailable_reason: string | null;
  percent_of_revenue: number | null; source: Source | null;
  yoy_input_fact_ids: number[]; revenue_input_fact_id: number | null;
  inputs: Source[]; versions: Source[]; unavailable_reason: string | null; notes: string | null;
}
export interface Metric {
  id: string; label: string; definition: string; statement: string; kind: "reported" | "calculated"; values: PeriodValue[];
  unit: string; formula: string | null; category: string | null;
}
export interface Statement {
  fiscal_years: number[]; metrics: Metric[]; yoy_formula: string; revenue_share_formula: string;
}
export interface Calculation {
  id: string; label: string; fiscal_year: number; value: number | null;
  unit: string; kind: "calculated"; formula: string; input_fact_ids: number[];
  definition: string; category: string; inputs: Source[]; unavailable_reason: string | null;
  notes: string | null; period_start: string; period_end: string; yoy_percent: number | null;
}

export interface DashboardData {
  income: Statement; balance_sheet: Statement; cash_flow: Statement;
  earnings_quality: Statement; ratios: Calculation[]; highlights: Statement;
}
