from __future__ import annotations

from datetime import datetime
from pathlib import Path

import pandas as pd
import streamlit as st

from core.excel_reader import load_excel, row_as_strings
from core.matcher import PlaceholderSuggestion, RowScore, score_row_against_text
from core.ooxml_text import extract_docx_text
from core.report_generator import generate_report_from_bytes
from core.template_builder import build_template_from_bytes, detect_placeholders_from_bytes


APP_ROOT = Path(__file__).parent
DATA_DIR = APP_ROOT / "data"
GENERATED_DIR = DATA_DIR / "generated"
TEMPLATE_DIR = DATA_DIR / "templates"


def main() -> None:
    st.set_page_config(page_title="Tender Document Automation", layout="wide")
    ensure_dirs()
    init_state()
    apply_theme()

    st.markdown(
        """
        <section class="app-hero">
            <div class="brand-mark">TDA</div>
            <div>
                <h1>Tender Document Automation</h1>
                <p>Build tender templates, verify mappings, and generate Word reports from Excel slots.</p>
            </div>
        </section>
        """,
        unsafe_allow_html=True,
    )

    excel_file = st.file_uploader("Upload tender Excel sheet", type=["xlsx", "xls"])
    if not excel_file:
        st.info("Upload one Excel file to begin.")
        return

    df = load_excel(excel_file.getvalue())
    st.session_state["excel_df"] = df

    st.subheader("Excel slots")
    st.dataframe(df, use_container_width=True, hide_index=False)

    preferred_sample_slot = st.number_input(
        "Fallback sample slot",
        min_value=1,
        max_value=max(len(df), 1),
        value=1,
        step=1,
        help="The app now auto-detects the best row per Word document. This row is used only if no strong match is found.",
    )

    word_files = st.file_uploader(
        "Upload 1 to 3 Word documents",
        type=["docx"],
        accept_multiple_files=True,
    )

    if word_files and len(word_files) > 3:
        st.error("Please upload no more than 3 Word documents.")
        return

    if word_files:
        st.caption("Uploaded documents: " + ", ".join(file.name for file in word_files))

    if word_files and st.button("Detect placeholders", type="primary"):
        detect_for_documents(df, int(preferred_sample_slot) - 1, word_files)

    if st.session_state["documents"]:
        render_mapping_review()
        render_generation(df)


def ensure_dirs() -> None:
    GENERATED_DIR.mkdir(parents=True, exist_ok=True)
    TEMPLATE_DIR.mkdir(parents=True, exist_ok=True)


def init_state() -> None:
    st.session_state.setdefault("documents", {})


def apply_theme() -> None:
    st.markdown(
        """
        <style>
        :root {
            --tda-orange: #f97316;
            --tda-orange-dark: #ea580c;
            --tda-charcoal: #111827;
            --tda-ink: #1f2937;
            --tda-muted: #6b7280;
            --tda-panel: #ffffff;
            --tda-bg: #f4f3ef;
            --tda-line: #e5e7eb;
        }

        .stApp {
            background: var(--tda-bg);
            color: var(--tda-ink);
        }

        [data-testid="stSidebar"] {
            background: var(--tda-charcoal);
            border-right: 1px solid #0b1220;
        }

        [data-testid="stSidebar"] * {
            color: #f9fafb;
        }

        .block-container {
            max-width: 1280px;
            padding-top: 2rem;
            padding-bottom: 3rem;
        }

        .app-hero {
            display: flex;
            align-items: center;
            gap: 1rem;
            background: rgba(255, 255, 255, 0.86);
            border: 1px solid rgba(255, 255, 255, 0.9);
            border-radius: 8px;
            padding: 1.3rem 1.45rem;
            margin-bottom: 1.25rem;
            box-shadow: 0 12px 34px rgba(17, 24, 39, 0.08);
        }

        .brand-mark {
            width: 58px;
            height: 58px;
            border-radius: 50%;
            display: grid;
            place-items: center;
            background: var(--tda-orange);
            color: #ffffff;
            font-weight: 800;
            letter-spacing: 0;
        }

        .app-hero h1 {
            margin: 0;
            color: var(--tda-charcoal);
            font-size: 2rem;
            line-height: 1.12;
            letter-spacing: 0;
        }

        .app-hero p {
            margin: 0.35rem 0 0;
            color: var(--tda-muted);
            font-size: 0.95rem;
        }

        [data-testid="stVerticalBlock"] > [style*="flex-direction: column;"] {
            gap: 0.85rem;
        }

        [data-testid="stFileUploader"],
        [data-testid="stExpander"],
        [data-testid="stDataFrame"],
        div[data-testid="stForm"],
        div[data-testid="stAlert"] {
            border-radius: 8px;
        }

        [data-testid="stFileUploader"] section {
            background: rgba(255, 255, 255, 0.92);
            border: 1px solid var(--tda-line);
            border-radius: 8px;
        }

        div[data-testid="stExpander"] {
            background: rgba(255, 255, 255, 0.9);
            border: 1px solid var(--tda-line);
            box-shadow: 0 8px 26px rgba(17, 24, 39, 0.06);
        }

        h2, h3 {
            color: var(--tda-charcoal);
            letter-spacing: 0;
        }

        h2:after, h3:after {
            content: "";
            display: block;
            width: 42px;
            height: 2px;
            margin-top: 0.35rem;
            background: var(--tda-orange);
            border-radius: 999px;
        }

        .stButton > button,
        .stDownloadButton > button {
            background: var(--tda-orange);
            color: #ffffff;
            border: 1px solid var(--tda-orange-dark);
            border-radius: 8px;
            font-weight: 700;
            min-height: 2.6rem;
            box-shadow: 0 8px 18px rgba(249, 115, 22, 0.2);
        }

        .stButton > button:hover,
        .stDownloadButton > button:hover {
            background: var(--tda-orange-dark);
            border-color: var(--tda-orange-dark);
            color: #ffffff;
        }

        .stNumberInput input,
        .stTextInput input {
            border-color: #fed7aa;
            border-radius: 8px;
        }

        .stNumberInput input:focus,
        .stTextInput input:focus {
            border-color: var(--tda-orange);
            box-shadow: 0 0 0 1px var(--tda-orange);
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def detect_for_documents(df: pd.DataFrame, sample_index: int, word_files: list) -> None:
    documents = {}

    for uploaded in word_files:
        original_bytes = uploaded.getvalue()
        source_text = extract_docx_text(original_bytes)
        best_row_index, best_score = find_best_row(df, source_text, sample_index)
        sample_row = row_as_strings(df, best_row_index)
        suggestions = detect_placeholders_from_bytes(original_bytes, sample_row)
        build_result = build_template_from_bytes(original_bytes, suggestions)

        template_path = TEMPLATE_DIR / f"{Path(uploaded.name).stem}_template.docx"
        template_path.write_bytes(build_result.template_bytes)

        documents[uploaded.name] = {
            "original_bytes": original_bytes,
            "template_bytes": build_result.template_bytes,
            "template_path": str(template_path),
            "suggestions": [suggestion.to_dict() for suggestion in suggestions],
            "replacement_count": build_result.replacement_count,
            "detected_row_index": best_row_index,
            "detected_row_score": best_score.score,
            "detected_row_columns": best_score.matched_columns,
            "detected_row_examples": best_score.examples,
        }

    st.session_state["documents"] = documents
    st.success("Placeholder detection finished.")


def render_mapping_review() -> None:
    st.subheader("Review detected placeholders")

    for doc_name, doc_state in st.session_state["documents"].items():
        with st.expander(doc_name, expanded=True):
            detected_index = doc_state.get("detected_row_index")
            st.caption(
                f"Detected source slot: {int(detected_index) + 1 if detected_index is not None else '-'} "
                f"({doc_state.get('detected_row_columns')} matched columns, "
                f"{doc_state.get('replacement_count')} replacements in template)"
            )
            examples = doc_state.get("detected_row_examples") or []
            if examples:
                st.caption("Evidence: " + " | ".join(str(example) for example in examples[:6]))

            suggestions_df = pd.DataFrame(doc_state["suggestions"])
            if suggestions_df.empty:
                st.warning("No placeholders detected for this document.")
                continue

            edited = st.data_editor(
                suggestions_df[
                    [
                        "confirmed",
                        "column",
                        "placeholder",
                        "sample_value",
                        "matched_text",
                        "confidence",
                        "match_type",
                    ]
                ],
                hide_index=True,
                use_container_width=True,
                key=f"editor_{doc_name}",
                column_config={
                    "confirmed": st.column_config.CheckboxColumn("Use"),
                    "confidence": st.column_config.NumberColumn("Confidence", format="%.2f"),
                },
            )

            doc_state["suggestions"] = edited.to_dict("records")
            refreshed = rebuild_template_from_state(doc_state)
            doc_state["template_bytes"] = refreshed.template_bytes
            doc_state["replacement_count"] = refreshed.replacement_count
            Path(doc_state["template_path"]).write_bytes(refreshed.template_bytes)

            st.download_button(
                "Download master template",
                data=doc_state["template_bytes"],
                file_name=f"{Path(doc_name).stem}_template.docx",
                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                key=f"template_download_{doc_name}",
            )


def render_generation(df: pd.DataFrame) -> None:
    st.subheader("Generate reports")

    slot_number = st.number_input(
        "Slot to generate",
        min_value=1,
        max_value=max(len(df), 1),
        value=1,
        step=1,
        key="generate_slot",
    )

    selected_docs = st.multiselect(
        "Choose report formats",
        options=list(st.session_state["documents"].keys()),
        default=list(st.session_state["documents"].keys()),
    )

    if st.button("Generate .docx reports"):
        slot_index = int(slot_number) - 1
        row_data = row_as_strings(df, slot_index)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        for doc_name in selected_docs:
            doc_state = st.session_state["documents"][doc_name]
            refreshed = rebuild_template_from_state(doc_state)
            doc_state["template_bytes"] = refreshed.template_bytes
            doc_state["replacement_count"] = refreshed.replacement_count
            suggestions = [_suggestion_from_dict(item) for item in doc_state["suggestions"]]
            result = generate_report_from_bytes(doc_state["template_bytes"], row_data, suggestions)

            output_name = f"{Path(doc_name).stem}_slot_{slot_number}_{timestamp}.docx"
            output_path = GENERATED_DIR / output_name
            output_path.write_bytes(result.report_bytes)

            st.success(f"{doc_name}: replaced {result.replacement_count} placeholders.")
            if int(slot_index) == int(doc_state.get("detected_row_index", -1)):
                st.warning(
                    f"{doc_name}: generated slot is the same as the detected source slot, "
                    "so the report may look unchanged. Choose a different slot to test visible swapping."
                )
            st.download_button(
                f"Download {output_name}",
                data=result.report_bytes,
                file_name=output_name,
                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                key=f"download_{doc_name}_{timestamp}",
            )


def _suggestion_from_dict(data: dict[str, object]) -> PlaceholderSuggestion:
    return PlaceholderSuggestion(
        column=str(data.get("column", "")),
        placeholder=str(data.get("placeholder", "")),
        sample_value=str(data.get("sample_value", "")),
        matched_text=str(data.get("matched_text", "")),
        confidence=float(data.get("confidence", 0)),
        match_type=str(data.get("match_type", "")),
        confirmed=bool(data.get("confirmed", True)),
    )


def rebuild_template_from_state(doc_state: dict[str, object]):
    suggestions = [_suggestion_from_dict(item) for item in doc_state["suggestions"]]
    return build_template_from_bytes(bytes(doc_state["original_bytes"]), suggestions)


def find_best_row(df: pd.DataFrame, source_text: str, fallback_index: int) -> tuple[int, RowScore]:
    best_index = fallback_index
    best_score = score_row_against_text(source_text, row_as_strings(df, fallback_index), fallback_index)

    for row_index in range(len(df)):
        score = score_row_against_text(source_text, row_as_strings(df, row_index), row_index)
        if (score.score, score.matched_columns, score.matched_chars) > (
            best_score.score,
            best_score.matched_columns,
            best_score.matched_chars,
        ):
            best_index = row_index
            best_score = score

    return best_index, best_score


if __name__ == "__main__":
    main()
