from __future__ import annotations

from pathlib import Path
import sys

import pandas as pd
from docx import Document

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from core.docx_tools import load_docx
from core.excel_reader import row_as_strings
from core.report_generator import generate_report
from core.template_builder import build_template, detect_placeholders


WORK = ROOT / "work" / "sample_pipeline"


def main() -> None:
    WORK.mkdir(parents=True, exist_ok=True)

    df = pd.DataFrame(
        [
            {
                "Tender No": "TND-2026-004",
                "Department": "Public Works Department",
                "Bidder Name": "ABC Infra Pvt Ltd",
                "EMD Amount": 250000,
            },
            {
                "Tender No": "TND-2026-005",
                "Department": "Water Resources Department",
                "Bidder Name": "Delta Projects Ltd",
                "EMD Amount": 175000,
            },
        ]
    )

    doc_path = WORK / "sample_tender.docx"
    document = Document()
    document.add_paragraph("Tender No: TND-2026-004")
    document.add_paragraph("Department: Public Works Department")
    table = document.add_table(rows=2, cols=2)
    table.cell(0, 0).text = "Bidder"
    table.cell(0, 1).text = "ABC Infra Pvt Ltd"
    table.cell(1, 0).text = "EMD"
    table.cell(1, 1).text = "Rs. 2,50,000"
    document.save(doc_path)

    sample_row = row_as_strings(df, 0)
    source = load_docx(doc_path)
    suggestions = detect_placeholders(source, sample_row)
    template = build_template(source, suggestions)

    template_path = WORK / "sample_tender_template.docx"
    template_path.write_bytes(template.template_bytes)

    report = generate_report(load_docx(template.template_bytes), row_as_strings(df, 1), suggestions)
    report_path = WORK / "sample_tender_row_1.docx"
    report_path.write_bytes(report.report_bytes)
    generated = load_docx(report.report_bytes)
    generated_text = "\n".join(
        [paragraph.text for paragraph in generated.paragraphs]
        + [cell.text for table in generated.tables for row in table.rows for cell in row.cells]
    )

    assert len(suggestions) >= 4
    assert template.replacement_count >= 4
    assert report.replacement_count >= 4
    assert "Rs. 1,75,000" in generated_text
    print(f"suggestions={len(suggestions)} template_replacements={template.replacement_count} report_replacements={report.replacement_count}")
    print(f"template={template_path}")
    print(f"report={report_path}")


if __name__ == "__main__":
    main()
