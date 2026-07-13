from __future__ import annotations

from copy import deepcopy
from io import BytesIO
from pathlib import Path
from typing import Iterable

from docx import Document
from docx.document import Document as DocumentObject
from docx.table import _Cell, Table
from docx.text.paragraph import Paragraph


def load_docx(source: str | Path | bytes | BytesIO) -> DocumentObject:
    if isinstance(source, bytes):
        source = BytesIO(source)
    return Document(source)


def save_docx_to_bytes(document: DocumentObject) -> bytes:
    output = BytesIO()
    document.save(output)
    return output.getvalue()


def iter_paragraphs_everywhere(document: DocumentObject) -> Iterable[Paragraph]:
    """Yield paragraphs from body, tables, headers, and footers."""
    yield from _iter_block_paragraphs(document.paragraphs, document.tables)

    for section in document.sections:
        yield from _iter_block_paragraphs(section.header.paragraphs, section.header.tables)
        yield from _iter_block_paragraphs(section.footer.paragraphs, section.footer.tables)


def document_text(document: DocumentObject) -> str:
    return "\n".join(paragraph.text for paragraph in iter_paragraphs_everywhere(document))


def replace_everywhere(document: DocumentObject, replacements: dict[str, str]) -> int:
    """Replace text in all paragraphs we can reach and return replacement count."""
    total = 0
    for paragraph in iter_paragraphs_everywhere(document):
        total += replace_in_paragraph(paragraph, replacements)
    return total


def replace_in_paragraph(paragraph: Paragraph, replacements: dict[str, str]) -> int:
    original = paragraph.text
    updated = original
    count = 0

    for old, new in sorted(replacements.items(), key=lambda item: len(item[0]), reverse=True):
        if old and old in updated:
            occurrences = updated.count(old)
            updated = updated.replace(old, new)
            count += occurrences

    if updated != original:
        _rewrite_paragraph_text(paragraph, updated)

    return count


def _iter_block_paragraphs(paragraphs: Iterable[Paragraph], tables: Iterable[Table]) -> Iterable[Paragraph]:
    for paragraph in paragraphs:
        yield paragraph
    for table in tables:
        yield from _iter_table_paragraphs(table)


def _iter_table_paragraphs(table: Table) -> Iterable[Paragraph]:
    for row in table.rows:
        for cell in row.cells:
            yield from _iter_cell_paragraphs(cell)


def _iter_cell_paragraphs(cell: _Cell) -> Iterable[Paragraph]:
    for paragraph in cell.paragraphs:
        yield paragraph
    for table in cell.tables:
        yield from _iter_table_paragraphs(table)


def _rewrite_paragraph_text(paragraph: Paragraph, text: str) -> None:
    """Rewrite paragraph text while keeping paragraph-level formatting."""
    if paragraph.runs:
        first_run = paragraph.runs[0]
        first_run.text = text
        for run in paragraph.runs[1:]:
            run.text = ""
        return

    paragraph.add_run(text)


def clone_document(document: DocumentObject) -> DocumentObject:
    output = BytesIO()
    document.save(output)
    output.seek(0)
    return Document(output)

