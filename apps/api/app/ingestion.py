"""Deterministic extraction of the supplied annual reports; never execute document content."""
import hashlib
import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[3]

NS = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
SOURCE_DIR = ROOT / "data" / "sources"
MANIFEST = ROOT / "data" / "msft_phase2.json"
REPORT_IDS = {year: f"msft-fy{year}-docx-v1" for year in (2024, 2025, 2026)}

BALANCE_ROWS = {
    "Cash and cash equivalents": "cash_equivalents",
    "Short-term investments": "short_term_investments",
    "Total cash, cash equivalents, and short-term investments": "cash_and_investments",
    "Accounts receivable, net of allowance": "accounts_receivable",
    "Inventories": "inventories",
    "Other current assets": "other_current_assets",
    "Total current assets": "current_assets",
    "Property and equipment, net of accumulated": "property_equipment",
    "Operating lease right-of-use assets": "operating_lease_assets",
    "Equity and other investments": "equity_other_investments",
    "Goodwill": "goodwill",
    "Intangible assets, net": "intangible_assets",
    "Other long-term assets": "other_long_term_assets",
    "Total assets": "total_assets",
    "Accounts payable": "accounts_payable",
    "Short-term debt": "short_term_debt",
    "Current portion of long-term debt": "current_long_term_debt",
    "Accrued compensation": "accrued_compensation",
    "Short-term income taxes": "short_term_taxes",
    "Short-term unearned revenue": "current_unearned_revenue",
    "Other current liabilities": "other_current_liabilities",
    "Total current liabilities": "current_liabilities",
    "Long-term debt": "long_term_debt",
    "Long-term income taxes": "long_term_taxes",
    "Long-term unearned revenue": "long_term_unearned_revenue",
    "Deferred income taxes": "deferred_taxes",
    "Operating lease liabilities": "operating_lease_liabilities",
    "Other long-term liabilities": "other_long_term_liabilities",
    "Total liabilities": "total_liabilities",
    "Common stock and paid-in capital": "common_stock_paid_in_capital",
    "Retained earnings": "retained_earnings",
    "Accumulated other comprehensive loss": "accumulated_other_comprehensive_loss",
    "Total stockholders’ equity": "stockholders_equity",
    "Total liabilities and stockholders’ equity": "liabilities_and_equity",
}
CF_ROWS = {
    ("Operations", "Net income"): "net_income",
    ("Operations", "Depreciation, amortization, and other"): "depreciation_amortization_other",
    ("Operations", "Stock-based compensation expense"): "stock_based_compensation",
    ("Operations", "Net recognized losses"): "investment_losses_gains",
    ("Operations", "Deferred income taxes"): "deferred_income_taxes",
    ("Operations", "Accounts receivable"): "cf_receivables",
    ("Operations", "Inventories"): "cf_inventories",
    ("Operations", "Other current assets"): "cf_other_current_assets",
    ("Operations", "Other long-term assets"): "cf_other_long_term_assets",
    ("Operations", "Accounts payable"): "cf_accounts_payable",
    ("Operations", "Unearned revenue"): "cf_unearned_revenue",
    ("Operations", "Income taxes"): "cf_income_taxes",
    ("Operations", "Other current liabilities"): "cf_other_current_liabilities",
    ("Operations", "Other long-term liabilities"): "cf_other_long_term_liabilities",
    ("Operations", "Net cash from operations"): "operating_cash_flow",
    ("Financing", "Proceeds from issuance (repayments) of debt, maturities"): "short_term_debt_cash_flow",
    ("Financing", "Proceeds from issuance of debt, maturities"): "short_term_debt_cash_flow",
    ("Financing", "Proceeds from issuance of debt"): "debt_issued",
    ("Financing", "Repayments of debt"): "debt_repaid",
    ("Financing", "Common stock issued"): "stock_issued",
    ("Financing", "Common stock repurchased"): "stock_repurchases",
    ("Financing", "Common stock cash dividends paid"): "dividends_paid",
    ("Financing", "Other, net"): "financing_other",
    ("Financing", "Net cash used in financing"): "financing_cash_flow",
    ("Investing", "Additions to property and equipment"): "cash_capex",
    ("Investing", "Acquisition of companies"): "acquisitions",
    ("Investing", "Purchases of investments"): "investments_purchased",
    ("Investing", "Maturities of investments"): "investments_matured",
    ("Investing", "Sales of investments"): "investments_sold",
    ("Investing", "Other, net"): "investing_other",
    ("Investing", "Net cash used in investing"): "investing_cash_flow",
    ("Investing", "Effect of foreign exchange rates"): "fx_cash_effect",
    ("Investing", "Net change in cash and cash equivalents"): "net_change_cash",
    ("Investing", "Cash and cash equivalents, beginning"): "cash_beginning",
    ("Investing", "Cash and cash equivalents, end"): "cash_ending",
}


def text_of(element):
    return re.sub(r"\s+", " ", "".join(node.text or "" for node in element.findall(".//w:t", NS))).strip()


def read_docx(path: Path):
    with ZipFile(path) as archive:
        root = ET.fromstring(archive.read("word/document.xml"))
    tables = []
    for index, table in enumerate(root.findall(".//w:tbl", NS), 1):
        rows = [[text_of(cell) for cell in row.findall("w:tc", NS)] for row in table.findall("w:tr", NS)]
        tables.append({"index": index, "rows": rows})
    paragraphs = [text_of(paragraph) for paragraph in root.findall(".//w:p", NS)]
    return tables, paragraphs


def numbers(cells):
    """Join Word's split currency/parenthesis cells before parsing signed values."""
    raw = " ".join(cells).replace("$", "")
    matches = re.findall(r"\(?\s*-?\d[\d,]*(?:\.\d+)?\s*\)?", raw)
    result = []
    for match in matches:
        cleaned = re.sub(r"[\s,()]", "", match)
        value = float(cleaned) if "." in cleaned else int(cleaned)
        result.append(-abs(value) if "(" in match else value)
    return result


def table_with(tables, *sentinels):
    matches = [table for table in tables if all(any(row and row[0].startswith(s) for row in table["rows"]) for s in sentinels)]
    if len(matches) != 1:
        raise ValueError(f"Expected one table for {sentinels}; found {len(matches)}")
    return matches[0]


def extract_reports() -> dict:
    base = json.loads((ROOT / "data" / "msft_annual.json").read_text())
    existing = {(f["metric_id"], f["fiscal_year"]): f for f in base["facts"]}
    output = {"id": "phase2-v1", "filings": [], "metrics": [], "facts": [], "evidence": [], "reconciliation": []}
    definitions = {m["id"]: m for m in base["metrics"]}

    def add(filing, table, row_index, row, metric_id, year, raw_value, statement, *, unit="USD_millions", period_type="duration", standard="US_GAAP", note="", excerpt=""):
        value = abs(raw_value) if metric_id == "cash_capex" else raw_value
        label = re.sub(r"^(cf_)", "Cash flow change in ", metric_id).replace("_", " ").capitalize()
        if metric_id not in definitions:
            definitions[metric_id] = {"id": metric_id, "label": label, "statement": statement, "definition": note or row[0], "source_row": row[0], "accounting_concept": f"report:{metric_id}", "sort_order": len(definitions)}
            output["metrics"].append(definitions[metric_id])
        fact = {"metric_id": metric_id, "fiscal_year": year, "source_filing_id": filing["id"], "period_start": f"{year}-06-30" if period_type == "instant" else f"{year-1}-07-01", "period_end": f"{year}-06-30", "period_type": period_type, "value": value, "reported_value": raw_value, "unit": unit, "currency": "USD" if unit == "USD_millions" else "not_applicable", "accounting_standard": standard, "normalization": "positive_cash_outflow" if metric_id == "cash_capex" else "none", "source_location": f"{statement} / word/document.xml / table {table}, row {row_index}, FY{year}", "raw_cells": row, "excerpt": excerpt or " | ".join(c for c in row if c), "note": note}
        # Existing income statement and OCF/CapEx facts remain untouched, with extra evidence links.
        if (metric_id, year) in existing:
            if value != existing[(metric_id, year)]["value"]:
                raise ValueError(f"Supplied report conflicts with an existing fact: {metric_id}, FY{year}")
            output["evidence"].append(fact)
        else:
            output["facts"].append(fact)

    for report_year in (2024, 2025, 2026):
        path = SOURCE_DIR / f"msft_fy{report_year}_annual.docx"
        tables, paragraphs = read_docx(path)
        filing = {"id": REPORT_IDS[report_year], "title": f"Microsoft FY{report_year} Annual Report (supplied DOCX)", "fiscal_year": report_year, "reported_at": {2024: "2024-07-30", 2025: "2025-07-30", 2026: "2026-07-29"}[report_year], "source_url": f"https://www.microsoft.com/investor/reports/ar{str(report_year)[-2:]}/index.html", "local_reference": str(path.relative_to(ROOT)), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "version": f"FY{report_year} annual report presentation", "verified_at": "2026-12-08"}
        output["filings"].append(filing)
        balance = table_with(tables, "Total assets", "Total liabilities and stockholders")
        for i, row in enumerate(balance["rows"], 1):
            if not row: continue
            matches = [(prefix, key) for prefix, key in BALANCE_ROWS.items() if row[0] == prefix or row[0].startswith(prefix + " ") or row[0].startswith(prefix + ",")]
            if not matches: continue
            _, metric_id = max(matches, key=lambda match: len(match[0]))
            values = numbers(row[1:])
            if len(values) != 2: raise ValueError(f"Invalid balance row {report_year}/{i}: {row}")
            for year, value in zip((report_year, report_year-1), values):
                add(filing, balance["index"], i, row, metric_id, year, value, "Balance Sheets", period_type="instant")
        cash = table_with(tables, "Net cash from operations", "Additions to property and equipment")
        group = ""
        for i, row in enumerate(cash["rows"], 1):
            if not row: continue
            if row[0] in ("Operations", "Financing", "Investing"): group = row[0]
            matches = [(prefix, metric) for (section, prefix), metric in CF_ROWS.items() if group == section and row[0].startswith(prefix)]
            if not matches: continue
            _, metric_id = max(matches, key=lambda match: len(match[0]))
            values = numbers(row[1:])
            if len(values) != 3: raise ValueError(f"Invalid cash flow row {report_year}/{i}: {row}")
            for year, value in zip((report_year, report_year-1, report_year-2), values):
                if year < 2024: continue
                add(filing, cash["index"], i, row, metric_id, year, value, "Cash Flows Statements", period_type="instant" if metric_id in ("cash_beginning", "cash_ending") else "duration")
                if metric_id == "cash_beginning":
                    output["facts"][-1]["period_start"] = f"{year-1}-06-30"
                    output["facts"][-1]["period_end"] = f"{year-1}-06-30"
        # Validate the existing income statement without inserting duplicate income facts.
        income = table_with(tables, "Product", "Total revenue", "Income before income taxes")
        for metric in base["metrics"]:
            if metric["statement"] != "Income Statements": continue
            label = metric["source_row"].removeprefix("Revenue: ")
            matches = [(i, row) for i, row in enumerate(income["rows"], 1) if row and row[0] == label]
            if not matches: raise ValueError(f"Income row missing: {label}")
            i, row = matches[0]
            for year, value in zip(range(report_year, report_year-3, -1), numbers(row[1:])):
                if year in (2024, 2025, 2026) or (year == 2023 and metric["id"] == "revenue"):
                    add(filing, income["index"], i, row, metric["id"], year, value, "Income Statements")
        debt = table_with(tables, "Total debt", "Total face value")
        i, row = next((i, row) for i, row in enumerate(debt["rows"], 1) if row and row[0] == "Total debt")
        for year, value in zip((report_year, report_year-1), numbers(row[1:])):
            add(filing, debt["index"], i, row, "note_total_debt", year, value, "Debt Note", period_type="instant", note="Reported carrying amount of long-term borrowings including the current portion; excludes lease liabilities and separately reported short-term debt.")
        for metric_id, pattern, label in [
            ("azure_growth_reported", r"Azure and other cloud services revenue grew (\d+)%", "Azure and other cloud services growth"),
            ("commercial_cloud_growth_reported", r"(?:Microsoft 365 Commercial cloud|Office 365 Commercial) revenue grew (\d+)%", "Commercial productivity cloud growth"),
        ]:
            i, text, match = next((i, text, re.search(pattern, text)) for i, text in enumerate(paragraphs, 1) if re.search(pattern, text))
            add(filing, "not applicable", i, [label, match.group(1)], metric_id, report_year, int(match.group(1)), "Business Highlights", unit="percent", standard="COMPANY_REPORTED", note="Company-reported nominal YoY growth. FY2024 commercial productivity cloud refers to Office 365; subsequent years refer to Microsoft 365 Commercial cloud. Product definitions may differ.", excerpt=text)
            output["facts"][-1]["source_location"] = f"Management Discussion / word/document.xml / paragraph {i} / FY{report_year}"
        # Use the explicitly reported FY2026 OpenAI exclusion basis for all comparison years.
        if report_year == 2026:
            adjusted = table_with(tables, "Adjusted other income (expense), net", "Adjusted net income (non-GAAP)")
            for prefix, metric_id in [("Adjusted net income (non-GAAP)", "adjusted_net_income"), ("Net (gains) losses from investments in OpenAI, net of tax", "openai_adjustment_after_tax"), ("Net (gains) losses from investments in OpenAI", "openai_adjustment_pre_tax")]:
                candidates = [(i, row) for i, row in enumerate(adjusted["rows"], 1) if row and row[0].startswith(prefix)]
                i, row = candidates[0]
                for year, value in zip((2026,2025,2024), numbers(row[1:])[:3]):
                    add(filing, adjusted["index"], i, row, metric_id, year, value, "Earnings Quality", standard="NON_GAAP", note="Microsoft-reported FY2026 non-GAAP reconciliation excluding OpenAI investment effects. Signed adjustments add to GAAP net income; a negative adjustment removes a gain, a positive adjustment adds back a loss.")
            for i, text in enumerate(paragraphs, 1):
                if text.startswith("We have recast certain prior period amounts on our consolidated cash flows"):
                    output["reconciliation"].append({"type":"cash_flow_recast", "filing_id":filing["id"], "location":f"word/document.xml / paragraph {i}", "text":text})
        if report_year == 2024:
            adjusted = table_with(tables, "Severance, hardware-related impairment, and lease consolidation costs", "Adjusted net income (non-GAAP)")
            i,row = next((i,row) for i,row in enumerate(adjusted["rows"],1) if row and row[0]=="Adjusted net income (non-GAAP)")
            add(filing, adjusted["index"],i,row,"adjusted_net_income_legacy",2024,numbers(row[1:])[0],"Earnings Quality Archive",standard="NON_GAAP",note="FY2024 original non-GAAP basis: severance, hardware impairment and lease consolidation adjustments, not the FY2026 OpenAI exclusion basis. Not comparable without reviewing adjustment definitions.")
    for metric in output["metrics"]:
        if metric["id"] == "cash_equivalents": metric["label"] = "Cash and cash equivalents"
        if metric["id"] == "stockholders_equity": metric["label"] = "Stockholders’ equity"
        if metric["id"] == "note_total_debt": metric["label"] = "Borrowings in debt note (including current portion)"
        if metric["id"] == "adjusted_net_income": metric["label"] = "Microsoft-adjusted net income (OpenAI excluded)"
        if metric["id"] == "depreciation_amortization_other": metric["label"] = "Depreciation, amortization, and other"
        if metric["id"] == "property_equipment": metric["label"] = "Property and equipment, net"
    groups = {}
    for fact in output["facts"]:
        groups.setdefault((fact["metric_id"], fact["fiscal_year"]), []).append(fact)
    for (metric_id, year), versions in groups.items():
        if len({fact["value"] for fact in versions}) > 1:
            output["reconciliation"].append({"type": "presentation_difference", "metric_id": metric_id, "fiscal_year": year, "versions": [{"filing_id": fact["source_filing_id"], "value": fact["value"]} for fact in versions], "resolution": "Preserve all source versions; select the latest annual report presentation for the same metric and fiscal year."})
    return output


if __name__ == "__main__":
    data = extract_reports()
    MANIFEST.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    print(f"Extracted {len(data['facts'])} versioned facts and {len(data['evidence'])} links to existing facts from three annual reports.")
