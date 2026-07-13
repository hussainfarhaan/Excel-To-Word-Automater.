from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app import find_best_row
from core.excel_reader import load_excel, row_as_strings
from core.ooxml_text import extract_docx_text
from core.report_generator import generate_report_from_bytes
from core.template_builder import build_template_from_bytes, detect_placeholders_from_bytes


EXCEL = Path(r"C:\Users\Lenovo\Downloads\TENDER TEMPLATE.xlsx")
DOCS = [
    Path(r"C:\Users\Lenovo\Downloads\STANDARD TEMPLATE_NRO (2).docx"),
    Path(r"C:\Users\Lenovo\Downloads\CALLING LT.docx"),
]
OUT = ROOT / "work" / "real_files_pipeline"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    df = load_excel(EXCEL)

    for doc_path in DOCS:
        original_bytes = doc_path.read_bytes()
        source_text = extract_docx_text(original_bytes)
        best_index, best_score = find_best_row(df, source_text, 0)
        suggestions = detect_placeholders_from_bytes(original_bytes, row_as_strings(df, best_index))
        template = build_template_from_bytes(original_bytes, suggestions)

        template_path = OUT / f"{doc_path.stem}_template.docx"
        template_path.write_bytes(template.template_bytes)

        target_index = 0 if best_index != 0 else min(1, len(df) - 1)
        report = generate_report_from_bytes(
            template.template_bytes,
            row_as_strings(df, target_index),
            suggestions,
        )
        report_path = OUT / f"{doc_path.stem}_row_{target_index}.docx"
        report_path.write_bytes(report.report_bytes)

        generated_text = extract_docx_text(report.report_bytes)
        print(f"\n{doc_path.name}")
        print(
            f"best_row={best_index} matched_columns={best_score.matched_columns} "
            f"template_replacements={template.replacement_count} report_replacements={report.replacement_count}"
        )
        print("evidence:", " | ".join(best_score.examples[:6]))
        print("suggestions:")
        for suggestion in suggestions:
            print(f"  {suggestion.column} -> {suggestion.placeholder} ({suggestion.match_type})")
        print("generated_contains_target_values:")
        for suggestion in suggestions[:8]:
            target_value = str(row_as_strings(df, target_index).get(suggestion.column, ""))
            print(f"  {suggestion.column}: {target_value[:80]!r} -> {target_value[:80] in generated_text}")
        print(f"template={template_path}")
        print(f"report={report_path}")


if __name__ == "__main__":
    main()

