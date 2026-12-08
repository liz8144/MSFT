import type { Metadata } from "next";
import { IncomeStatement } from "@/components/financials/income-statement";

export const metadata: Metadata = { title: "Income Statement" };
export default function IncomeStatementPage() { return <IncomeStatement />; }
