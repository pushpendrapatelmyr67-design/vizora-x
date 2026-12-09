Vizora living spec
Product
Vizora is a Streamlit-based data visualization and data storytelling workspace for MCA Data Science Lab Assignment 05. It runs inside the preview through the Vite iframe bridge at /vizora/, while the actual application lives in /app/visual_dashboard/.

Data model and flows
Session state stores the current pandas dataframe, dataset name, theme, last generated figure, and last chart configuration.
The app starts with sample_data/sales_dataset.csv, a clearly labeled synthetic e-commerce dataset.
CSV, XLSX, and XLS uploads are validated, normalized, profiled, and made available to the seven navigation sections.
Chart Studio supports 12 chart types with dynamic controls, Plotly interaction, Seaborn/Matplotlib static charts, and time-based animation controls for bar, line, and scatter charts.
Storytelling uses only computed Pandas/NumPy observations: ranges, extrema, segment comparisons, correlations, and quality checks.
Reports export CSV, Excel, HTML, PNG where the runtime supports it, plain-text insight summaries, and a local ReportLab PDF.
Auth
No authentication or gated accounts are used.

Preview architecture
FastAPI starts Streamlit on port 8501 during its lifespan. Vite serves the Streamlit UI through /vizora/ with websocket proxying; the public preview remains on port 3000.