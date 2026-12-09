
import io

import matplotlib.pyplot as plt
import pandas as pd
import plotly.express as px
import seaborn as sns


CHART_TYPES = [
    "Bar Chart",
    "Line Chart",
    "Pie Chart",
    "Donut Chart",
    "Area Chart",
    "Histogram",
    "Count Plot",
    "Scatter Plot",
    "Box Plot",
    "Violin Plot",
    "Heatmap",
    "Pair Plot",
]


def _aggregate_data(frame, x, y, aggregation_label):
    if aggregation_label == "Count":
        return frame.groupby(x, dropna=False).size().reset_index(name="Count"), "Count"

    operations = {
        "Sum": "sum",
        "Average": "mean",
        "Median": "median",
    }

    operation = operations.get(aggregation_label, "sum")
    result = frame.groupby(x, dropna=False)[y].agg(operation).reset_index()
    return result, y


def _create_chart(
    frame,
    chart_type,
    x,
    y,
    category,
    color,
    aggregation_label,
    title,
    template,
    library,
    animate,
    time_column,
):
    if frame is None or frame.empty:
        raise ValueError("Please provide a non-empty dataset.")

    data = frame.copy()

    if chart_type not in CHART_TYPES:
        raise ValueError(f"Unsupported chart type: {chart_type}")

    animation_column = (
        time_column
        if animate and time_column and time_column in data.columns
        else None
    )

    if chart_type == "Heatmap":
        numeric_data = data.select_dtypes(include="number")

        if numeric_data.empty:
            raise ValueError("Heatmap requires numeric columns.")

        if library == "Plotly":
            fig = px.imshow(
                numeric_data.corr(),
                text_auto=True,
                color_continuous_scale="RdBu_r",
                title=title,
                template=template,
                aspect="auto",
            )

            return fig

        fig, ax = plt.subplots(figsize=(10, 7))
        sns.heatmap(
            numeric_data.corr(),
            annot=True,
            cmap="coolwarm",
            fmt=".2f",
            ax=ax,
        )
        ax.set_title(title)
        fig.tight_layout()
        return fig

    if chart_type == "Pair Plot":
        numeric_data = data.select_dtypes(include="number")

        if numeric_data.shape[1] < 2:
            raise ValueError("Pair Plot requires at least two numeric columns.")

        if library == "Plotly":
            fig = px.scatter_matrix(
                numeric_data,
                title=title,
                template=template,
                dimensions=numeric_data.columns.tolist(),
            )

            if animate and animation_column:
                fig.update_traces(marker={"size": 6, "opacity": 0.7})

            return fig

        return sns.pairplot(numeric_data).figure

    if chart_type == "Histogram":
        if not x or x not in data.columns:
            raise ValueError("Select a valid column for the histogram.")

        if library == "Plotly":
            fig = px.histogram(
                data,
                x=x,
                color=color,
                animation_frame=animation_column,
                title=title,
                template=template,
                opacity=0.85,
            )

            return fig

        fig, ax = plt.subplots(figsize=(9, 5))
        sns.histplot(data=data, x=x, color=None, kde=True, ax=ax)
        ax.set_title(title)
        fig.tight_layout()
        return fig

    if chart_type == "Count Plot":
        column = category or x

        if not column or column not in data.columns:
            raise ValueError("Select a valid category column.")

        if library == "Plotly":
            if animation_column:
                counts = (
                    data.groupby([animation_column, column])
                    .size()
                    .reset_index(name="Count")
                )
            else:
                counts = data[column].value_counts().reset_index()
                counts.columns = [column, "Count"]

            fig = px.bar(
                counts,
                x=column,
                y="Count",
                color=color if color and color in counts.columns else None,
                animation_frame=animation_column,
                title=title,
                template=template,
            )

            return fig

        fig, ax = plt.subplots(figsize=(9, 5))
        sns.countplot(data=data, x=column, ax=ax)
        ax.set_title(title)
        fig.tight_layout()
        return fig

    if chart_type in ["Pie Chart", "Donut Chart"]:
        column = category or x

        if not column or column not in data.columns:
            raise ValueError("Select a valid category column.")

        counts = data[column].value_counts().reset_index()
        counts.columns = [column, "Count"]

        if library == "Plotly":
            fig = px.pie(
                counts,
                names=column,
                values="Count",
                hole=0.45 if chart_type == "Donut Chart" else 0,
                title=title,
                template=template,
            )

            return fig

        fig, ax = plt.subplots(figsize=(8, 6))
        ax.pie(
            counts["Count"],
            labels=counts[column].astype(str),
            autopct="%1.1f%%",
        )
        ax.set_title(title)
        fig.tight_layout()
        return fig


        fig, ax = plt.subplots(figsize=(8, 6))
        ax.pie(
            counts["Count"],
            labels=counts[column].astype(str),
            autopct="%1.1f%%",
        )
        ax.set_title(title)
        fig.tight_layout()
        return fig

    if not x or x not in data.columns:
        raise ValueError("Select a valid X-axis column.")

    if chart_type != "Bar Chart" or aggregation_label != "Count":
        if not y or y not in data.columns:
            raise ValueError("Select a valid Y-axis column.")

    if chart_type == "Bar Chart":
        if aggregation_label == "Count":
            grouped, value_column = _aggregate_data(
                data, x, y, aggregation_label
            )
        else:
            if not pd.api.types.is_numeric_dtype(data[y]):
                raise ValueError("The Y-axis column must contain numeric values.")

            grouped, value_column = _aggregate_data(
                data, x, y, aggregation_label
            )

        if library == "Plotly":
            fig = px.bar(
                grouped,
                x=x,
                y=value_column,
                title=title,
                template=template,
                text_auto=True,
            )

            return fig

        fig, ax = plt.subplots(figsize=(9, 5))
        sns.barplot(data=grouped, x=x, y=value_column, ax=ax)
        ax.set_title(title)
        fig.tight_layout()
        return fig

    if chart_type in ["Line Chart", "Area Chart"]:
        if library == "Plotly":
            if chart_type == "Line Chart":
                fig = px.line(
                    data,
                    x=x,
                    y=y,
                    color=color,
                    animation_frame=animation_column,
                    title=title,
                    template=template,
                    markers=True,
                )
            else:
                fig = px.area(
                    data,
                    x=x,
                    y=y,
                    color=color,
                    animation_frame=animation_column,
                    title=title,
                    template=template,
                )

            return fig

        fig, ax = plt.subplots(figsize=(9, 5))
        sns.lineplot(data=data, x=x, y=y, hue=color, ax=ax)

        if chart_type == "Area Chart":
            ax.fill_between(data[x], data[y], alpha=0.2)

        ax.set_title(title)
        fig.tight_layout()
        return fig

    if chart_type == "Scatter Plot":
        if library == "Plotly":
            fig = px.scatter(
                data,
                x=x,
                y=y,
                color=color,
                animation_frame=animation_column,
                title=title,
                template=template,
                opacity=0.8,
            )

            return fig

        fig, ax = plt.subplots(figsize=(9, 5))
        sns.scatterplot(data=data, x=x, y=y, hue=color, ax=ax)
        ax.set_title(title)
        fig.tight_layout()
        return fig

    if chart_type in ["Box Plot", "Violin Plot"]:
        if library == "Plotly":
            chart_function = (
                px.box if chart_type == "Box Plot" else px.violin
            )

            fig = chart_function(
                data,
                x=x,
                y=y,
                color=color,
                animation_frame=animation_column,
                title=title,
                template=template,
            )

            return fig

        fig, ax = plt.subplots(figsize=(9, 5))

        if chart_type == "Box Plot":
            sns.boxplot(data=data, x=x, y=y, ax=ax)
        else:
            sns.violinplot(data=data, x=x, y=y, ax=ax)

        ax.set_title(title)
        fig.tight_layout()
        return fig

    raise ValueError(f"Chart type not implemented: {chart_type}")


def create_chart(
    frame,
    chart_type,
    x,
    y,
    category,
    color,
    aggregation_label,
    title,
    template,
    library,
    animate,
    time_column,
):
    figure = _create_chart(
        frame,
        chart_type,
        x,
        y,
        category,
        color,
        aggregation_label,
        title,
        template,
        library,
        animate,
        time_column,
    )

    theme = "light" if template == "plotly_white" else "dark"

    return finalize_chart(figure, theme)



def figure_as_html(figure):
    if hasattr(figure, "to_html"):
        return figure.to_html(full_html=True, include_plotlyjs="cdn")

    buffer = io.BytesIO()
    figure.savefig(buffer, format="svg", bbox_inches="tight")
    return buffer.getvalue().decode("utf-8")


def figure_as_png(figure):
    if hasattr(figure, "to_image"):
        try:
            return figure.to_image(format="png", width=1600, height=900)
        except Exception as exc:
            raise ValueError(
                "Plotly PNG export requires a working Kaleido installation."
            ) from exc

    buffer = io.BytesIO()
    figure.savefig(buffer, format="png", dpi=200, bbox_inches="tight")
    buffer.seek(0)
    return buffer.getvalue()



def finalize_chart(figure, theme="dark"):
    """Apply Vizora styling to every Plotly chart."""
    if hasattr(figure, "update_layout"):
        apply_chart_theme(figure, theme)

    return figure

def apply_chart_theme(figure, theme="dark"):
    """Apply Vizora's consistent visual theme to Plotly charts."""

    if not hasattr(figure, "update_layout"):
        return figure

    dark = theme != "light"

    if dark:
        settings = {
            "template": "plotly_dark",
            "paper_bgcolor": "#071426",
            "plot_bgcolor": "#0B1B30",
            "font_color": "#E2EAF5",
            "grid_color": "#20344F",
            "muted_color": "#94A9C4",
            "colorway": [
                "#22D3EE",
                "#3B82F6",
                "#6366F1",
                "#14B8A6",
                "#A78BFA",
                "#F59E0B",
                "#F472B6",
            ],
        }
    else:
        settings = {
            "template": "plotly_white",
            "paper_bgcolor": "#FFFFFF",
            "plot_bgcolor": "#F8FAFC",
            "font_color": "#172033",
            "grid_color": "#E2E8F0",
            "muted_color": "#64748B",
            "colorway": [
                "#2563EB",
                "#0891B2",
                "#4F46E5",
                "#0D9488",
                "#7C3AED",
                "#D97706",
                "#DB2777",
            ],
        }

    figure.update_layout(
        template=settings["template"],
        paper_bgcolor=settings["paper_bgcolor"],
        plot_bgcolor=settings["plot_bgcolor"],
        font=dict(
            family="Inter, Segoe UI, sans-serif",
            color=settings["font_color"],
            size=13,
        ),
        colorway=settings["colorway"],
        title=dict(
            font=dict(size=21, color=settings["font_color"]),
            x=0.02,
            xanchor="left",
        ),
        legend=dict(
            bgcolor="rgba(0,0,0,0)",
            borderwidth=0,
            font=dict(color=settings["font_color"]),
        ),
        hoverlabel=dict(
            bgcolor="#10243D" if dark else "#FFFFFF",
            font=dict(color=settings["font_color"], size=13),
            bordercolor="#22D3EE" if dark else "#2563EB",
        ),
        margin=dict(l=35, r=30, t=75, b=45),
        height=540,
        autosize=True,
        transition=dict(
            duration=650,
            easing="cubic-in-out",
        ),
        uirevision="vizora-chart",
    )

    figure.update_xaxes(
        showgrid=True,
        gridcolor=settings["grid_color"],
        zerolinecolor=settings["grid_color"],
        linecolor=settings["grid_color"],
        tickfont=dict(color=settings["muted_color"]),
        title_font=dict(color=settings["font_color"]),
    )

    figure.update_yaxes(
        showgrid=True,
        gridcolor=settings["grid_color"],
        zerolinecolor=settings["grid_color"],
        linecolor=settings["grid_color"],
        tickfont=dict(color=settings["muted_color"]),
        title_font=dict(color=settings["font_color"]),
    )

    return figure

