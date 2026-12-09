
"""Dynamic Plotly, Seaborn, and Matplotlib chart factory."""

from __future__ import annotations

from typing import Any

import matplotlib.pyplot as plt
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import seaborn as sns

from .animation import animated_figure, apply_transition

CHART_TYPES = [
    "Bar Chart", "Line Chart", "Pie Chart", "Donut Chart", "Histogram", "Scatter Plot",
    "Box Plot", "Violin Plot", "Area Chart", "Heatmap", "Count Plot", "Pair Plot",
]
AGGREGATIONS = {"Sum": "sum", "Average": "mean", "Median": "median", "Count": "count", "Minimum": "min", "Maximum": "max"}


def _aggregate(frame: pd.DataFrame, x: str, y: str, aggregation: str) -> pd.DataFrame:
    grouped = frame.groupby(x, dropna=False)[y].agg(AGGREGATIONS[aggregation]).reset_index()
    return grouped.sort_values(y, ascending=False)


def create_chart(
    frame: pd.DataFrame,
    chart_type: str,
    x: str | None,
    y: str | None,
    category: str | None,
    color: str | None,
    aggregation: str,
    title: str,
    template: str,
    library: str = "Plotly",
    animate: bool = False,
    time_column: str | None = None,
) -> Any:
    """Validate and create one selected visualization, never a gallery of charts."""
    if chart_type == "Pair Plot":
        numeric = frame.select_dtypes(include="number").columns.tolist()
        if len(numeric) < 2:
            raise ValueError("Pair Plot needs at least two numerical columns.")
        sample = frame[numeric + ([category] if category and category not in numeric else [])].dropna().head(350)
        sns.set_theme(style="whitegrid")
        grid = sns.pairplot(sample, vars=numeric[:5], hue=category if category in sample.columns else None, corner=True)
        grid.fig.suptitle(title, y=1.02, fontsize=15)
        return grid.fig
    if chart_type == "Heatmap":
        numeric = frame.select_dtypes(include="number")
        if numeric.shape[1] < 2:
            raise ValueError("Heatmap needs at least two numerical columns.")
        fig, axis = plt.subplots(figsize=(10, 6))
        sns.heatmap(numeric.corr(), annot=True, fmt=".2f", cmap="crest", center=0, ax=axis)
        axis.set_title(title)
        fig.tight_layout()
        return fig
    if not x:
        raise ValueError("Select an X-axis or category column for this chart.")
    if chart_type not in {"Histogram", "Count Plot"} and not y:
        raise ValueError("Select a numerical Y-axis column for this chart.")
    if y and y not in frame.select_dtypes(include="number").columns and chart_type not in {"Count Plot"}:
        raise ValueError("The Y-axis must be numerical for this chart.")
    if library in {"Seaborn", "Matplotlib"} and chart_type in {"Bar Chart", "Line Chart", "Area Chart", "Histogram", "Count Plot", "Box Plot", "Violin Plot"}:
        fig, axis = plt.subplots(figsize=(11, 6))
        sns.set_theme(style="whitegrid")
        if chart_type in {"Bar Chart", "Line Chart", "Area Chart"}:
            source = _aggregate(frame, x, y, aggregation)
            if chart_type == "Bar Chart":
                sns.barplot(data=source, x=x, y=y, ax=axis, color="#38BDF8")
            elif chart_type == "Line Chart":
                sns.lineplot(data=source, x=x, y=y, ax=axis, marker="o", color="#38BDF8")
            else:
                axis.fill_between(range(len(source)), source[y].to_numpy(), alpha=.25, color="#38BDF8")
                axis.plot(range(len(source)), source[y].to_numpy(), color="#38BDF8", marker="o")
                axis.set_xticks(range(len(source)), source[x].astype(str), rotation=35, ha="right")
        elif chart_type == "Histogram":
            sns.histplot(data=frame, x=x, hue=color if color in frame.columns else None, kde=True, ax=axis, color="#38BDF8")
        elif chart_type == "Count Plot":
            sns.countplot(data=frame, x=x, hue=color if color in frame.columns else None, ax=axis, color="#38BDF8")
        elif chart_type == "Box Plot":
            sns.boxplot(data=frame, x=x, y=y, hue=color if color in frame.columns else None, ax=axis, color="#38BDF8")
        else:
            sns.violinplot(data=frame, x=x, y=y, hue=color if color in frame.columns else None, ax=axis, color="#38BDF8", cut=0)
        axis.set_title(title)
        axis.tick_params(axis="x", rotation=35)
        fig.tight_layout()
        return fig
    if animate and time_column and chart_type in {"Bar Chart", "Line Chart", "Scatter Plot"} and y:
        animated = animated_figure(frame, chart_type, x, y, time_column, color, title, template)
        if animated is not None:
            return apply_transition(animated)

    if chart_type == "Bar Chart":
        source = _aggregate(frame, x, y, aggregation)
        figure = px.bar(source, x=x, y=y, color=color if color in source.columns else None, title=title, template=template, text_auto=".2s")
    elif chart_type == "Line Chart":
        source = _aggregate(frame, x, y, aggregation)
        figure = px.line(source, x=x, y=y, color=color if color in source.columns else None, title=title, template=template, markers=True)
    elif chart_type == "Pie Chart":
        source = _aggregate(frame, x, y, aggregation)
        figure = px.pie(source, names=x, values=y, title=title, template=template)
    elif chart_type == "Donut Chart":
        source = _aggregate(frame, x, y, aggregation)
        figure = px.pie(source, names=x, values=y, hole=0.58, title=title, template=template)
    elif chart_type == "Histogram":
        figure = px.histogram(frame, x=x, color=color if color in frame.columns else None, marginal="box", title=title, template=template)
    elif chart_type == "Scatter Plot":
        figure = px.scatter(frame, x=x, y=y, color=color if color in frame.columns else None, size=category if category in frame.select_dtypes(include="number").columns else None, title=title, template=template, trendline=None)
    elif chart_type == "Box Plot":
        figure = px.box(frame, x=x if x in frame.select_dtypes(exclude="number").columns else None, y=y, color=color if color in frame.columns else None, points="outliers", title=title, template=template)
    elif chart_type == "Violin Plot":
        figure = px.violin(frame, x=x if x in frame.select_dtypes(exclude="number").columns else None, y=y, color=color if color in frame.columns else None, box=True, points="outliers", title=title, template=template)
    elif chart_type == "Area Chart":
        source = _aggregate(frame, x, y, aggregation)
        figure = px.area(source, x=x, y=y, color=color if color in source.columns else None, title=title, template=template)
    elif chart_type == "Count Plot":
        figure = px.histogram(frame, x=x, color=color if color in frame.columns else None, category_orders={x: frame[x].value_counts().index.tolist()}, title=title, template=template)
        figure.update_yaxes(title="Count")
    else:
        raise ValueError(f"Unsupported chart type: {chart_type}")
    figure.update_layout(height=540, margin={"l": 18, "r": 18, "t": 68, "b": 18}, legend_title_text=color or "")
    return apply_transition(figure)


def figure_as_html(figure: Any) -> bytes | None:
    if isinstance(figure, go.Figure):
        return figure.to_html(full_html=True, include_plotlyjs=True).encode("utf-8")
    return None


def figure_as_png(figure: Any) -> bytes | None:
    if isinstance(figure, go.Figure):
        try:
            return figure.to_image(format="png", width=1500, height=900, scale=2)
        except Exception:
            return None
    from io import BytesIO

    buffer = BytesIO()
    figure.savefig(buffer, format="png", dpi=220, bbox_inches="tight")
    return buffer.getvalue()