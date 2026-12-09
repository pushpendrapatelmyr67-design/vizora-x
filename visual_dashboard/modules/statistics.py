
import pandas as pd


def numeric_summary(frame: pd.DataFrame) -> pd.DataFrame:
    """Generate descriptive statistics for numeric columns."""

    numeric = frame.select_dtypes(include="number")

    if numeric.empty:
        return pd.DataFrame()

    summary = numeric.describe().T.reset_index()
    summary = summary.rename(columns={"index": "Column"})

    return summary


def correlation_matrix(frame: pd.DataFrame) -> pd.DataFrame:
    """Calculate Pearson correlation between numeric columns."""

    numeric = frame.select_dtypes(include="number")

    if numeric.shape[1] < 2:
        return pd.DataFrame()

    return numeric.corr(method="pearson")


def build_insights(frame: pd.DataFrame) -> list:
    """Generate factual insights from the uploaded dataset."""

    insights = []

    if frame.empty:
        return [{
            "title": "No data available",
            "description": "Upload a dataset to generate insights.",
            "value": "0",
        }]

    rows, columns = frame.shape
    numeric = frame.select_dtypes(include="number")

    insights.append({
        "title": "Total records",
        "description": "Number of rows in the dataset.",
        "value": f"{rows:,}",
    })

    insights.append({
        "title": "Total columns",
        "description": "Number of available dataset fields.",
        "value": f"{columns:,}",
    })

    missing = int(frame.isna().sum().sum())

    insights.append({
        "title": "Missing values",
        "description": "Total empty or missing cells.",
        "value": f"{missing:,}",
    })

    duplicate_count = int(frame.duplicated().sum())

    insights.append({
        "title": "Duplicate records",
        "description": "Number of completely duplicated rows.",
        "value": f"{duplicate_count:,}",
    })

    if not numeric.empty:
        for column in numeric.columns[:3]:
            values = numeric[column].dropna()

            if values.empty:
                continue

            insights.append({
                "title": f"Average {column}",
                "description": f"Mean value of {column}.",
                "value": f"{values.mean():,.2f}",
            })

    return insights


def narrative_summary(
    frame: pd.DataFrame,
    insights: list | None = None,
) -> str:
    """Create a plain-language summary using computed dataset values."""

    if frame.empty:
        return "No dataset is currently available for analysis."

    rows, columns = frame.shape
    numeric = frame.select_dtypes(include="number")

    lines = [
        "VIZORA — DATA ANALYSIS SUMMARY",
        "=" * 40,
        "",
        f"Total records: {rows:,}",
        f"Total columns: {columns:,}",
        f"Missing values: {int(frame.isna().sum().sum()):,}",
        f"Duplicate records: {int(frame.duplicated().sum()):,}",
        "",
        "NUMERIC COLUMN SUMMARY",
        "-" * 40,
    ]

    if numeric.empty:
        lines.append("No numeric columns were found.")
    else:
        for column in numeric.columns:
            values = numeric[column].dropna()

            if values.empty:
                continue

            lines.extend([
                f"Column: {column}",
                f"Mean: {values.mean():,.2f}",
                f"Median: {values.median():,.2f}",
                f"Minimum: {values.min():,.2f}",
                f"Maximum: {values.max():,.2f}",
                "",
            ])

    lines.extend([
        "DATA QUALITY",
        "-" * 40,
        f"Complete rows: {int(frame.dropna().shape[0]):,}",
        f"Numeric columns: {len(numeric.columns):,}",
        f"Categorical columns: {len(frame.select_dtypes(include=['object', 'category']).columns):,}",
    ])

    return "\n".join(lines)
