import type { Metadata } from "next";
import { FinancialDashboard } from "@/components/financials/financial-dashboard";

export const metadata: Metadata = { title: "Earnings Quality" };
export default function Page() { return <FinancialDashboard page="earnings-quality" />; }
