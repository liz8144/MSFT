import type { Metadata } from "next";
import { FinancialDashboard } from "@/components/financials/financial-dashboard";

export const metadata: Metadata = { title: "Cash Flow" };
export default function Page() { return <FinancialDashboard page="cash-flow" />; }
