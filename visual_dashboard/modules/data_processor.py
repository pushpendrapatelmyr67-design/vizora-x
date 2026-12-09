"""Interactive dataframe transformations used by the explorer."""

from __future__ import annotations

import pandas as pd


def apply_explorer_filters(
    frame: pd.DataFrame,
    search: str = "",
    filter_column: str | None = None,
    filter_value: str = "",
    sort_column: str | None = None,
    ascending: bool = True,
    selected_columns: list[str] | None = None,
) -> pd.DataFrame:
    """Apply search, column filtering, sorting, and projection in a predictable order."""
    result = frame.copy()
    if search.strip():
        needle = search.strip().lower()
        mask = result.astype(str).apply(lambda column: column.str.lower().str.contains(needle, na=False))
        result = result[mask.any(axis=1)]
    if filter_column and filter_column in result.columns and filter_value.strip():
        needle = filter_value.strip().lower()
        result = result[result[filter_column].astype(str).str.lower().str.contains(needle, na=False)]
    if sort_column and sort_column in result.columns:
        result = result.sort_values(sort_column, ascending=ascending, na_position="last")
    if selected_columns:
        result = result[[column for column in selected_columns if column in result.columns]]
    return result


def describe_numeric(frame: pd.DataFrame) -> pd.DataFrame:
    """Return a display-ready descriptive statistics table."""
    numeric = frame.select_dtypes(include="number")
    if numeric.empty:
        return pd.DataFrame()
    summary = numeric.describe().T
    summary["median"] = numeric.median()
    summary["variance"] = numeric.var()
    summary["missing"] = numeric.isna().sum()
    return summary.reset_index(names="column")


def to_excel_bytes(frame: pd.DataFrame) -> bytes:
    """Create an in-memory Excel download."""
    from io import BytesIO

    output = BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        frame.to_excel(writer, index=False, sheet_name="Vizora Data")
    return output.getvalue()