"""Extract versioned segment disclosures and MD&A evidence without changing prior seeds."""
import hashlib
import json
import re

from app.ingestion import ROOT, REPORT_IDS, SOURCE_DIR, numbers, read_docx

MANIFEST = ROOT / "data" / "msft_phase3.json"
CURRENT_BASIS = "fy2025-composition"
ORIGINAL_BASIS = "fy2024-original"
SEGMENTS = {
    "productivity-business-processes": "Productivity and Business Processes",
    "intelligent-cloud": "Intelligent Cloud",
    "more-personal-computing": "More Personal Computing",
}
MEASURES = {
    "revenue": "Revenue", "cost_of_revenue": "Cost of revenue",
    "operating_expenses": "Operating expenses", "operating_income": "Operating income",
}
DRIVERS = {
    "azure": ("Azure and other cloud services", "intelligent-cloud"),
    "commercial-cloud": ("Commercial productivity cloud", "productivity-business-processes"),
    "linkedin": ("LinkedIn", "productivity-business-processes"),
    "dynamics365": ("Dynamics 365", "productivity-business-processes"),
    "xbox": ("Xbox / Gaming", "more-personal-computing"),
    "xbox-content": ("Xbox content and services", "more-personal-computing"),
    "xbox-hardware": ("Xbox hardware", "more-personal-computing"),
    "search-ex-tac": ("Search advertising excluding TAC", "more-personal-computing"),
}


def basis_note(basis):
    return ("FY2024 original composition; not comparable with the FY2025 composition. "
            "Original FY2024 MD&A is context only for recast figures." if basis == ORIGINAL_BASIS else
            "FY2025 segment composition, including recast prior periods; comparable within this basis.")


def segment_id(key, basis):
    return f"{key}-fy2024-original" if basis == ORIGINAL_BASIS else f"{key}-fy2026"


def segment_table(table, report_year):
    """Support the old metric-first and the newer segment-first table layouts."""
    rows = table["rows"]
    header = next(row for row in rows if any(c.startswith("Year Ended June 30") for c in row) or any(c.startswith("(In millions, except percentages)") for c in row))
    years = [int(n) for n in re.findall(r"\b20\d{2}\b", " ".join(header))]
    if not years:
        raise ValueError(f"Missing fiscal columns in segment table {report_year}/{table['index']}")
    names = {name: key for key, name in SEGMENTS.items()}
    labels = {label.lower(): key for key, label in MEASURES.items()}
    group = measure = None
    result = []
    totals = {}
    for row_index, row in enumerate(rows, 1):
        if not row:
            continue
        label = row[0]
        amounts = numbers(row[1:])
        if label in names and not amounts:
            group = names[label]
        elif label.lower() in labels and not amounts:
            measure = labels[label.lower()]
        elif report_year == 2024 and label in names and measure:
            result.extend((names[label], measure, year, value, row_index, row) for year, value in zip(years, amounts[:len(years)]) if year >= 2023)
        elif report_year > 2024 and group and label.lower() in labels:
            if len(amounts) < len(years):
                raise ValueError("Incomplete segment amount row")
            for year, value in zip(years, amounts[:len(years)]):
                if year >= 2023:
                    if group == "total":
                        totals[(labels[label.lower()], year)] = value
                    else:
                        result.append((group, labels[label.lower()], year, value, row_index, row))
        elif label == "Total":
            if report_year == 2024 and measure:
                totals.update({(measure, year): value for year, value in zip(years, amounts[:len(years)]) if year >= 2023})
            group = "total" if report_year > 2024 else None
    expected = len([y for y in years if y >= 2023]) * 3 * (2 if report_year == 2024 else 4)
    if len(result) != expected:
        raise ValueError(f"Incomplete segment table {report_year}/{table['index']}: {len(result)} != {expected}")
    for metric, year in {(r[1], r[2]) for r in result}:
        if sum(r[3] for r in result if r[1:3] == (metric, year)) != totals.get((metric, year)):
            raise ValueError("Segment amounts do not reconcile to the disclosed total")
    return result


def mda_blocks(paragraphs, report_year):
    comparison = f"Fiscal Year {report_year} Compared with Fiscal Year {report_year-1}"
    starts = [i for i, p in enumerate(paragraphs[:-1]) if p == "Reportable Segments" and paragraphs[i+1] == comparison]
    if len(starts) != 1:
        raise ValueError("Expected one annual segment MD&A narrative block")
    start = starts[0] + 1
    end = next(i for i in range(start + 1, len(paragraphs)) if paragraphs[i] == "OPERATING EXPENSES")
    names = {name: key for key, name in SEGMENTS.items()}
    current = None
    for i in range(start + 1, end):
        text = paragraphs[i]
        if text in names:
            current = names[text]
        elif current and text:
            yield current, i + 1, text


def explanation_topics(text):
    text = text.lstrip("•")
    if text.startswith("Cost of revenue"):
        return "Cost of revenue", ["cost_of_revenue", "cost_growth", "growth_spread", "gross_margin"]
    if text.startswith("Gross margin"):
        return "Gross margin", ["gross_profit", "gross_margin", "operating_margin"]
    if text.startswith("Operating expenses"):
        return "Operating expenses", ["operating_expenses", "expense_growth", "expense_ratio", "operating_margin"]
    if text.startswith("Operating income"):
        return "Operating income", ["operating_income", "operating_income_growth", "operating_margin"]
    return "Revenue drivers", ["revenue", "revenue_growth", "revenue_growth_amount", "revenue_share", "growth_contribution_pp", "growth_contribution_share", "growth_spread"]


def growth_pattern(phrase):
    subject = phrase if "revenue" in phrase else phrase + " revenue"
    return subject + r" (grew|increased|decreased) (?:\$[\d.,]+ (?:billion|million) or )?(\d+)%"


def growth_from(text, phrase):
    match = re.search(growth_pattern(phrase), text, re.I)
    if not match:
        raise ValueError(f"Missing reported growth: {phrase}")
    return int(match[2]) * (-1 if match[1].lower() == "decreased" else 1)


def extract_business_reports():
    output = {"id": "phase3-v1", "verified_at": "2026-12-11", "sources": [], "segment_facts": [], "disclosures": [], "unavailable": [], "reconciliation": [],
        "metrics": [{"id": "operating_expenses", "label": "Segment operating expenses", "statement": "Segment Disclosures",
            "definition": "Operating expenses allocated to a reportable segment under the selected management reporting composition.",
            "source_row": "Operating expenses", "accounting_concept": "segment:operating_expenses", "sort_order": 200}]}
    observations = {}

    def disclosure(report_year, key, year, kind, title, text, location, basis, topics, *, value=None, unit="not_applicable", driver=None, measure="narrative", note=""):
        output["disclosures"].append({"id": f"p3-{report_year}-{key}-{year}-{driver or location.split()[-1]}-{measure}",
            "segment_key": key, "fiscal_year": year, "source_filing_id": REPORT_IDS[report_year],
            "evidence_type": kind, "review_status": "source_verified", "title": title, "text": text,
            "source_location": location, "classification_basis": basis, "topics": topics,
            "value": value, "reported_value": value, "unit": unit,
            "currency": "USD" if unit == "USD_millions" else "not_applicable", "driver_id": driver,
            "measure": measure, "note": note or basis_note(basis)})

    for report_year in (2024, 2025, 2026):
        path = SOURCE_DIR / f"msft_fy{report_year}_annual.docx"
        tables, paragraphs = read_docx(path)
        output["sources"].append({"filing_id": REPORT_IDS[report_year], "local_reference": str(path.relative_to(ROOT)), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()})
        basis = ORIGINAL_BASIS if report_year == 2024 else CURRENT_BASIS
        segment_tables = [t for t in tables if all(any(row and row[0] == name for row in t["rows"]) for name in SEGMENTS.values()) and any(row and row[0].lower() == "operating income" for row in t["rows"])]
        if len(segment_tables) != 2:
            raise ValueError("Expected both MD&A and Note 18 segment disclosures")
        for table in segment_tables:
            section = "MD&A / Segment Results" if table == segment_tables[0] else "Note 18 / Segment Information"
            for key, metric, year, value, row_index, row in segment_table(table, report_year):
                identity = (key, basis, metric, year, report_year)
                location = f"{section} / word/document.xml / table {table['index']}, row {row_index}, FY{year}"
                evidence = {"location": location, "raw_cells": row, "excerpt": " | ".join(c for c in row if c), "note": basis_note(basis)}
                if identity not in observations:
                    observations[identity] = {"segment_key": key, "segment_id": segment_id(key, basis), "classification_basis": basis,
                        "metric_id": metric, "fiscal_year": year, "source_filing_id": REPORT_IDS[report_year],
                        "period_start": f"{year-1}-07-01", "period_end": f"{year}-06-30", "value": value,
                        "reported_value": value, "unit": "USD_millions", "currency": "USD", "evidence": []}
                elif observations[identity]["value"] != value:
                    raise ValueError("MD&A and Note 18 segment amounts differ")
                observations[identity]["evidence"].append(evidence)
        if report_year == 2024:
            for key in SEGMENTS:
                for year in (2023, 2024):
                    for metric in ("cost_of_revenue", "operating_expenses"):
                        output["unavailable"].append({"segment_key": key, "metric_id": metric, "fiscal_year": year, "source_filing_id": REPORT_IDS[report_year], "classification_basis": basis, "value": None, "reason": "Not separately disclosed as an absolute amount in the original FY2024 segment table; not reconstructed from rounded MD&A changes."})

        blocks = list(mda_blocks(paragraphs, report_year))
        for key, index, text in blocks:
            title, topics = explanation_topics(text)
            disclosure(report_year, key, report_year, "management_explanation", title, text,
                f"MD&A / {SEGMENTS[key]} / word/document.xml / paragraph {index}", basis, topics)

        driver_rules = {
            "azure": r"Azure and other cloud services",
            "commercial-cloud": r"Office 365 Commercial" if report_year == 2024 else r"Microsoft 365 Commercial cloud",
            "linkedin": r"LinkedIn", "dynamics365": r"Dynamics 365", "xbox": r"Gaming" if report_year < 2026 else r"XBOX",
            "xbox-content": r"Xbox content and services", "xbox-hardware": r"Xbox hardware",
            "search-ex-tac": r"Search and news advertising revenue excluding traffic acquisition costs" if report_year < 2026 else r"Search advertising revenue excluding traffic acquisition costs",
        }
        for driver, phrase in driver_rules.items():
            matches = [(key, index, text) for key, index, text in blocks if re.search(growth_pattern(phrase), text, re.I)]
            if len(matches) != 1:
                raise ValueError(f"Expected one {driver} growth disclosure in FY{report_year}; found {len(matches)}")
            key, index, text = matches[0]
            label = "Office 365 Commercial" if driver == "commercial-cloud" and report_year == 2024 else "Microsoft 365 Commercial cloud" if driver == "commercial-cloud" else DRIVERS[driver][0]
            note = "Reported nominal revenue growth, not constant-currency growth. No absolute revenue is inferred from this rate."
            if driver == "commercial-cloud":
                note += " FY2024 Office 365 Commercial and subsequent Microsoft 365 Commercial cloud have different scopes; do not treat them as a constant-definition series."
            if driver == "xbox":
                note += " Gaming is labelled XBOX in FY2026. Acquisition effects are included; this is not organic growth."
            disclosure(report_year, key, report_year, "reported_fact", label, text,
                f"MD&A / Revenue Drivers / word/document.xml / paragraph {index}", basis, [driver],
                value=growth_from(text, phrase), unit="percent", driver=driver, measure="growth_rate", note=note)

        products = [t for t in tables if any(row and row[0] == "LinkedIn" for row in t["rows"]) and any(row and row[0] in ("Gaming", "XBOX") for row in t["rows"]) and not any(row and row[0] in SEGMENTS.values() for row in t["rows"])]
        if len(products) != 1:
            raise ValueError("Expected one product revenue table")
        table = products[0]
        for row_index, row in enumerate(table["rows"], 1):
            if row and row[0] in ("LinkedIn", "Gaming", "XBOX"):
                driver = "linkedin" if row[0] == "LinkedIn" else "xbox"
                key = DRIVERS[driver][1]
                for year, value in zip(range(report_year, report_year-3, -1), numbers(row[1:])):
                    if year < 2023:
                        continue
                    disclosure(report_year, key, year, "reported_fact", row[0], " | ".join(c for c in row if c),
                        f"Note 18 / Product Revenue / word/document.xml / table {table['index']}, row {row_index}, FY{year}",
                        "product-revenue-disclosure", [driver], value=value, unit="USD_millions", driver=driver, measure="absolute_amount",
                        note="Exact product revenue as disclosed in Note 18. Separate from cloud-only or content-only growth metrics.")
        if report_year == 2025:
            index = next(i for i, p in enumerate(paragraphs, 1) if p.startswith("In August 2024") and "Prior period segment information has been recast" in p and i < 2000)
            for key in SEGMENTS:
                disclosure(report_year, key, 2024, "management_explanation", "Segment composition and historical recast", paragraphs[index-1],
                    f"MD&A / Segment Composition / word/document.xml / paragraph {index}", CURRENT_BASIS, list(MEASURES) + ["revenue_growth", "growth_contribution_pp", "growth_contribution_share", "operating_margin", "gross_margin", "expense_ratio", "cost_growth", "growth_spread"])

    output["segment_facts"] = list(observations.values())
    for key in SEGMENTS:
        for year in (2023, 2024):
            for metric in ("revenue", "operating_income"):
                versions = [r for r in output["segment_facts"] if r["segment_key"] == key and r["metric_id"] == metric and r["fiscal_year"] == year]
                if len({r["value"] for r in versions}) > 1:
                    output["reconciliation"].append({"segment_key": key, "metric_id": metric, "fiscal_year": year,
                        "versions": [{"filing_id": r["source_filing_id"], "basis": r["classification_basis"], "value": r["value"]} for r in versions],
                        "resolution": "Use FY2025-composition facts for comparisons; retain FY2024 originals as a separate non-comparable archive."})
    if len({r["id"] for r in output["disclosures"]}) != len(output["disclosures"]):
        raise ValueError("Duplicate disclosure identity")
    return output


if __name__ == "__main__":
    result = extract_business_reports()
    MANIFEST.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
    print(f"Extracted {len(result['segment_facts'])} segment observations and {len(result['disclosures'])} business disclosures.")
