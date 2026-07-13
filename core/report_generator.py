from __future__ import annotations

from dataclasses import dataclass

from docx.document import Document as DocumentObject

from .docx_tools import clone_document, replace_everywhere, save_docx_to_bytes
from .matcher import PlaceholderSuggestion
from .ooxml_text import count_docx_replacements, replace_docx_text
from .text_normalizer import format_value_like


@dataclass
class ReportResult:
    report_bytes: bytes
    replacement_count: int


def generate_report(
    template_document: DocumentObject,
    row_data: dict[str, str],
    suggestions: list[PlaceholderSuggestion],
) -> ReportResult:
    output = clone_document(template_document)
    replacements = {
        suggestion.placeholder: format_value_like(
            str(row_data.get(suggestion.column, "")),
            suggestion.matched_text,
        )
        for suggestion in suggestions
        if suggestion.confirmed and suggestion.placeholder
    }
    count = replace_everywhere(output, replacements)
    return ReportResult(report_bytes=save_docx_to_bytes(output), replacement_count=count)


def generate_report_from_bytes(
    template_bytes: bytes,
    row_data: dict[str, str],
    suggestions: list[PlaceholderSuggestion],
) -> ReportResult:
    replacements = {
        suggestion.placeholder: format_value_like(
            str(row_data.get(suggestion.column, "")),
            suggestion.matched_text,
        )
        for suggestion in suggestions
        if suggestion.confirmed and suggestion.placeholder
    }
    count = count_docx_replacements(template_bytes, replacements)
    return ReportResult(
        report_bytes=replace_docx_text(template_bytes, replacements),
        replacement_count=count,
    )
