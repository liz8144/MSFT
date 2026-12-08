import type { Metadata } from "next";
import { FinancialDashboard } from "@/components/financials/financial-dashboard";

export const metadata: Metadata = { title: "Balance Sheet" };
export default function Page() { return <FinancialDashboard page="balance-sheet" />; }
