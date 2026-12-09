
import io
from datetime import datetime

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    Image,
    PageBreak,
)


def build_pdf_report(frame, dataset_name, insights, figure):
    """Generate a downloadable PDF analysis report."""

    if frame is None or frame.empty:
        raise ValueError("Cannot generate a report from an empty dataset.")

    buffer = io.BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=0.55 * inch,
        leftMargin=0.55 * inch,
        topMargin=0.65 * inch,
        bottomMargin=0.65 * inch,
    )

    styles = getSampleStyleSheet()

    styles.add(
        ParagraphStyle(
            name="ReportTitle",
            parent=styles["Title"],
            fontSize=24,
            textColor=colors.HexColor("#2563EB"),
            alignment=TA_CENTER,
            spaceAfter=12,
        )
    )

    story = []

    # Report heading
    story.append(Paragraph("VIZORA", styles["ReportTitle"]))
    story.append(
        Paragraph("Data Analysis Report", styles["Heading2"])
    )

    story.append(Spacer(1, 12))

    # Dataset information
    story.append(Paragraph("Dataset Information", styles["Heading1"]))

    dataset_info = [
        ["Property", "Value"],
        ["Dataset Name", str(dataset_name)],
        ["Total Records", f"{len(frame):,}"],
        ["Total Columns", f"{len(frame.columns):,}"],
        ["Missing Values", f"{int(frame.isna().sum().sum()):,}"],
        ["Duplicate Records", f"{int(frame.duplicated().sum()):,}"],
        ["Generated On", datetime.now().strftime("%d %B %Y, %I:%M %p")],
    ]

    info_table = Table(dataset_info, colWidths=[2.2 * inch, 4.5 * inch])

    info_table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E3A8A")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.lightgrey),
            ("PADDING", (0, 0), (-1, -1), 8),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ])
    )

    story.append(info_table)
    story.append(Spacer(1, 20))

    # Insights
    story.append(Paragraph("Key Insights", styles["Heading1"]))

    if insights:
        for insight in insights:
            title = str(insight.get("title", "Insight"))
            description = str(insight.get("description", ""))
            value = str(insight.get("value", ""))

            story.append(
                Paragraph(
                    f"<b>{title}</b>: {value}<br/>{description}",
                    styles["BodyText"],
                )
            )
            story.append(Spacer(1, 8))
    else:
        story.append(
            Paragraph("No insights are available.", styles["BodyText"])
        )

    story.append(Spacer(1, 15))

    # Numeric statistics
    story.append(
        Paragraph("Descriptive Statistics", styles["Heading1"])
    )

    numeric = frame.select_dtypes(include="number")

    if not numeric.empty:
        summary = numeric.describe().round(2).reset_index()
        summary = summary.rename(columns={"index": "Statistic"})

        table_data = [summary.columns.tolist()]

        for row in summary.itertuples(index=False, name=None):
            table_data.append([str(value) for value in row])

        available_width = A4[0] - 1.1 * inch
        column_width = available_width / len(table_data[0])

        stats_table = Table(
            table_data,
            colWidths=[column_width] * len(table_data[0]),
            repeatRows=1,
        )

        stats_table.setStyle(
            TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E3A8A")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.lightgrey),
                ("PADDING", (0, 0), (-1, -1), 5),
            ])
        )

        story.append(stats_table)
    else:
        story.append(
            Paragraph(
                "No numeric columns are available.",
                styles["BodyText"],
            )
        )

    # Selected chart
    if figure is not None:
        story.append(PageBreak())
        story.append(
            Paragraph("Selected Visualization", styles["Heading1"])
        )

        try:
            if hasattr(figure, "to_image"):
                image_bytes = figure.to_image(
                    format="png",
                    width=1400,
                    height=800,
                )
            else:
                image_buffer = io.BytesIO()
                figure.savefig(
                    image_buffer,
                    format="png",
                    dpi=160,
                    bbox_inches="tight",
                )
                image_bytes = image_buffer.getvalue()

            chart_buffer = io.BytesIO(image_bytes)
            chart_image = Image(
                chart_buffer,
                width=6.8 * inch,
                height=3.8 * inch,
                kind="proportional",
            )

            story.append(chart_image)

        except Exception:
            story.append(
                Paragraph(
                    "The selected chart could not be embedded in this report.",
                    styles["BodyText"],
                )
            )

    document.build(story)

    buffer.seek(0)
    return buffer.getvalue()
