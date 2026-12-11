import { notFound } from "next/navigation";
import { navigation } from "@/lib/navigation";
import { PlaceholderPage } from "@/components/placeholder-page";

export function generateStaticParams() {
  return navigation.filter(item => !["Financials","Overview","Business Analysis"].includes(item.label)).map(item => ({ slug: item.href.slice(1).split("/") }));
}
export default async function ModulePage({ params }: { params: Promise<{ slug: string[] }> }) {
  const { slug } = await params;
  const path = `/${slug.join("/")}`;
  const module = navigation.find(item => item.href === path && !["Financials","Overview","Business Analysis"].includes(item.label));
  if (module) return <PlaceholderPage title={module.label} description={module.description} phase={module.phase} />;
  notFound();
}
