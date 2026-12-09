"""Dataset ingestion and lightweight profiling helpers."""

from __future__ import annotations

from pathlib import Path
from typing import BinaryIO

import pandas as pd

SUPPORTED_EXTENSIONS = {"csv", "xlsx", "xls"}


def _normalise_columns(frame: pd.DataFrame) -> pd.DataFrame:
    """Make column labels readable while preserving the original meaning."""
    copy = frame.copy()
    labels: list[str] = []
    seen: dict[str, int] = {}
    for raw in copy.columns:
        label = str(raw).strip() or "Unnamed column"
        seen[label] = seen.get(label, 0) + 1
        labels.append(label if seen[label] == 1 else f"{label} ({seen[label]})")
    copy.columns = labels
    return copy


def validate_frame(frame: pd.DataFrame) -> pd.DataFrame:
    """Validate a dataframe and return a normalised copy."""
    if frame is None or frame.empty:
        raise ValueError("The dataset is empty. Upload a file containing at least one row.")
    if len(frame.columns) == 0:
        raise ValueError("The dataset has no columns.")
    return _normalise_columns(frame)


def read_dataset(uploaded_file: BinaryIO, filename: str) -> pd.DataFrame:
    """Read CSV/XLSX/XLS input with a clear error for unsupported files."""
    suffix = Path(filename).suffix.lower().lstrip(".")
    if suffix not in SUPPORTED_EXTENSIONS:
        raise ValueError("Unsupported file type. Upload a CSV, XLSX, or XLS file.")
    try:
        if suffix == "csv":
            frame = pd.read_csv(uploaded_file)
        else:
            frame = pd.read_excel(uploaded_file)
    except Exception as exc:
        raise ValueError(f"Could not read {suffix.upper()} file: {exc}") from exc
    return validate_frame(frame)


def load_sample_dataset(path: Path) -> pd.DataFrame:
    """Load the bundled synthetic e-commerce dataset."""
    return validate_frame(pd.read_csv(path, parse_dates=["Order Date"]))


def profile_dataset(frame: pd.DataFrame) -> dict[str, object]:
    """Return the fields used by the overview and data-quality views."""
    numeric = frame.select_dtypes(include="number").columns.tolist()
    categorical = frame.select_dtypes(exclude="number").columns.tolist()
    missing = int(frame.isna().sum().sum())
    cells = max(int(frame.shape[0] * frame.shape[1]), 1)
    return {
        "rows": int(frame.shape[0]),
        "columns": int(frame.shape[1]),
        "numeric_columns": numeric,
        "categorical_columns": categorical,
        "missing_cells": missing,
        "duplicate_rows": int(frame.duplicated().sum()),
        "completeness": max(0.0, 1 - missing / cells),
        "dtypes": frame.dtypes.astype(str).to_dict(),
    }