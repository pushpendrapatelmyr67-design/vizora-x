"""Vizora — interactive data visualization and storytelling workspace."""

from __future__ import annotations

import base64
import time
from pathlib import Path
import html
import re
import pandas as pd
import plotly.express as px
import streamlit as st

from modules.chart_generator import CHART_TYPES, create_chart, figure_as_html, figure_as_png
from modules.data_loader import load_sample_dataset, profile_dataset, read_dataset
from modules.data_processor import apply_explorer_filters, describe_numeric, to_excel_bytes
from modules.report_generator import build_pdf_report
from modules.statistics import build_insights, correlation_matrix, narrative_summary, numeric_summary

ROOT = Path(__file__).parent
SAMPLE_PATH = ROOT / "sample_data" / "sales_dataset.csv"
NAV_ITEMS = ["Command Center", "Upload Dataset", "Data Explorer", "Chart Studio", "Data Storytelling", "Reports & Export", "About Project"]


def inject_styles(light: bool) -> None:
    css = (ROOT / "assets" / "styles.css").read_text(encoding="utf-8")
    if light:
        css += """
        <style>
        .stApp { background:#F8FAFC; color:#0F172A; }
        [data-testid="stSidebar"] { background:#FFFFFF; }
        .vizora-hero, .metric-card, .quality-shell, .insight-card, .studio-panel { background:#FFFFFF; border-color:rgba(15,23,42,.1); }
        .metric-value, .vizora-hero h1, .insight-title { color:#0F172A; }
        .metric-label, .metric-detail, .vizora-hero p, .insight-detail, .section-kicker, .footer-note { color:#475569; }
        </style>
        """
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


def initialise_state() -> None:
    if "theme" not in st.session_state:
        st.session_state.theme = "dark"
    if "dataset" not in st.session_state:
        st.session_state.dataset = load_sample_dataset(SAMPLE_PATH)
        st.session_state.dataset_name = "Synthetic e-commerce sales"
        st.session_state.upload_signature = None
    if "last_figure" not in st.session_state:
        st.session_state.last_figure = None
    if "last_chart_config" not in st.session_state:
        st.session_state.last_chart_config = {}


def metric_card(label: str, value: str, detail: str, test_id: str) -> None:
    st.markdown(
        f'<div class="metric-card" data-testid="{test_id}"><div class="metric-label">{label}</div><div class="metric-value">{value}</div><div class="metric-detail">{detail}</div></div>',
        unsafe_allow_html=True,
    )



def insight_card(insight) -> None:
    label = str(insight.get("label", "INSIGHT"))
    title = str(insight.get("title", "Data Insight"))
    detail = str(insight.get("detail", insight.get("description", "")))
    tone = str(insight.get("tone", "neutral"))
    value = insight.get("value")

    if value is not None:
        detail = f"{detail} Value: {value}"

    st.markdown(
        f'<div class="insight-card {tone}" '
        f'data-testid="insight-card-{label.lower()}">'
        f'<div class="insight-label">{label}</div>'
        f'<div class="insight-title">{title}</div>'
        f'<div class="insight-detail">{detail}</div>'
        f'</div>',
        unsafe_allow_html=True,
    )



def show_hero(eyebrow: str, title: str, description: str) -> None:
    st.markdown(
        f'<section class="vizora-hero" data-testid="page-hero"><div class="eyebrow">{eyebrow}</div><h1>{title}</h1><p>{description}</p></section>',
        unsafe_allow_html=True,
    )


def render_sidebar(frame: pd.DataFrame) -> str:
    with st.sidebar:
        st.markdown(
            '<div class="vizora-brand"><div class="vizora-mark"><span></span><span></span><span></span><span></span></div><div><strong>VIZORA</strong><small>Visual intelligence workspace</small></div></div>',
            unsafe_allow_html=True,
        )
        light = st.toggle("Light theme", value=st.session_state.theme == "light", key="theme-toggle-switch")
        desired_theme = "light" if light else "dark"
        if desired_theme != st.session_state.theme:
            st.session_state.theme = desired_theme
            st.rerun()
        st.markdown('<div data-testid="workspace-navigation"><div class="section-kicker">Workspace</div></div>', unsafe_allow_html=True)
        page = st.radio("Navigate", NAV_ITEMS, label_visibility="collapsed", key="workspace-navigation-radio")
        st.markdown('<div class="section-kicker">Dataset</div>', unsafe_allow_html=True)
        uploaded = st.file_uploader("Load CSV or Excel", type=["csv", "xlsx", "xls"], label_visibility="collapsed", key="file-uploader-input")
        if uploaded is not None:
            signature = f"{uploaded.name}:{uploaded.size}"
            if signature != st.session_state.get("upload_signature"):
                try:
                    st.session_state.dataset = read_dataset(uploaded, uploaded.name)
                    st.session_state.dataset_name = uploaded.name
                    st.session_state.upload_signature = signature
                    st.success("Dataset loaded")
                except ValueError as exc:
                    st.error(str(exc))
        if st.button("Load synthetic demo", use_container_width=True, key="demo-dataset-load-btn"):
            st.session_state.dataset = load_sample_dataset(SAMPLE_PATH)
            st.session_state.dataset_name = "Synthetic e-commerce sales"
            st.session_state.upload_signature = None
            st.rerun()
        st.markdown(f'<div class="footer-note">{len(frame):,} rows · {len(frame.columns)} fields<br><span style="color:#38BDF8">●</span> {st.session_state.dataset_name}</div>', unsafe_allow_html=True)
    return page



def render_overview(frame: pd.DataFrame) -> None:
    import plotly.express as px
    import plotly.graph_objects as go
    import streamlit.components.v1 as components
    import math
    import json

    dark = st.session_state.theme != "light"

    background = "#0B1728" if dark else "#FFFFFF"
    font_color = "#E2EAF5" if dark else "#172033"
    grid_color = "#20344F" if dark else "#E2E8F0"

    # Independent showcase data — not connected to uploaded dataset.
    sales = pd.DataFrame({
        "Category": ["Electronics", "Fashion", "Home", "Sports", "Beauty"],
        "Sales": [42, 28, 18, 12, 20],
    })

    performance = pd.DataFrame({
        "Product": ["A", "B", "C", "D", "E", "F"],
        "Growth": [18, 32, 25, 47, 39, 58],
    })

    monthly = pd.DataFrame({
        "Month": ["Jan", "Feb", "Mar", "Apr", "May", "Jun"],
        "Revenue": [24, 38, 31, 52, 45, 68],
    })

    customers = pd.DataFrame({
        "Marketing Spend": [12, 20, 28, 35, 43, 51, 60, 72],
        "Conversions": [15, 24, 31, 29, 48, 55, 63, 78],
        "Segment": ["A", "B", "A", "C", "B", "C", "A", "B"],
    })

    # Welcome section.
    st.markdown("""
    <div style="
        padding:32px 34px;
        margin-bottom:18px;
        border:1px solid rgba(56,189,248,.22);
        border-radius:19px;
        background:
            radial-gradient(circle at 85% 15%,rgba(14,165,233,.22),transparent 38%),
            linear-gradient(120deg,#071426,#10213A,#101B38);
    ">
        <div style="
            color:#38BDF8;
            font-size:12px;
            font-weight:800;
            letter-spacing:5px;
            margin-bottom:12px;
        ">V I Z O R A</div>
        <div style="
            color:#F0F9FF;
            font-size:34px;
            font-weight:800;
            margin-bottom:9px;
        ">Welcome to Vizora</div>
        <div style="
            color:#B9CBE0;
            font-size:14px;
            line-height:1.7;
        ">
            Your data. Your insights. Your decisions.<br>
            Explore datasets, create interactive visualizations,
            discover meaningful patterns, and turn your findings
            into clear reports.
        </div>
    </div>
    """, unsafe_allow_html=True)

    # Three feature cards.
    feature_cols = st.columns(3)

    features = [
        ("⌕", "Explore Data",
         "Inspect, filter, and understand your datasets."),
        ("◈", "Visualize",
         "Build interactive charts and visual comparisons."),
        ("✧", "Analyze & Export",
         "Discover patterns and generate useful reports."),
    ]

    for col, (symbol, heading, description) in zip(feature_cols, features):
        with col:
            st.markdown(f"""
            <div style="
                min-height:125px;
                padding:17px 18px;
                border:1px solid rgba(56,189,248,.18);
                border-radius:14px;
                background:{background};
                margin-bottom:24px;
            ">
                <div style="font-size:20px;margin-bottom:9px;">{symbol}</div>
                <div style="
                    color:{font_color};
                    font-size:13px;
                    font-weight:750;
                    margin-bottom:5px;
                ">{heading}</div>
                <div style="
                    color:#94A9C4;
                    font-size:11px;
                    line-height:1.6;
                ">{description}</div>
            </div>
            """, unsafe_allow_html=True)

    st.markdown(
        f"""
        <div style="
            color:{font_color};
            font-size:19px;
            font-weight:750;
            margin:8px 0 4px;
        ">Visualization Gallery</div>
        <div style="
            color:#8298B4;
            font-size:11px;
            letter-spacing:1px;
            margin-bottom:16px;
        ">INTERACTIVE SHOWCASE</div>
        """,
        unsafe_allow_html=True,
    )

    def style_chart(fig):
        fig.update_layout(
            template="plotly_dark" if dark else "plotly_white",
            paper_bgcolor=background,
            plot_bgcolor=background,
            font=dict(
                family="Inter, Segoe UI, sans-serif",
                color=font_color,
            ),
            margin=dict(l=20, r=20, t=55, b=35),
            height=320,
            showlegend=True,
            legend=dict(
                orientation="h",
                y=-0.2,
                x=0,
            ),
            transition=dict(duration=700),
        )
        fig.update_xaxes(
            gridcolor=grid_color,
            zerolinecolor=grid_color,
        )
        fig.update_yaxes(
            gridcolor=grid_color,
            zerolinecolor=grid_color,
        )
        return fig

    # 1. Donut chart.
    donut = px.pie(
        sales,
        names="Category",
        values="Sales",
        hole=0.66,
        title="Sales Distribution",
        color_discrete_sequence=[
            "#38BDF8", "#6366F1", "#14B8A6",
            "#A78BFA", "#F59E0B",
        ],
    )
    donut.update_traces(
        textposition="inside",
        textinfo="percent",
        marker=dict(line=dict(color=background, width=3)),
    )
    donut.update_layout(
        annotations=[dict(
            text="SALES",
            x=0.5,
            y=0.5,
            showarrow=False,
            font=dict(size=15, color=font_color),
        )]
    )

    # 2. Bar chart.
    bar = px.bar(
        performance,
        x="Product",
        y="Growth",
        title="Product Performance",
        color="Growth",
        color_continuous_scale=["#1D4ED8", "#38BDF8"],
    )
    bar.update_traces(
        marker_line_width=0,
        hovertemplate="%{x}<br>Growth: %{y}%<extra></extra>",
    )
    bar.update_layout(coloraxis_showscale=False)

    # 3. Line chart.
    line = px.line(
        monthly,
        x="Month",
        y="Revenue",
        title="Revenue Trend",
        markers=True,
    )
    line.update_traces(
        line=dict(color="#38BDF8", width=3),
        marker=dict(size=9, color="#818CF8"),
        fill="tozeroy",
        fillcolor="rgba(56,189,248,0.10)",
    )

    # 4. Scatter chart.
    scatter = px.scatter(
        customers,
        x="Marketing Spend",
        y="Conversions",
        color="Segment",
        title="Marketing vs Conversions",
        size="Conversions",
        color_discrete_sequence=[
            "#38BDF8", "#818CF8", "#2DD4BF"
        ],
    )
    scatter.update_traces(
        marker=dict(
            opacity=0.85,
            line=dict(width=1, color=background),
        )
    )

    # -------------------------------------------------
    # CHART ANIMATIONS
    # -------------------------------------------------

     # 1. Donut: smooth continuous rotation.
    donut.frames = [
        go.Frame(
            data=[go.Pie(rotation=angle)],
            traces=[0],
            name=f"donut_{angle}",
        )
        for angle in range(0, 361, 5)
    ]

    # 2. Bar: gentle pulsing animation.
    bar.frames = [
        go.Frame(
            data=[
                go.Bar(
                    y=(
                        performance["Growth"]
                        * (1 + 0.035 * math.sin(step * 2 * math.pi / 24))
                    ).tolist()
                )
            ],
            traces=[0],
            name=f"bar_{step}",
        )
        for step in range(24)
    ]

           # 3. Revenue Trend: smooth rise from 28 to 40, then fall to 28.

    revenue_values = (
        [28 + step * 0.5 for step in range(25)]
        + [40 - step * 0.5 for step in range(1, 25)]
    )

    revenue_x = [
        index * 5 / (len(revenue_values) - 1)
        for index in range(len(revenue_values))
    ]

    # Start at 28.
    line.data[0].x = [revenue_x[0]]
    line.data[0].y = [revenue_values[0]]

    # Keep the zero baseline visible.
    line.update_yaxes(
        range=[0, 45],
        rangemode="tozero",
    )

    # Preserve the existing month labels.
    line.update_xaxes(
        type="linear",
        range=[0, 5],
        tickmode="array",
        tickvals=[0, 1, 2, 3, 4, 5],
        ticktext=monthly["Month"].tolist(),
    )

    line.update_traces(line_shape="spline")

    line_frames = []

    # Gradually reveal the complete rising and falling line.
    for step in range(1, len(revenue_values) + 1):
        line_frames.append(
            go.Frame(
                data=[
                    go.Scatter(
                        x=revenue_x[:step],
                        y=revenue_values[:step],
                    )
                ],
                traces=[0],
                name=f"revenue_{step}",
            )
        )

    line.frames = line_frames

    # 4. Scatter: gently moves individual points.
    scatter_frames = []

    for step in range(24):
        animated_traces = []
        trace_indexes = []
        point_index = 0

        for trace_index, trace in enumerate(scatter.data):
            animated_x = []
            animated_y = []

            for x_value, y_value in zip(trace.x, trace.y):
                phase = (
                    step * 2 * math.pi / 24
                    + point_index * 0.7
                )

                animated_x.append(
                    float(x_value) + math.sin(phase) * 0.45
                )
                animated_y.append(
                    float(y_value) + math.cos(phase) * 0.55
                )

                point_index += 1

            animated_traces.append(
                go.Scatter(
                    x=animated_x,
                    y=animated_y,
                )
            )
            trace_indexes.append(trace_index)

        scatter_frames.append(
            go.Frame(
                data=animated_traces,
                traces=trace_indexes,
                name=f"scatter_{step}",
            )
        )

    scatter.frames = scatter_frames

    # -------------------------------------------------
    # DISPLAY ANIMATED CHARTS
    # -------------------------------------------------

    figures = [
        donut,
        bar,
        line,
        scatter,
    ]

    for index in range(0, len(figures), 2):
        columns = st.columns(2)

        for offset, col in enumerate(columns):
            chart_index = index + offset

            if chart_index < len(figures):
                with col:
                    with st.container(border=True):
                        fig = style_chart(figures[chart_index])

                        
                        chart_id = f"vizora_animation_{chart_index}"

                        # Get the exact frame names for this chart.
                        frame_names = [
                            frame.name for frame in fig.frames
                        ]

                        animation_script = """
                        const gd = document.getElementById('__PLOT_ID__');
                        const frameNames = __FRAME_NAMES__;

                        function playFrames() {
                            if (
                                !gd ||
                                !window.Plotly ||
                                frameNames.length === 0
                            ) {
                                return;
                            }

                            Plotly.animate(
                                gd,
                                frameNames,
                                {
                                  frame: {duration: 60, redraw: true},
                                    transition: {duration: 60, easing: "linear"},
                                    mode: "immediate"
                                }
                            ).then(() => {
                                window.setTimeout(playFrames, 250);
                            }).catch((error) => {
                                console.error(
                                    "Vizora animation error:",
                                    error
                                );
                            });
                        }

                        playFrames();
                        """

                        animation_script = (
                            animation_script
                            .replace("__PLOT_ID__", "{plot_id}")
                            .replace(
                                "__FRAME_NAMES__",
                                json.dumps(frame_names)
                            )
                        )

                        chart_html = fig.to_html(
                            full_html=False,
                            include_plotlyjs="cdn",
                            div_id=chart_id,
                            post_script=animation_script,
                            config={
                                "displaylogo": False,
                                "responsive": True,
                            },
                        )

                        components.html(
                            chart_html,
                            height=370,
                            scrolling=False,
                        )




def render_upload(frame: pd.DataFrame) -> None:
    show_hero("Dataset intake", "Bring your own signal.", "Upload CSV or Excel files and Vizora will profile the structure before you start exploring. The synthetic demo remains available as a clean baseline.")
    st.markdown('<div class="section-kicker">Current dataset</div>', unsafe_allow_html=True)
    profile = profile_dataset(frame)
    cols = st.columns(4)
    for col, label, value in zip(cols, ["Source", "Rows", "Columns", "Missing cells"], [st.session_state.dataset_name, f"{profile['rows']:,}", str(profile['columns']), str(profile['missing_cells'])]):
        with col:
            metric_card(label, value, "Loaded and validated", f"upload-metric-{label.lower().replace(' ', '-')}")
    st.markdown('<div class="section-kicker">Preview</div>', unsafe_allow_html=True)
    st.dataframe(frame.head(12), use_container_width=True, hide_index=True)
    with st.expander("Column types and missing values", expanded=True):
        schema = pd.DataFrame({"Column": frame.columns, "Type": frame.dtypes.astype(str).values, "Missing": frame.isna().sum().values, "Unique": frame.nunique(dropna=True).values})
        st.dataframe(schema, use_container_width=True, hide_index=True)


def render_explorer(frame: pd.DataFrame) -> None:
    show_hero("Data explorer", "Interrogate every row.", "Search across the table, focus a field, sort the result, and download the exact slice you are reviewing.")
    columns = frame.columns.tolist()
    controls = st.columns([1.5, 1.2, 1.2, 1, 1.2], gap="small")
    with controls[0]: search = st.text_input("Search records", placeholder="Search any value…", key="data-search-input")
    with controls[1]: filter_column = st.selectbox("Filter column", ["None"] + columns, key="data-filter-column-select")
    with controls[2]: filter_value = st.text_input("Contains", placeholder="Value", key="data-filter-value-input")
    with controls[3]: sort_column = st.selectbox("Sort by", ["None"] + columns, key="data-sort-column-select")
    with controls[4]: ascending = st.toggle("Ascending", value=True, key="data-sort-ascending-toggle")
    selected_columns = st.multiselect("Visible columns", columns, default=columns, key="data-visible-columns-select")
    result = apply_explorer_filters(frame, search, None if filter_column == "None" else filter_column, filter_value, None if sort_column == "None" else sort_column, ascending, selected_columns)
    st.markdown(f'<div class="section-kicker">{len(result):,} matching records</div>', unsafe_allow_html=True)
    st.dataframe(result, use_container_width=True, height=500, hide_index=True)
    stats, quality = st.tabs(["Descriptive statistics", "Quality checks"])
    with stats:
        summary = describe_numeric(result)
        if summary.empty: st.info("No numerical columns available for descriptive statistics.")
        else: st.dataframe(summary.round(3), use_container_width=True, hide_index=True)
    with quality:
        q = pd.DataFrame({"Column": columns, "Missing": frame.isna().sum().values, "Missing %": (frame.isna().mean() * 100).round(2).values, "Unique": frame.nunique(dropna=True).values})
        st.dataframe(q, use_container_width=True, hide_index=True)
    st.download_button("Download current CSV slice", result.to_csv(index=False).encode("utf-8"), "vizora-data-slice.csv", "text/csv", key="export-csv-btn")


def render_studio(frame: pd.DataFrame) -> None:
    st.markdown("""
<div class="studio-heading">
    <div class="eyebrow">VIZORA / VISUALIZATION LAB</div>
    <h1>Visualization Studio</h1>
    <p>Explore your data through interactive visual analytics.</p>
</div>
""", unsafe_allow_html=True)
    numeric = frame.select_dtypes(include="number").columns.tolist()
    categorical = frame.select_dtypes(exclude="number").columns.tolist()
    all_columns = frame.columns.tolist()
    left, right = st.columns([.34, .66], gap="large")

    with left:
        with st.form("vizora_chart_settings_form"):

            chart_type = st.selectbox("Visualization", CHART_TYPES, key="chart-type-selector")

            library_options = ["Plotly", "Seaborn", "Matplotlib"] if chart_type != "Pair Plot" else ["Seaborn"]
            library = st.selectbox("Visualization library", library_options, key="chart-library-selector")

            # Updated: separate title state for each chart type
            title = st.text_input(
                "Chart title",
                value=f"{chart_type} · {st.session_state.dataset_name}",
                key=f"chart-title-input-{chart_type}"
            )

            x: str | None = None
            y: str | None = None
            category: str | None = None
            color: str | None = None
            aggregation_label = "Sum"

            if chart_type in {"Bar Chart", "Line Chart", "Pie Chart", "Donut Chart", "Area Chart"}:
                x = st.selectbox("Category / X-axis", categorical + all_columns, key="chart-x-axis-select")
                y = st.selectbox("Numerical / Y-axis", numeric, key="chart-y-axis-select") if numeric else None

                if chart_type in {"Bar Chart", "Line Chart", "Area Chart"}:
                    aggregation_label = st.selectbox(
                        "Aggregation",
                        list({"Sum": "sum", "Average": "mean", "Median": "median", "Count": "count"}),
                        key="chart-aggregation-select"
                    )
                else:
                    aggregation_label = "Sum"

                color = st.selectbox("Color grouping (optional)", ["None"] + categorical, key="chart-color-select")

            elif chart_type in {"Histogram", "Count Plot"}:
                x = st.selectbox("Field", numeric if chart_type == "Histogram" and numeric else all_columns, key="chart-x-axis-select")
                color = st.selectbox("Color grouping (optional)", ["None"] + categorical, key="chart-color-select")
                y = numeric[0] if numeric else None
                aggregation_label = "Sum"

            elif chart_type in {"Scatter Plot"}:
                x = st.selectbox("X-axis", numeric, key="chart-x-axis-select") if numeric else None
                y = st.selectbox("Y-axis", [column for column in numeric if column != x] or numeric, key="chart-y-axis-select") if numeric else None
                category = st.selectbox("Bubble size (optional)", ["None"] + numeric, key="chart-category-select")
                color = st.selectbox("Color grouping (optional)", ["None"] + categorical, key="chart-color-select")
                aggregation_label = "Sum"

            elif chart_type in {"Box Plot", "Violin Plot"}:
                x = st.selectbox("Category (optional)", ["None"] + categorical, key="chart-x-axis-select")
                x = None if x == "None" else x
                y = st.selectbox("Numerical field", numeric, key="chart-y-axis-select") if numeric else None
                color = st.selectbox("Color grouping (optional)", ["None"] + categorical, key="chart-color-select")
                aggregation_label = "Sum"

            elif chart_type == "Heatmap":
                aggregation_label = "Sum"
                st.caption("Uses every numerical field to show Pearson correlation.")

            else:
                category = st.selectbox("Hue (optional)", ["None"] + categorical, key="chart-category-select")
                category = None if category == "None" else category
                aggregation_label = "Sum"

            animate = False
            time_column = None

            if chart_type in {"Bar Chart", "Line Chart", "Scatter Plot"}:
                animate = st.toggle("Enable meaningful animation", value=False, key="chart-animation-toggle")

                if animate:
                    time_candidates = [
                        column for column in all_columns
                        if "date" in column.lower()
                        or "time" in column.lower()
                        or pd.api.types.is_datetime64_any_dtype(frame[column])
                    ]

                    time_column = st.selectbox(
                        "Frame / timeline field",
                        ["None"] + time_candidates,
                        key="chart-time-column-select"
                    )
                    time_column = None if time_column == "None" else time_column

                    st.select_slider(
                        "Animation speed",
                        options=["0.5×", "1.0×", "1.5×", "2.0×"],
                        value="1.0×",
                        key="chart-animation-speed-slider"
                    )

            generate = st.form_submit_button(
                "Generate visualization",
                use_container_width=True
            )

    with right:
        if generate:
            try:
                figure = create_chart(
                    frame,
                    chart_type,
                    x,
                    y,
                    category,
                    None if color == "None" else color,
                    aggregation_label,
                    title,
                    "plotly_white" if st.session_state.theme == "light" else "plotly_dark",
                    library,
                    animate,
                    time_column
                )

                st.session_state.last_figure = figure
                st.session_state.last_chart_config = {
                    "chart_type": chart_type,
                    "title": title
                }

                st.success("Visualization ready")

            except ValueError as exc:
                st.error(str(exc))

            except Exception as exc:
                st.error(f"Chart generation failed safely: {exc}")

        figure = st.session_state.get("last_figure")

        if figure is None:
            st.markdown(
                '<div class="studio-panel" data-testid="chart-empty-state">'
                '<div class="metric-label">Canvas</div>'
                '<h3>Choose a visual to begin</h3>'
                '<p style="color:#94A3B8">The selected chart will appear here with native hover, zoom, legend, and timeline controls when supported.</p>'
                '</div>',
                unsafe_allow_html=True
            )

        elif hasattr(figure, "to_html"):
            import streamlit.components.v1 as components

            chart_html = figure.to_html(
                full_html=False,
                include_plotlyjs="cdn",
                config={
                    "displaylogo": False,
                    "responsive": True,
                    "scrollZoom": True,
                },
            )

            components.html(
                f"""
                <div class="vizora-chart-entrance">
                    {chart_html}
                </div>

                <style>
                    .vizora-chart-entrance {{
                        opacity: 0;
                        transform: translateY(18px) scale(0.985);
                        animation: vizoraChartReveal 900ms ease-out forwards;
                    }}

                    @keyframes vizoraChartReveal {{
                        to {{
                            opacity: 1;
                            transform: translateY(0) scale(1);
                        }}
                    }}
                </style>
                """,
                height=580,
                scrolling=False,
            )

        else:
            st.pyplot(figure, clear_figure=False, use_container_width=True)

        if figure is not None:
            download_html = figure_as_html(figure)
            download_png = figure_as_png(figure)

            d1, d2 = st.columns(2)

            with d1:
                if download_html:
                    st.download_button(
                        "Export interactive HTML",
                        download_html,
                        "vizora-chart.html",
                        "text/html",
                        key="export-html-btn"
                    )

            with d2:
                if download_png:
                    st.download_button(
                        "Export high-resolution PNG",
                        download_png,
                        "vizora-chart.png",
                        "image/png",
                        key="export-png-btn"
                    )
                else:
                    st.caption("PNG export is unavailable for this chart in the current runtime.")


def render_storytelling(frame: pd.DataFrame) -> None:
    import json
    import numpy as np
    import pandas as pd
    import plotly.graph_objects as go
    import plotly.express as px
    import streamlit as st

    # =========================================================
    # DATA VALIDATION
    # =========================================================
    show_hero(
        "Data storytelling",
        "Turn data into a compelling story.",
        "Discover important findings, understand patterns, visualize trends, "
        "and transform your analysis into a professional presentation."
    )

    if frame is None or frame.empty:
        st.info("Upload a dataset to generate its story.")
        return

    data = frame.copy()

    numeric_columns = data.select_dtypes(
        include="number"
    ).columns.tolist()

    categorical_columns = [
        col for col in data.columns
        if (
            pd.api.types.is_object_dtype(data[col])
            or isinstance(data[col].dtype, pd.CategoricalDtype)
            or pd.api.types.is_bool_dtype(data[col])
        )
        and data[col].nunique(dropna=True) <= 100
    ]

    date_columns = [
        col for col in data.columns
        if pd.api.types.is_datetime64_any_dtype(data[col])
    ]

    insights = build_insights(data)

    dark = st.session_state.get("theme", "dark") != "light"
    template = "plotly_dark" if dark else "plotly_white"

    # =========================================================
    # 01. KEY FINDINGS
    # =========================================================
    st.markdown(
        '<div class="section-kicker">01 · Key findings</div>',
        unsafe_allow_html=True
    )
    st.markdown("### The most important discoveries")
    st.caption(
        "A focused overview of the most meaningful observations "
        "identified in your dataset."
    )

    if insights:
        for start in range(0, len(insights), 2):
            columns = st.columns(2, gap="large")

            for column, insight in zip(
                columns, insights[start:start + 2]
            ):
                with column:
                    with st.container(border=True):
                        insight_card(insight)
    else:
        st.info("No automated findings are available for this dataset.")

    # =========================================================
    # 02. PRESENTATION-STYLE STORY
    # =========================================================
    st.markdown("")
    st.markdown(
        '<div class="section-kicker">02 · Generated data story</div>',
        unsafe_allow_html=True
    )
    st.markdown("### Your dataset, explained as a story")
    st.caption(
        "A structured analytical presentation with an introduction, "
        "major findings, patterns, interpretation, and recommendations."
    )

    story_style = st.selectbox(
        "Presentation style",
        [
            "Professional analytical",
            "Executive presentation",
            "Business intelligence",
            "Research and academic",
            "Simple explanatory"
        ],
        key="story_presentation_style"
    )

    # Generate evidence-based paragraphs from actual data.
    story_paragraphs = []

    # Paragraph 1: Introduction
    story_paragraphs.append(
        "This analysis explores the available dataset to identify "
        "meaningful observations, relationships, and patterns. "
        "The objective is to understand what the recorded information "
        "reveals and highlight findings that can support informed decisions."
    )

    # Paragraph 2: Numerical findings
    if numeric_columns:
        numerical_findings = []

        for col in numeric_columns[:8]:
            values = pd.to_numeric(
                data[col], errors="coerce"
            ).dropna()

            if values.empty:
                continue

            numerical_findings.append(
                f"{col} has an average of {values.mean():,.2f}, "
                f"with a minimum of {values.min():,.2f} "
                f"and maximum of {values.max():,.2f}."
            )

        if numerical_findings:
            story_paragraphs.append(
                "The numerical analysis reveals the following observations: "
                + " ".join(numerical_findings)
            )
    else:
        story_paragraphs.append(
            "The dataset does not contain numerical variables suitable "
            "for numerical trend analysis. Its available categorical "
            "information can still reveal useful group-level patterns."
        )

    # Paragraph 3: Category findings
    if categorical_columns:
        category_findings = []

        for col in categorical_columns[:5]:
            counts = data[col].value_counts(dropna=True)

            if counts.empty:
                continue

            category_findings.append(
                f"In {col}, '{counts.index[0]}' is the most frequently "
                f"observed category with {counts.iloc[0]:,} occurrences."
            )

        if category_findings:
            story_paragraphs.append(
                "The category-level analysis highlights these findings: "
                + " ".join(category_findings)
            )

    # Paragraph 4: Trends and relationships
    trend_findings = []

    for col in numeric_columns[:8]:
        values = pd.to_numeric(
            data[col], errors="coerce"
        ).dropna()

        if len(values) < 3:
            continue

        x = np.arange(len(values))
        slope = np.polyfit(x, values.to_numpy(), 1)[0]

        if slope > 0:
            direction = "an upward direction"
        elif slope < 0:
            direction = "a downward direction"
        else:
            direction = "a relatively stable direction"

        trend_findings.append(
            f"{col} shows {direction} across the available observations."
        )

    if trend_findings:
        story_paragraphs.append(
            "The trend analysis identifies the following movements: "
            + " ".join(trend_findings[:5])
            + " These are observed directions, not guaranteed future outcomes."
        )
    else:
        story_paragraphs.append(
            "There is insufficient numerical or chronological information "
            "to establish meaningful trends or future movement."
        )

    # Paragraph 5: Recommendations
    story_paragraphs.append(
        "Recommended next steps include investigating the strongest "
        "observed patterns, comparing important categories, checking "
        "unusual observations, and collecting additional relevant data "
        "where necessary. Any business or strategic decision should "
        "consider the context behind these findings."
    )

    story_text = "\n\n".join(story_paragraphs)

    with st.container(border=True):
        st.markdown("**Presentation narrative**")

        for index, paragraph in enumerate(story_paragraphs, 1):
            st.markdown(f"**{index}.** {paragraph}")

        st.divider()

        st.download_button(
            "Download presentation story",
            story_text,
            "vizora-presentation-story.txt",
            "text/plain",
            key="story_download_presentation",
            use_container_width=True
        )

    # =========================================================
    # 03. TREND VISUALIZATION
    # =========================================================
    st.markdown("")
    st.markdown(
        '<div class="section-kicker">03 · Trend visualization</div>',
        unsafe_allow_html=True
    )
    st.markdown("### See where your data is moving")
    st.caption(
        "Explore the direction of a numerical variable and an "
        "illustrative projection based on its historical observations."
    )

    if numeric_columns:
        selected_metric = st.selectbox(
            "Choose a variable",
            numeric_columns,
            key="story_trend_metric"
        )

        values = pd.to_numeric(
            data[selected_metric], errors="coerce"
        ).dropna().reset_index(drop=True)

        if len(values) >= 3:
            x = np.arange(len(values))
            y = values.to_numpy(dtype=float)

            slope, intercept = np.polyfit(x, y, 1)
            fitted = slope * x + intercept
            residuals = y - fitted

            residual_std = (
                float(np.std(residuals, ddof=1))
                if len(residuals) > 2 else 0
            )

            forecast_steps = max(3, min(8, len(y) // 4))
            future_x = np.arange(
                len(y), len(y) + forecast_steps
            )

            future_y = slope * future_x + intercept

            upper_band = future_y + residual_std
            lower_band = future_y - residual_std

            if slope > 0:
                direction = "Upward"
                direction_color = "#EF4444"
            elif slope < 0:
                direction = "Downward"
                direction_color = "#EF4444"
            else:
                direction = "Stable"
                direction_color = "#94A3B8"

            with st.container(border=True):
                metric_columns = st.columns(3, gap="large")

                metric_columns[0].metric(
                    "Trend direction",
                    direction
                )

                metric_columns[1].metric(
                    "Average value",
                    f"{values.mean():,.2f}"
                )

                metric_columns[2].metric(
                    "Trend slope",
                    f"{slope:,.4f}"
                )

                fig = go.Figure()

                # Historical trend line
                fig.add_trace(go.Scatter(
                    x=x,
                    y=y,
                    mode="lines",
                    name="Historical values",
                    line=dict(
                        color="#EF4444",
                        width=2.5
                    ),
                    hovertemplate="Observation %{x}<br>Value %{y:,.2f}<extra></extra>"
                ))

                # Glowing trend effect
                fig.add_trace(go.Scatter(
                    x=x,
                    y=y,
                    mode="markers",
                    showlegend=False,
                    marker=dict(
                        size=11,
                        color="rgba(239,68,68,0.18)",
                        line=dict(width=0)
                    ),
                    hoverinfo="skip"
                ))

                # Main observation points
                fig.add_trace(go.Scatter(
                    x=x,
                    y=y,
                    mode="markers",
                    name="Observed points",
                    marker=dict(
                        size=5,
                        color="#F87171",
                        line=dict(
                            color="#FFFFFF",
                            width=1
                        )
                    )
                ))

                # Historical fitted trend
                fig.add_trace(go.Scatter(
                    x=x,
                    y=fitted,
                    mode="lines",
                    name="Trend direction",
                    line=dict(
                        color="#FCA5A5",
                        width=2,
                        dash="dot"
                    )
                ))

                # Forecast uncertainty band
                fig.add_trace(go.Scatter(
                    x=np.concatenate([future_x, future_x[::-1]]),
                    y=np.concatenate([upper_band, lower_band[::-1]]),
                    fill="toself",
                    fillcolor="rgba(239,68,68,0.12)",
                    line=dict(color="rgba(0,0,0,0)"),
                    name="Projection range",
                    hoverinfo="skip"
                ))

                # Illustrative projection
                fig.add_trace(go.Scatter(
                    x=future_x,
                    y=future_y,
                    mode="lines+markers",
                    name="Illustrative projection",
                    line=dict(
                        color="#EF4444",
                        width=2.5,
                        dash="dash"
                    ),
                    marker=dict(
                        size=8,
                        color="#EF4444",
                        line=dict(
                            color="#FFFFFF",
                            width=1
                        )
                    )
                ))

                fig.update_layout(
                    template=template,
                    height=470,
                    title=f"{selected_metric} · Historical trend and projection",
                    xaxis_title="Observation sequence",
                    yaxis_title=selected_metric,
                    hovermode="x unified",
                    margin=dict(l=20, r=20, t=65, b=35),
                    legend=dict(
                        orientation="h",
                        yanchor="bottom",
                        y=1.02,
                        xanchor="left",
                        x=0
                    )
                )

                st.plotly_chart(
                    fig,
                    use_container_width=True,
                    config={"displaylogo": False}
                )

                st.caption(
                    "Projection is a simple linear extrapolation, not an "
                    "AI forecast. The shaded band represents residual "
                    "variation around the fitted historical trend; it is "
                    "not a statistically validated prediction interval. "
                    "Observations are shown in their existing row order."
                )

        else:
            st.info(
                "At least three valid numerical observations are needed "
                "to display a trend."
            )
    else:
        st.info("No numerical fields are available for trend visualization.")

    # =========================================================
    # 04. CATEGORY COMPARISON
    # =========================================================
    st.markdown("")
    st.markdown(
        '<div class="section-kicker">04 · Category comparison</div>',
        unsafe_allow_html=True
    )
    st.markdown("### Compare categories and segments")

    if categorical_columns:
        category = st.selectbox(
            "Choose a category",
            categorical_columns,
            key="story_category"
        )

        counts = (
            data[category]
            .value_counts()
            .head(12)
            .sort_values(ascending=True)
        )

        with st.container(border=True):
            category_fig = go.Figure(
                go.Bar(
                    x=counts.values,
                    y=counts.index.astype(str),
                    orientation="h",
                    marker=dict(
                        color=counts.values,
                        colorscale=[
                            [0, "#7F1D1D"],
                            [0.5, "#DC2626"],
                            [1, "#F87171"]
                        ],
                        line=dict(width=0)
                    )
                )
            )

            category_fig.update_layout(
                template=template,
                height=max(350, len(counts) * 38),
                title=f"Distribution by {category}",
                xaxis_title="Occurrences",
                yaxis_title=category,
                margin=dict(l=20, r=20, t=60, b=30)
            )

            st.plotly_chart(
                category_fig,
                use_container_width=True,
                config={"displaylogo": False}
            )
    else:
        st.info(
            "No suitable categorical variables are available for comparison."
        )

    # =========================================================
    # 05. ANOMALY DETECTION
    # =========================================================
    st.markdown("")
    st.markdown(
        '<div class="section-kicker">05 · Anomaly detection</div>',
        unsafe_allow_html=True
    )
    st.markdown("### Discover unusual observations")

    if numeric_columns:
        anomaly_metric = st.selectbox(
            "Select a variable for anomaly detection",
            numeric_columns,
            key="story_anomaly_metric"
        )

        anomaly_values = pd.to_numeric(
            data[anomaly_metric], errors="coerce"
        ).dropna()

        if len(anomaly_values) >= 5:
            q1 = anomaly_values.quantile(0.25)
            q3 = anomaly_values.quantile(0.75)
            iqr = q3 - q1

            lower_limit = q1 - 1.5 * iqr
            upper_limit = q3 + 1.5 * iqr

            anomalies = anomaly_values[
                (anomaly_values < lower_limit)
                | (anomaly_values > upper_limit)
            ]

            with st.container(border=True):
                if anomalies.empty:
                    st.success(
                        "No outliers were detected using the IQR method."
                    )
                else:
                    st.warning(
                        f"{len(anomalies)} unusual observations detected."
                    )

                    anomaly_fig = go.Figure()

                    anomaly_fig.add_trace(go.Scatter(
                        x=anomaly_values.index,
                        y=anomaly_values.values,
                        mode="lines",
                        name="Observations",
                        line=dict(
                            color="#64748B",
                            width=1.5
                        )
                    ))

                    anomaly_fig.add_trace(go.Scatter(
                        x=anomalies.index,
                        y=anomalies.values,
                        mode="markers",
                        name="Potential anomalies",
                        marker=dict(
                            size=12,
                            color="#EF4444",
                            line=dict(
                                color="#FCA5A5",
                                width=2
                            )
                        )
                    ))

                    anomaly_fig.update_layout(
                        template=template,
                        height=380,
                        title=f"Potential anomalies · {anomaly_metric}",
                        xaxis_title="Original row index",
                        yaxis_title=anomaly_metric
                    )

                    st.plotly_chart(
                        anomaly_fig,
                        use_container_width=True,
                        config={"displaylogo": False}
                    )

                    st.dataframe(
                        data.loc[anomalies.index],
                        use_container_width=True,
                        hide_index=True
                    )

                st.caption(
                    "Outliers are statistical flags, not necessarily errors."
                )
        else:
            st.info(
                "At least five numerical observations are required "
                "for IQR-based anomaly detection."
            )

    # =========================================================
    # 06. ACTIONABLE RECOMMENDATIONS
    # =========================================================
    st.markdown("")
    st.markdown(
        '<div class="section-kicker">06 · Recommendations</div>',
        unsafe_allow_html=True
    )
    st.markdown("### What should be explored next?")

    recommendations = []

    if numeric_columns:
        recommendations.append(
            "Investigate the numerical variables with the largest "
            "variation to understand what may be driving their differences."
        )

    if categorical_columns:
        recommendations.append(
            "Compare the leading and lowest-frequency categories "
            "to identify meaningful differences between segments."
        )

    if date_columns:
        recommendations.append(
            "Explore chronological comparisons to investigate "
            "seasonality and changes over time."
        )

    if len(numeric_columns) >= 2:
        recommendations.append(
            "Investigate relationships between numerical variables. "
            "Use additional domain evidence before making causal claims."
        )

    recommendations.append(
        "Validate unusual observations against their original records "
        "before using them in important decisions."
    )

    with st.container(border=True):
        for index, recommendation in enumerate(recommendations, 1):
            st.markdown(f"**{index}.** {recommendation}")

    # =========================================================
    # 07. AI STORY CONTEXT
    # =========================================================
    st.markdown("")
    st.markdown(
        '<div class="section-kicker">07 · AI story assistant</div>',
        unsafe_allow_html=True
    )
    st.markdown("### Prepare your analysis for AI")

    st.caption(
        "Generate a structured context containing analytical findings "
        "and dataset evidence for an AI model."
    )

    analysis_context = {
        "presentation_style": story_style,
        "numerical_summary": (
            data[numeric_columns]
            .describe()
            .round(3)
            .to_dict()
            if numeric_columns else {}
        ),
        "category_distributions": {
            str(col): {
                str(key): int(value)
                for key, value in data[col]
                .value_counts()
                .head(12)
                .items()
            }
            for col in categorical_columns
        },
        "date_fields": [str(col) for col in date_columns],
        "verified_insights": [
            str(item) for item in insights
        ],
        "computed_narrative": story_text,
        "instructions": [
            "Analyze all supplied evidence.",
            "Generate at least five substantial presentation-style paragraphs.",
            "Explain important findings, trends, category comparisons and anomalies.",
            "Give practical recommendations supported by the evidence.",
            "Do not invent figures or business context.",
            "Clearly distinguish historical observations from future predictions.",
            "Do not repeat generic dataset metadata.",
            "Do not claim correlation proves causation."
        ]
    }

    ai_prompt = f"""
You are an expert data analyst and professional presentation storyteller.

Analyze the following dataset evidence and produce a polished,
presentation-ready data story.

PRESENTATION STYLE:
{story_style}

DATA EVIDENCE:
{json.dumps(analysis_context, indent=2, default=str)}

REQUIRED OUTPUT:

1. An engaging presentation title.
2. An introduction explaining the subject of the analysis.
3. At least five meaningful paragraphs explaining the findings.
4. Important numerical trends and category comparisons.
5. Anomalies and unusual patterns, if supported by evidence.
6. A clear explanation of what the findings indicate.
7. Practical recommendations and possible next steps.
8. A concise professional conclusion.

IMPORTANT:
Never invent values, percentages, causes, industry context, or forecasts.
Do not repeat total records, total columns, or generic dataset statistics.
Use actual evidence. If something cannot be established, say so.
Write in natural, professional presentation language.
"""

    with st.container(border=True):
        st.markdown("**AI analysis context**")

        st.text_area(
            "Prompt for AI story generation",
            value=ai_prompt,
            height=320,
            key="story_ai_context"
        )

        st.download_button(
            "Download AI analysis prompt",
            ai_prompt,
            "vizora-ai-story-context.txt",
            "text/plain",
            key="story_ai_download",
            use_container_width=True
        )

    # =========================================================
    # 08. EXPORT
    # =========================================================
    st.markdown("")
    st.markdown(
        '<div class="section-kicker">08 · Export presentation</div>',
        unsafe_allow_html=True
    )
    st.markdown("### Take your story with you")

    with st.container(border=True):
        st.markdown("**Presentation content**")
        st.caption(
            "Export the computed narrative and AI analysis context "
            "for further editing or presentation preparation."
        )

        export_content = (
            "VIZORA — DATA STORYTELLING\n\n"
            + story_text
            + "\n\n"
            + "AI ANALYSIS CONTEXT\n\n"
            + ai_prompt
        )

        st.download_button(
            "Export complete storytelling report",
            export_content,
            "vizora-storytelling-report.txt",
            "text/plain",
            key="story_export_complete",
            use_container_width=True
        )


def render_reports(frame: pd.DataFrame) -> None:
    import io
    import html
    import re
    from datetime import datetime

    insights = build_insights(frame)
    figure = st.session_state.get("last_figure")

    dark = st.session_state.theme != "light"
    panel = "rgba(15, 29, 49, 0.76)" if dark else "rgba(255,255,255,0.90)"
    border = "rgba(56,189,248,0.22)" if dark else "rgba(37,99,235,0.18)"
    heading = "#E2EAF5" if dark else "#172033"
    muted = "#94A9C4" if dark else "#64748B"

    # --------------------------------------------------
    # Insight extraction and cleaning
    # --------------------------------------------------

    def decode_html(value):
        text = str(value or "").strip()

        for _ in range(5):
            decoded = html.unescape(text)
            if decoded == text:
                break
            text = decoded

        return text.replace("`", "").strip()

    def clean_insight_text(value):
        if value is None:
            return "—"

        text = decode_html(value)
        text = re.sub(r"<[^>]*>", " ", text)
        text = re.sub(r"\s+", " ", text).strip()

        if text.lower() in ("", "none", "nan", "null"):
            return "—"

        return text

    def extract_class_content(source, class_name):
        source = decode_html(source)

        pattern = (
            r'<div\b(?=[^>]*\bclass\s*=\s*["\'][^"\']*\b'
            + re.escape(class_name)
            + r'\b[^"\']*["\'])[^>]*>(.*?)</div>'
        )

        match = re.search(pattern, source, flags=re.IGNORECASE | re.DOTALL)

        if match:
            return clean_insight_text(match.group(1))

        return None

    insight_rows = []

    for item in insights or []:
        if isinstance(item, dict):
            title = item.get("title", "Insight")
            raw_value = item.get("value", "")
            raw_description = item.get(
                "description",
                item.get("detail", ""),
            )

            # Recover value and description if HTML was embedded
            # inside either field.
            combined_content = (
                f"{raw_value} {raw_description}"
            )

            embedded_value = extract_class_content(
                combined_content,
                "report-insight-value",
            )

            embedded_description = extract_class_content(
                combined_content,
                "report-insight-description",
            )

            if embedded_value is not None:
                raw_value = embedded_value

            if embedded_description is not None:
                raw_description = embedded_description

            insight_rows.append({
                "Title": clean_insight_text(title),
                "Value": clean_insight_text(raw_value),
                "Description": clean_insight_text(raw_description),
            })

        else:
            insight_rows.append({
                "Title": "Insight",
                "Value": "—",
                "Description": clean_insight_text(item),
            })

    insights_frame = pd.DataFrame(
        insight_rows,
        columns=["Title", "Value", "Description"],
    )

    # --------------------------------------------------
    # Report styling
    # --------------------------------------------------

    st.markdown(f"""
    <style>
    .report-hero {{
        position:relative;
        overflow:hidden;
        padding:30px;
        margin-bottom:22px;
        border:1px solid {border};
        border-radius:20px;
        background:
            radial-gradient(circle at 90% 10%,rgba(14,165,233,.20),transparent 35%),
            linear-gradient(120deg,rgba(7,20,38,.96),rgba(16,33,58,.92));
        backdrop-filter:blur(18px);
        -webkit-backdrop-filter:blur(18px);
        animation:reportEnter .65s ease both;
    }}

    .report-brand {{
        color:#38BDF8;
        font-size:11px;
        font-weight:800;
        letter-spacing:5px;
        margin-bottom:12px;
    }}

    .report-hero h1 {{
        color:#F0F9FF;
        font-size:32px;
        font-weight:800;
        margin:0 0 9px;
    }}

    .report-hero p {{
        color:#B9CBE0;
        font-size:13px;
        line-height:1.7;
        margin:0;
    }}

    .report-glass {{
        padding:20px;
        border:1px solid {border};
        border-radius:16px;
        background:{panel};
        backdrop-filter:blur(16px);
        -webkit-backdrop-filter:blur(16px);
        box-shadow:0 8px 28px rgba(0,0,0,.10);
        animation:reportEnter .7s ease both;
        transition:transform .25s ease,border-color .25s ease;
        margin-bottom:14px;
        min-height:155px;
        height:100%;
        box-sizing:border-box;
        display:flex;
        flex-direction:column;
        gap:10px;
    }}

    .report-glass:hover {{
        transform:translateY(-3px);
        border-color:rgba(56,189,248,.55);
    }}

    .report-kicker {{
        color:#38BDF8;
        font-size:10px;
        font-weight:800;
        letter-spacing:1.8px;
        margin-bottom:7px;
    }}

    .report-heading {{
        color:{heading};
        font-size:18px;
        font-weight:750;
        margin-bottom:5px;
    }}

    .report-muted {{
        color:{muted};
        font-size:12px;
        line-height:1.65;
    }}

    .report-insight-label {{
        color:#38BDF8;
        font-size:11px;
        font-weight:800;
        letter-spacing:1.2px;
        text-transform:uppercase;
    }}

    .report-insight-value {{
        color:{heading};
        font-size:27px;
        font-weight:800;
        line-height:1.2;
        overflow-wrap:anywhere;
    }}

    .report-insight-description {{
        color:{muted};
        font-size:12px;
        line-height:1.5;
    }}

    @keyframes reportEnter {{
        from {{opacity:0;transform:translateY(13px);}}
        to {{opacity:1;transform:translateY(0);}}
    }}

    @media(prefers-reduced-motion:reduce) {{
        *,*::before,*::after {{
            animation:none!important;
            transition:none!important;
        }}
    }}
    </style>

    <div class="report-hero">
        <div class="report-brand">V I Z O R A &nbsp; / &nbsp; REPORT CENTER</div>
        <h1>Reports &amp; Export</h1>
        <p>
            Build professional reports, explore analytical summaries,
            customize your exports, and download your work in multiple formats.
        </p>
    </div>
    """, unsafe_allow_html=True)

    if frame is None or frame.empty:
        st.warning("Load a dataset before creating reports or exports.")
        return

    # --------------------------------------------------
    # Session history
    # --------------------------------------------------

    st.session_state.setdefault("vizora_export_history", [])
    st.session_state.setdefault("vizora_generated_exports", {})

    def record_export(name, file_format):
        history = st.session_state["vizora_export_history"]

        history.insert(0, {
            "File": name,
            "Format": file_format,
            "Generated": datetime.now().strftime(
                "%d %b %Y, %I:%M:%S %p"
            ),
        })

        del history[50:]

    def export_callback(name, file_format):
        record_export(name, file_format)

    # --------------------------------------------------
    # Report builder
    # --------------------------------------------------

    st.markdown(
        '<div class="report-kicker">01 / CONFIGURATION</div>'
        '<div class="report-heading">Report Builder</div>'
        '<div class="report-muted">Choose what to include in your report.</div>',
        unsafe_allow_html=True,
    )

    left, right = st.columns([1.15, 0.85], gap="large")

    with left:
        with st.container(border=True):
            report_title = st.text_input(
                "Report title",
                value="Vizora Data Analysis Report",
                key="vizora_report_title",
            )

            author = st.text_input(
                "Prepared by",
                value="Vizora Analyst",
                key="vizora_report_author",
            )

            report_theme = st.selectbox(
                "Report appearance",
                ["Professional Blue", "Dark", "Minimal"],
                key="vizora_report_theme",
            )

            available_sections = [
                "Executive Summary",
                "Dataset Overview",
                "Data Quality",
                "Descriptive Statistics",
                "Key Insights",
                "Correlation Analysis",
                "Selected Visualization",
            ]

            selected_sections = st.multiselect(
                "Report sections",
                available_sections,
                default=available_sections,
                key="vizora_report_sections",
            )

    with right:
        with st.container(border=True):
            st.markdown("**Report information**")

            st.markdown(
                f"""
                <div class="report-muted">
                    Dataset: <b>{len(frame.columns)}</b> columns<br>
                    Records: <b>{len(frame):,}</b><br>
                    Missing values: <b>{int(frame.isna().sum().sum()):,}</b><br>
                    Duplicate rows: <b>{int(frame.duplicated().sum()):,}</b><br>
                    Generated: <b>{datetime.now().strftime("%d %b %Y")}</b>
                </div>
                """,
                unsafe_allow_html=True,
            )

            st.divider()
            st.caption("Selected sections: " + str(len(selected_sections)))

    # --------------------------------------------------
    # Analysis preparation
    # --------------------------------------------------

    numeric = frame.select_dtypes(include="number")
    numeric_summary = describe_numeric(frame)

    data_quality = pd.DataFrame({
        "Column": frame.columns.astype(str),
        "Data Type": [str(dtype) for dtype in frame.dtypes],
        "Missing Values": frame.isna().sum().values,
        "Missing %": (frame.isna().mean().values * 100).round(2),
        "Unique Values": frame.nunique(dropna=True).values,
    })

    # --------------------------------------------------
    # Report preview
    # --------------------------------------------------

    st.markdown(
        '<div class="report-kicker">02 / REVIEW</div>'
        '<div class="report-heading">Report Preview</div>'
        '<div class="report-muted">Review the available report content before exporting.</div>',
        unsafe_allow_html=True,
    )

    with st.container(border=True):
        st.markdown(f"### {report_title or 'Untitled Report'}")

        st.caption(
            f"Prepared by {author or 'Not specified'} · "
            f"{datetime.now().strftime('%d %B %Y')}"
        )

        if not selected_sections:
            st.info("Select at least one report section in Report Builder.")

        else:
            if "Executive Summary" in selected_sections:
                st.markdown("#### Executive Summary")

                st.write(
                    f"The dataset contains {len(frame):,} records "
                    f"across {len(frame.columns)} columns, with "
                    f"{int(frame.isna().sum().sum()):,} missing values."
                )

            if "Dataset Overview" in selected_sections:
                st.markdown("#### Dataset Overview")

                st.dataframe(
                    pd.DataFrame({
                        "Property": [
                            "Records",
                            "Columns",
                            "Numeric columns",
                            "Categorical columns",
                            "Duplicate rows",
                        ],
                        "Value": [
                            len(frame),
                            len(frame.columns),
                            len(numeric.columns),
                            len(frame.select_dtypes(
                                include=["object", "category", "bool"]
                            ).columns),
                            int(frame.duplicated().sum()),
                        ],
                    }),
                    use_container_width=True,
                    hide_index=True,
                )

            if "Data Quality" in selected_sections:
                st.markdown("#### Data Quality")

                st.dataframe(
                    data_quality,
                    use_container_width=True,
                    hide_index=True,
                )

            if "Descriptive Statistics" in selected_sections:
                st.markdown("#### Descriptive Statistics")

                if not numeric_summary.empty:
                    st.dataframe(
                        numeric_summary,
                        use_container_width=True,
                        hide_index=True,
                    )
                else:
                    st.info("No numeric columns are available.")

            # Key Insights
            if "Key Insights" in selected_sections:
                st.markdown("#### Key Insights")

                if not insights_frame.empty:
                    columns_per_row = 3

                    for start in range(
                        0,
                        len(insights_frame),
                        columns_per_row,
                    ):
                        row_items = insights_frame.iloc[
                            start:start + columns_per_row
                        ]

                        columns = st.columns(
                            columns_per_row,
                            gap="medium",
                        )

                        for col, (_, item) in zip(
                            columns,
                            row_items.iterrows(),
                        ):
                            with col:
                                title = html.escape(
                                    clean_insight_text(item["Title"])
                                )

                                value = html.escape(
                                    clean_insight_text(item["Value"])
                                )

                                description = html.escape(
                                    clean_insight_text(item["Description"])
                                )

                                st.markdown(
                                    f"""
                                    <div class="report-glass">
                                        <div class="report-insight-label">
                                            {title}
                                        </div>
                                        <div class="report-insight-value">
                                            {value}
                                        </div>
                                        <div class="report-insight-description">
                                            {description}
                                        </div>
                                    </div>
                                    """,
                                    unsafe_allow_html=True,
                                )
                else:
                    st.info("No insights are currently available.")

            if "Correlation Analysis" in selected_sections:
                st.markdown("#### Correlation Analysis")

                if len(numeric.columns) >= 2:
                    st.dataframe(
                        numeric.corr().round(3),
                        use_container_width=True,
                    )
                else:
                    st.info("At least two numeric columns are required.")

            if "Selected Visualization" in selected_sections:
                st.markdown("#### Selected Visualization")

                if figure is not None:
                    st.plotly_chart(
                        figure,
                        use_container_width=True,
                        key="vizora_report_preview_chart",
                    )
                else:
                    st.info(
                        "No selected chart. Generate one in Chart Studio."
                    )

    # --------------------------------------------------
    # Export center
    # --------------------------------------------------

    st.markdown(
        '<div class="report-kicker">03 / GENERATE</div>'
        '<div class="report-heading">Export Center</div>'
        '<div class="report-muted">Choose a format and prepare your download.</div>',
        unsafe_allow_html=True,
    )

    if not selected_sections:
        st.warning(
            "Select at least one report section before generating a report."
        )

    pdf_col, excel_col = st.columns(2, gap="large")

    # PDF Export
    with pdf_col:
        with st.container(border=True):
            st.markdown("### PDF Report")
            st.caption("Download a formatted analysis report.")

            if st.button(
                "Prepare PDF Report",
                key="vizora_prepare_pdf",
                use_container_width=True,
                disabled=not selected_sections,
            ):
                try:
                    pdf_bytes = build_pdf_report(
                        frame,
                        st.session_state.dataset_name,
                        insights,
                        figure,
                    )

                    st.session_state["vizora_generated_exports"]["pdf"] = (
                        pdf_bytes
                    )

                    st.success("PDF report generated.")

                except Exception as error:
                    st.error(f"PDF generation failed: {error}")

            if "pdf" in st.session_state["vizora_generated_exports"]:
                st.download_button(
                    "Download PDF",
                    data=st.session_state["vizora_generated_exports"]["pdf"],
                    file_name="vizora-analysis-report.pdf",
                    mime="application/pdf",
                    key="vizora_download_pdf",
                    on_click=export_callback,
                    args=("Vizora Analysis Report", "PDF"),
                    use_container_width=True,
                )

    # Excel Export
    with excel_col:
        with st.container(border=True):
            st.markdown("### Excel Workbook")
            st.caption("Multiple worksheets with data and analysis.")

            if st.button(
                "Prepare Excel Workbook",
                key="vizora_prepare_excel",
                use_container_width=True,
            ):
                try:
                    output = io.BytesIO()

                    with pd.ExcelWriter(
                        output,
                        engine="openpyxl",
                    ) as writer:

                        frame.to_excel(
                            writer,
                            sheet_name="Dataset",
                            index=False,
                        )

                        data_quality.to_excel(
                            writer,
                            sheet_name="Data Quality",
                            index=False,
                        )

                        if not numeric_summary.empty:
                            numeric_summary.to_excel(
                                writer,
                                sheet_name="Statistics",
                                index=False,
                            )

                        if not insights_frame.empty:
                            insights_frame.to_excel(
                                writer,
                                sheet_name="Insights",
                                index=False,
                            )

                        if len(numeric.columns) >= 2:
                            numeric.corr().to_excel(
                                writer,
                                sheet_name="Correlation",
                            )

                        for worksheet in writer.sheets.values():
                            worksheet.freeze_panes = "A2"
                            worksheet.auto_filter.ref = worksheet.dimensions

                            for cells in worksheet.columns:
                                max_length = max(
                                    len(str(cell.value or ""))
                                    for cell in cells
                                )

                                worksheet.column_dimensions[
                                    cells[0].column_letter
                                ].width = min(
                                    max(max_length + 3, 12),
                                    40,
                                )

                    st.session_state["vizora_generated_exports"]["excel"] = (
                        output.getvalue()
                    )

                    st.success("Excel workbook generated.")

                except Exception as error:
                    st.error(f"Excel generation failed: {error}")

            if "excel" in st.session_state["vizora_generated_exports"]:
                st.download_button(
                    "Download Excel Workbook",
                    data=st.session_state["vizora_generated_exports"]["excel"],
                    file_name="vizora-analysis-workbook.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    key="vizora_download_excel",
                    on_click=export_callback,
                    args=("Vizora Analysis Workbook", "Excel"),
                    use_container_width=True,
                )

    # --------------------------------------------------
    # CSV Export
    # --------------------------------------------------

    with st.container(border=True):
        st.markdown("### CSV Export")

        csv_mode = st.radio(
            "Dataset selection",
            ["Full dataset", "Choose columns"],
            horizontal=True,
            key="vizora_csv_mode",
        )

        if csv_mode == "Choose columns":
            csv_columns = st.multiselect(
                "Columns to include",
                frame.columns.tolist(),
                default=frame.columns.tolist(),
                key="vizora_csv_columns",
            )

            csv_frame = (
                frame[csv_columns]
                if csv_columns
                else pd.DataFrame()
            )
        else:
            csv_frame = frame

        if not csv_frame.empty:
            st.download_button(
                "Download CSV",
                data=csv_frame.to_csv(index=False).encode("utf-8-sig"),
                file_name="vizora-processed.csv",
                mime="text/csv",
                key="vizora_download_csv",
                on_click=export_callback,
                args=("Vizora Processed Dataset", "CSV"),
            )
        else:
            st.warning("Select at least one column for CSV export.")

    # --------------------------------------------------
    # Chart Export
    # --------------------------------------------------

    with st.container(border=True):
        st.markdown("### Chart Export")

        if figure is None:
            st.info(
                "Generate a chart in Chart Studio to enable chart exports."
            )

        else:
            chart_html = figure_as_html(figure)
            chart_png = figure_as_png(figure)

            chart_cols = st.columns(3)

            with chart_cols[0]:
                if chart_png:
                    st.download_button(
                        "Download PNG",
                        chart_png,
                        "vizora-chart.png",
                        "image/png",
                        key="vizora_chart_png",
                        on_click=export_callback,
                        args=("Vizora Chart", "PNG"),
                        use_container_width=True,
                    )
                else:
                    st.caption("PNG unavailable.")

            with chart_cols[1]:
                if chart_html:
                    st.download_button(
                        "Download HTML",
                        chart_html,
                        "vizora-chart.html",
                        "text/html",
                        key="vizora_chart_html",
                        on_click=export_callback,
                        args=("Vizora Chart", "HTML"),
                        use_container_width=True,
                    )
                else:
                    st.caption("HTML unavailable.")

            with chart_cols[2]:
                try:
                    svg_bytes = figure.to_image(format="svg")

                    st.download_button(
                        "Download SVG",
                        svg_bytes,
                        "vizora-chart.svg",
                        "image/svg+xml",
                        key="vizora_chart_svg",
                        on_click=export_callback,
                        args=("Vizora Chart", "SVG"),
                        use_container_width=True,
                    )

                except Exception:
                    st.caption(
                        "SVG requires a working Plotly image-export engine."
                    )

    # --------------------------------------------------
    # Export History
    # --------------------------------------------------

    st.markdown(
        '<div class="report-kicker">04 / ACTIVITY</div>'
        '<div class="report-heading">Export History</div>'
        '<div class="report-muted">Files downloaded during this session.</div>',
        unsafe_allow_html=True,
    )

    with st.container(border=True):
        history = st.session_state["vizora_export_history"]

        if history:
            st.dataframe(
                pd.DataFrame(history),
                use_container_width=True,
                hide_index=True,
            )

            if st.button(
                "Clear Export History",
                key="vizora_clear_export_history",
            ):
                st.session_state["vizora_export_history"] = []
                st.rerun()

        else:
            st.info("Your downloaded reports will appear here.")


def render_about() -> None:
    import streamlit as st

    st.markdown("""
    <style>
    .about-hero {
        position: relative;
        overflow: hidden;
        padding: 42px 34px;
        border: 1px solid rgba(56,189,248,.25);
        border-radius: 24px;
        background:
            radial-gradient(circle at 85% 20%, rgba(56,189,248,.22), transparent 32%),
            radial-gradient(circle at 10% 100%, rgba(99,102,241,.20), transparent 35%),
            linear-gradient(125deg,#071426,#102846,#101B36);
        margin-bottom: 28px;
        animation: aboutReveal .8s ease both;
    }

    .about-eyebrow {
        color: #38BDF8;
        font-size: 11px;
        font-weight: 800;
        letter-spacing: 4px;
        margin-bottom: 15px;
    }

    .about-hero h1 {
        color: #F0F9FF;
        font-size: clamp(30px,5vw,46px);
        font-weight: 850;
        margin: 0 0 12px;
    }

    .about-hero p {
        color: #B9CBE0;
        font-size: 14px;
        line-height: 1.8;
        max-width: 720px;
        margin: 0;
    }

    .about-tag {
        display: inline-block;
        margin-top: 22px;
        padding: 8px 14px;
        border: 1px solid rgba(56,189,248,.35);
        border-radius: 30px;
        color: #7DD3FC;
        font-size: 11px;
        letter-spacing: 1px;
        background: rgba(14,165,233,.08);
    }

    .about-section-title {
        font-size: 21px;
        font-weight: 800;
        margin: 30px 0 7px;
    }

    .about-section-subtitle {
        color: #94A3B8;
        font-size: 12px;
        margin-bottom: 20px;
    }

    .about-hub {
        width: 150px;
        height: 150px;
        margin: 25px auto;
        border-radius: 50%;
        display: flex;
        flex-direction: column;
        justify-content: center;
        align-items: center;
        background: radial-gradient(circle,#164E78,#0B2038 72%);
        border: 2px solid rgba(56,189,248,.65);
        box-shadow: 0 0 25px rgba(14,165,233,.22),
                    0 0 65px rgba(14,165,233,.12);
        animation: hubPulse 3s ease-in-out infinite;
    }

    .about-hub strong {
        font-size: 27px;
        color: #F0F9FF;
        letter-spacing: 3px;
    }

    .about-hub span {
        color: #7DD3FC;
        font-size: 9px;
        letter-spacing: 2px;
        margin-top: 5px;
    }

    .about-tech-card {
        min-height: 142px;
        padding: 19px;
        border: 1px solid rgba(148,163,184,.18);
        border-radius: 16px;
        background: linear-gradient(145deg,rgba(30,41,59,.65),rgba(15,23,42,.45));
        transition: transform .25s ease, border-color .25s ease;
        animation: aboutReveal .7s ease both;
    }

    .about-tech-card:hover {
        transform: translateY(-5px);
        border-color: rgba(56,189,248,.55);
    }

    .about-tech-icon {
        font-size: 24px;
        margin-bottom: 12px;
    }

    .about-tech-card h4 {
        color: #E0F2FE;
        font-size: 15px;
        margin: 0 0 7px;
    }

    .about-tech-card p {
        color: #94A3B8;
        font-size: 11px;
        line-height: 1.6;
        margin: 0;
    }

    .about-flow {
        padding: 20px;
        border: 1px solid rgba(56,189,248,.18);
        border-radius: 18px;
        background: rgba(15,29,49,.48);
        margin-bottom: 12px;
    }

    .about-flow-step {
        padding: 15px 12px;
        text-align: center;
        border: 1px solid rgba(56,189,248,.25);
        border-radius: 12px;
        background: rgba(14,165,233,.07);
        color: #E0F2FE;
        font-size: 12px;
        font-weight: 700;
    }

    .about-flow-arrow {
        text-align: center;
        color: #38BDF8;
        font-size: 22px;
        padding: 5px;
    }

    .about-purpose {
        height: 100%;
        padding: 23px;
        border-radius: 17px;
        border: 1px solid rgba(148,163,184,.17);
        background: rgba(15,29,49,.55);
    }

    .about-purpose h4 {
        color: #7DD3FC;
        font-size: 15px;
        margin-bottom: 10px;
    }

    .about-purpose p {
        color: #A8B8CC;
        font-size: 12px;
        line-height: 1.8;
        margin: 0;
    }

    .about-footer {
        text-align: center;
        padding: 28px 12px 10px;
        color: #64748B;
        font-size: 11px;
        letter-spacing: 1px;
    }

    @keyframes hubPulse {
        0%,100% {
            box-shadow: 0 0 25px rgba(14,165,233,.20),
                        0 0 55px rgba(14,165,233,.10);
        }
        50% {
            box-shadow: 0 0 38px rgba(14,165,233,.38),
                        0 0 85px rgba(14,165,233,.18);
        }
    }

    @keyframes aboutReveal {
        from {
            opacity: 0;
            transform: translateY(18px);
        }
        to {
            opacity: 1;
            transform: translateY(0);
        }
    }

    @media(prefers-reduced-motion:reduce) {
        *,*::before,*::after {
            animation: none !important;
            transition: none !important;
        }
    }
    </style>

    <div class="about-hero">
        <div class="about-eyebrow">THE PROJECT BEHIND THE EXPERIENCE</div>
        <h1>Beyond Data.<br>Into Understanding.</h1>
        <p>
            Vizora is a Python-powered data visualization and intelligence
            platform designed to transform raw datasets into meaningful,
            understandable, and presentation-ready information.
            It brings data processing, visual exploration, and analytical
            reporting together in one workspace.
        </p>
        <div class="about-tag">MCA DATA SCIENCE PROJECT · VIZORA</div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown('<div class="about-section-title">Inside the Vizora Ecosystem</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="about-section-subtitle">How the core technologies work together to power the platform.</div>',
        unsafe_allow_html=True,
    )

    st.markdown("""
    <div class="about-hub">
        <strong>VIZORA</strong>
        <span>CORE PLATFORM</span>
    </div>
    """, unsafe_allow_html=True)

    tech = [
        ("🐍", "Python", "Core programming language that connects the application components."),
        ("🐼", "Pandas & NumPy", "Data manipulation, numerical operations, and dataset preparation."),
        ("📊", "Plotly", "Interactive charts, visual exploration, and dynamic graphical experiences."),
        ("🎨", "Streamlit", "Application interface, user interactions, and dashboard presentation."),
        ("📗", "OpenPyXL", "Structured Excel workbook generation and spreadsheet exports."),
        ("📄", "ReportLab", "PDF document generation for downloadable analytical reports."),
    ]

    tech_columns = st.columns(3, gap="medium")

    for index, (icon, name, description) in enumerate(tech):
        with tech_columns[index % 3]:
            st.markdown(f"""
            <div class="about-tech-card">
                <div class="about-tech-icon">{icon}</div>
                <h4>{name}</h4>
                <p>{description}</p>
            </div>
            """, unsafe_allow_html=True)

    st.markdown('<div class="about-section-title">How Vizora Works</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="about-section-subtitle">A simplified journey from an uploaded dataset to a useful analytical outcome.</div>',
        unsafe_allow_html=True,
    )

    flow_steps = [
        ("01", "DATA INPUT", "Upload or select a dataset"),
        ("02", "PROCESSING", "Prepare and organize the data"),
        ("03", "EXPLORATION", "Understand patterns and relationships"),
        ("04", "VISUALIZATION", "Represent information graphically"),
        ("05", "OUTPUT", "Generate reports and downloadable files"),
    ]

    st.markdown('<div class="about-flow">', unsafe_allow_html=True)

    for index, (number, title, description) in enumerate(flow_steps):
        st.markdown(f"""
        <div class="about-flow-step">
            <span style="color:#38BDF8;font-size:10px;">{number}</span><br>
            <span style="font-size:13px;letter-spacing:1px;">{title}</span><br>
            <span style="color:#94A3B8;font-size:11px;font-weight:400;">{description}</span>
        </div>
        """, unsafe_allow_html=True)

        if index != len(flow_steps) - 1:
            st.markdown('<div class="about-flow-arrow">↓</div>', unsafe_allow_html=True)

    st.markdown('</div>', unsafe_allow_html=True)

    st.markdown('<div class="about-section-title">Why This Project Matters</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="about-section-subtitle">The ideas and engineering goals behind the platform.</div>',
        unsafe_allow_html=True,
    )

    purpose_columns = st.columns(3, gap="medium")

    purposes = [
        (
            "01 · SIMPLICITY",
            "Make Data Accessible",
            "Provide a straightforward interface so users can work with datasets without writing analysis code for every task.",
        ),
        (
            "02 · CLARITY",
            "Make Results Understandable",
            "Use visual representations and computed summaries to make complex information easier to interpret.",
        ),
        (
            "03 · INTEGRATION",
            "Bring Tools Together",
            "Connect data preparation, visualization, and document generation in a single Python application.",
        ),
    ]

    for col, (number, title, description) in zip(purpose_columns, purposes):
        with col:
            st.markdown(f"""
            <div class="about-purpose">
                <div style="color:#38BDF8;font-size:10px;font-weight:800;letter-spacing:1.5px;">
                    {number}
                </div>
                <h4>{title}</h4>
                <p>{description}</p>
            </div>
            """, unsafe_allow_html=True)

    st.markdown("""
    <div class="about-footer">
        VIZORA · BUILT WITH PYTHON · DESIGNED FOR DATA UNDERSTANDING
    </div>
    """, unsafe_allow_html=True)


def main() -> None:
    st.set_page_config(page_title="Vizora · Visual Intelligence", page_icon="◈", layout="wide", initial_sidebar_state="expanded")
    initialise_state()
    inject_styles(st.session_state.theme == "light")
    frame = st.session_state.dataset
    page = render_sidebar(frame)
    if page == "Command Center": render_overview(frame)
    elif page == "Upload Dataset": render_upload(frame)
    elif page == "Data Explorer": render_explorer(frame)
    elif page == "Chart Studio": render_studio(frame)
    elif page == "Data Storytelling": render_storytelling(frame)
    elif page == "Reports & Export": render_reports(frame)
    else: render_about()


if __name__ == "__main__":
    main()

    