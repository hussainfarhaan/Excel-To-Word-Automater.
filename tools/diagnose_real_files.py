from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from core.docx_tools import document_text, load_docx
from core.excel_reader import load_excel, row_as_strings
from core.matcher import find_suggestions, score_row_against_text
from core.ooxml_text import extract_docx_text


EXCEL = Path(r"C:\Users\Lenovo\Downloads\TENDER TEMPLATE.xlsx")
DOCS = [
    Path(r"C:\Users\Lenovo\Downloads\STANDARD TEMPLATE_NRO (2).docx"),
    Path(r"C:\Users\Lenovo\Downloads\CALLING LT.docx"),
]


def main() -> None:
    df = load_excel(EXCEL)
    print(f"excel rows={len(df)} cols={len(df.columns)}")
    print("columns:")
    for index, column in enumerate(df.columns):
        print(f"  {index + 1}. {column}")

    for doc_path in DOCS:
        print("\n==", doc_path.name)
        python_docx_text = document_text(load_docx(doc_path))
        ooxml_text = extract_docx_text(doc_path)
        print(f"python-docx text chars={len(python_docx_text)}")
        print(f"ooxml text chars={len(ooxml_text)}")
        print("ooxml preview:", ooxml_text[:1000].replace("\n", " | "))

        scored = []
        for row_index in range(len(df)):
            row = row_as_strings(df, row_index)
            score = score_row_against_text(ooxml_text, row)
            if score.matched_columns:
                scored.append((row_index, score))
        scored.sort(key=lambda item: (item[1].score, item[1].matched_columns), reverse=True)

        print("top matching rows:")
        for row_index, score in scored[:5]:
            print(
                f"  row={row_index} score={score.score:.2f} columns={score.matched_columns} "
                f"chars={score.matched_chars} examples={score.examples[:5]}"
            )

        if scored:
            best_index = scored[0][0]
            suggestions = find_suggestions(ooxml_text, row_as_strings(df, best_index))
            print(f"best row suggestions={len(suggestions)}")
            for suggestion in suggestions[:30]:
                print(
                    f"  {suggestion.column} -> {suggestion.placeholder} "
                    f"matched={suggestion.matched_text!r} type={suggestion.match_type}"
                )


if __name__ == "__main__":
    main()

