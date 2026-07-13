from __future__ import annotations

from dataclasses import dataclass

from docx.document import Document as DocumentObject

from .docx_tools import clone_document, document_text, replace_everywhere, save_docx_to_bytes
from .matcher import PlaceholderSuggestion, find_suggestions
from .ooxml_text import count_docx_replacements, extract_docx_text, replace_docx_text


@dataclass
class TemplateBuildResult:
    suggestions: list[PlaceholderSuggestion]
    template_bytes: bytes
    replacement_count: int


def detect_placeholders(document: DocumentObject, sample_row: dict[str, str]) -> list[PlaceholderSuggestion]:
    return find_suggestions(document_text(document), sample_row)


def detect_placeholders_from_bytes(document_bytes: bytes, sample_row: dict[str, str]) -> list[PlaceholderSuggestion]:
    return find_suggestions(extract_docx_text(document_bytes), sample_row)


def build_template(document: DocumentObject, suggestions: list[PlaceholderSuggestion]) -> TemplateBuildResult:
    template = clone_document(document)
    replacements = {
        suggestion.matched_text: suggestion.placeholder
        for suggestion in suggestions
        if suggestion.confirmed and suggestion.matched_text and suggestion.placeholder
    }
    count = replace_everywhere(template, replacements)
    return TemplateBuildResult(
        suggestions=suggestions,
        template_bytes=save_docx_to_bytes(template),
        replacement_count=count,
    )


def build_template_from_bytes(document_bytes: bytes, suggestions: list[PlaceholderSuggestion]) -> TemplateBuildResult:
    replacements = {
        suggestion.matched_text: suggestion.placeholder
        for suggestion in suggestions
        if suggestion.confirmed and suggestion.matched_text and suggestion.placeholder
    }
    count = count_docx_replacements(document_bytes, replacements)
    return TemplateBuildResult(
        suggestions=suggestions,
        template_bytes=replace_docx_text(document_bytes, replacements),
        replacement_count=count,
    )
