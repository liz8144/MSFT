import Link from "next/link";
import { Button } from "@/components/ui/button";
export default function NotFound() { return <div className="empty-state"><h1 className="text-2xl font-semibold">Page not found</h1><p className="my-4 text-muted-foreground">Choose a research module from the navigation.</p><Button asChild><Link href="/financials/income-statement">Open income statement</Link></Button></div>; }
