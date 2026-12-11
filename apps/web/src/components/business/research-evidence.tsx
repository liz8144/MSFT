import { Download, ExternalLink, FileText } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import type { ResearchEvidence } from "@/lib/types";

const labels = {
  reported_fact: "Reported Fact",
  management_explanation: "Management Explanation",
  analyst_interpretation: "Analyst Interpretation",
};

export function ResearchEvidenceCard({ evidence }: { evidence: ResearchEvidence }) {
  const historical = evidence.classification_basis === "fy2024-original";
  return <article className="rounded-lg border border-border bg-white p-4">
    <div className="flex flex-wrap items-center gap-2">
      <Badge className="bg-slate-50">{labels[evidence.evidence_type]}</Badge>
      <span className="text-xs text-muted-foreground">FY{evidence.fiscal_year} · {evidence.title}</span>
    </div>
    {historical && <p className="mt-3 text-sm font-medium text-amber-800">Original FY2024 composition. Historical context; not a direct explanation of recast segment changes.</p>}
    <blockquote className="mt-3 border-l-2 border-blue-200 pl-3 text-sm leading-7 text-slate-600">{evidence.text}</blockquote>
    <details className="mt-3 text-xs leading-6 text-muted-foreground">
      <summary className="flex cursor-pointer items-center gap-2 font-medium text-blue-700"><FileText className="size-3.5" /> Evidence record</summary>
      <dl className="source-details mt-3"><dt>Report version</dt><dd>{evidence.source.version}</dd><dt>Location</dt><dd>{evidence.source.location}</dd><dt>Scope</dt><dd>{evidence.comparability_note}</dd><dt>Review status</dt><dd>Source verified · {evidence.source.verified_at}. Attribution is not researcher approval of a conclusion.</dd><dt>Document SHA256</dt><dd className="break-all">{evidence.source.document_sha256}</dd></dl>
    </details>
    <div className="mt-3 flex flex-wrap gap-4 text-xs">
      <a className="inline-flex items-center gap-1 text-blue-700 hover:underline" href={evidence.source.url} target="_blank" rel="noreferrer">Official annual report <ExternalLink className="size-3" /></a>
      <a className="inline-flex items-center gap-1 text-blue-700 hover:underline" href={evidence.source.local_document_url}><Download className="size-3" /> Source DOCX</a>
    </div>
  </article>;
}
