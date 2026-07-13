# Tender Document Automation MVP

Local Streamlit app for creating Word templates from tender Excel data and generating `.docx` reports for any selected row.

## What It Does

- Accepts one Excel file.
- Accepts up to three Word `.docx` files.
- Treats one Excel row as one slot/report record. Slots are shown to users starting from `1`.
- Detects values from a selected sample row inside each Word file, including tables, headers, and footers.
- Auto-detects the best source row for each Word file, so the user does not have to guess which Excel row the Word document represents.
- Suggests placeholders like `{{tender_no}}`.
- Lets the user confirm/edit mappings.
- Builds master templates.
- Generates `.docx` reports for any selected Excel row.

## Run Locally

```powershell
python -m pip install -r requirements.txt
streamlit run app.py
```

If you are running inside Codex's bundled Python runtime, use the Python executable shown by the workspace dependency tool.

## Suggested Workflow

1. Upload the tender Excel sheet.
2. Optionally set a fallback sample row. The app auto-detects the best matching row per Word document.
3. Upload 1 to 3 Word documents.
4. Click `Detect placeholders`.
5. Review the suggested mappings.
6. Select the slot you want to generate.
7. Download generated `.docx` reports.

## Notes

This MVP intentionally starts with deterministic matching. It is careful with Word tables and normal text, but complex Word formatting may be simplified in paragraphs where replacements are made. Fuzzy matching and AI-assisted mapping can be added after this base workflow is stable.
