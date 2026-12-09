"""Plotly animation helpers for time-aware chart configurations."""

from __future__ import annotations

import pandas as pd
import plotly.express as px


def prepare_time_column(frame: pd.DataFrame, column: str | None) -> tuple[pd.DataFrame, str | None]:
    """Convert a selected time column to a stable display frame column."""
    if not column or column not in frame.columns:
        return frame, None
    copy = frame.copy()
    parsed = pd.to_datetime(copy[column], errors="coerce")
    if parsed.notna().sum() == 0:
        return copy, None
    copy["__vizora_frame"] = parsed.dt.strftime("%Y-%m")
    return copy.dropna(subset=["__vizora_frame"]), "__vizora_frame"


def animated_figure(frame: pd.DataFrame, chart_type: str, x: str, y: str, time_column: str, color: str | None, title: str, template: str):
    """Create a meaningful frame-by-frame Plotly chart for supported chart types."""
    prepared, frame_column = prepare_time_column(frame, time_column)
    if not frame_column or y not in prepared.columns:
        return None
    if chart_type == "Bar Chart":
        return px.bar(prepared, x=x, y=y, color=color or None, animation_frame=frame_column, animation_group=x, title=title, template=template)
    if chart_type == "Line Chart":
        return px.line(prepared.sort_values(frame_column), x=x, y=y, color=color or None, animation_frame=frame_column, title=title, template=template, markers=True)
    if chart_type == "Scatter Plot":
        return px.scatter(prepared, x=x, y=y, color=color or None, animation_frame=frame_column, animation_group=x, title=title, template=template)
    return None


def apply_transition(figure, duration: int = 500, easing: str = "cubic-in-out"):
    """Add polished transitions without changing static chart behaviour."""
    if figure is not None:
        figure.update_layout(transition={"duration": duration, "easing": easing})
    return figure