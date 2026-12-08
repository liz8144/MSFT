import type { Metadata } from "next";
import { AppShell } from "@/components/layout/app-shell";
import "./globals.css";

export const metadata: Metadata = { title: { default: "MSFT Insight | Microsoft Financial Research", template: "%s | MSFT Insight" }, description: "Evidence-based financial intelligence and investment research dedicated to Microsoft." };
export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="en"><body><AppShell>{children}</AppShell></body></html>;
}
