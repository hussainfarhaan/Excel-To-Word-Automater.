from __future__ import annotations

from dataclasses import dataclass, asdict

from .text_normalizer import candidate_variants, compact_text, placeholder_name


MIN_MATCH_LENGTH = 4
MIN_COMPACT_LENGTH = 4
JUNK_VALUES = {"a", "b", "c", "d", "yes", "no", "na", "n/a", "-", "--", "."}


@dataclass
class PlaceholderSuggestion:
    column: str
    placeholder: str
    sample_value: str
    matched_text: str
    confidence: float
    match_type: str
    confirmed: bool = True

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass
class RowScore:
    row_index: int | None
    score: float
    matched_columns: int
    matched_chars: int
    examples: list[str]


def find_suggestions(document_text: str, sample_row: dict[str, str]) -> list[PlaceholderSuggestion]:
    suggestions: list[PlaceholderSuggestion] = []
    used_placeholders: set[str] = set()

    for column, value in sorted(sample_row.items(), key=lambda item: len(str(item[1])), reverse=True):
        value = str(value or "").strip()
        if not is_useful_value(value):
            continue

        suggestion = _find_column_match(document_text, column, value)
        if suggestion and suggestion.placeholder not in used_placeholders:
            suggestions.append(suggestion)
            used_placeholders.add(suggestion.placeholder)

    return suggestions


def score_row_against_text(document_text: str, row_data: dict[str, str], row_index: int | None = None) -> RowScore:
    matched_columns = 0
    matched_chars = 0
    examples: list[str] = []

    for column, value in row_data.items():
        value = str(value or "").strip()
        if not is_useful_value(value):
            continue
        suggestion = _find_column_match(document_text, column, value)
        if suggestion:
            matched_columns += 1
            matched_chars += len(suggestion.matched_text)
            if len(examples) < 8:
                examples.append(f"{column}={suggestion.matched_text}")

    return RowScore(
        row_index=row_index,
        score=matched_columns * 10 + matched_chars / 100,
        matched_columns=matched_columns,
        matched_chars=matched_chars,
        examples=examples,
    )


def is_useful_value(value: str) -> bool:
    raw = str(value or "").strip()
    compact = compact_text(raw)
    if not compact:
        return False
    if compact in JUNK_VALUES:
        return False
    if len(compact) < MIN_COMPACT_LENGTH:
        return False
    if raw.isdigit() and len(raw) < 4:
        return False
    return len(raw) >= MIN_MATCH_LENGTH


def _find_column_match(document_text: str, column: str, value: str) -> PlaceholderSuggestion | None:
    for variant in sorted(candidate_variants(value), key=len, reverse=True):
        if variant and variant in document_text:
            return PlaceholderSuggestion(
                column=column,
                placeholder="{{" + placeholder_name(column) + "}}",
                sample_value=value,
                matched_text=variant,
                confidence=1.0 if variant == value else 0.92,
                match_type="exact" if variant == value else "formatted",
            )

    document_compact = compact_text(document_text)
    value_compact = compact_text(value)
    if value_compact and len(value_compact) >= 4 and value_compact in document_compact:
        matched_text = _find_original_for_compact_match(document_text, value_compact) or value
        return PlaceholderSuggestion(
            column=column,
            placeholder="{{" + placeholder_name(column) + "}}",
            sample_value=value,
            matched_text=matched_text,
            confidence=0.82,
            match_type="normalized",
        )

    return None


def _find_original_for_compact_match(document_text: str, compact_value: str) -> str | None:
    compact_chars: list[str] = []
    original_positions: list[int] = []

    for index, char in enumerate(document_text):
        normalized = compact_text(char)
        if not normalized:
            continue
        compact_chars.append(normalized)
        original_positions.append(index)

    compact_document = "".join(compact_chars)
    compact_start = compact_document.find(compact_value)
    if compact_start < 0:
        return None

    compact_end = compact_start + len(compact_value) - 1
    original_start = original_positions[compact_start]
    original_end = original_positions[compact_end] + 1
    return document_text[original_start:original_end]
