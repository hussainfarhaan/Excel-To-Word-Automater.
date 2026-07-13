from __future__ import annotations

from io import BytesIO
from pathlib import Path
from typing import BinaryIO

import pandas as pd


def load_excel(source: str | Path | bytes | BinaryIO) -> pd.DataFrame:
    """Load the first sheet from an Excel workbook and normalize empty cells."""
    if isinstance(source, bytes):
        source = BytesIO(source)

    df = pd.read_excel(source, dtype=object)
    df = df.dropna(how="all")
    df.columns = [str(column).strip() for column in df.columns]
    return df.fillna("")


def row_as_strings(df: pd.DataFrame, row_index: int) -> dict[str, str]:
    """Return an Excel row as a clean string dictionary."""
    row = df.iloc[row_index]
    return {str(column): _stringify_cell(row[column]) for column in df.columns}


def _stringify_cell(value: object) -> str:
    if pd.isna(value):
        return ""
    if hasattr(value, "strftime"):
        return value.strftime("%Y-%m-%d")
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value).strip()

