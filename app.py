"""
CleanSource — Automated Data Quality Workspace.

Streamlit frontend for the existing ingestion, profiling,
cleaning, validation and reporting modules.
Student project by Ryan Lane.
"""

import hashlib
import html
import json
import math
import sqlite3
from pathlib import Path
from tempfile import TemporaryDirectory

import pandas as pd
import plotly.express as px
import streamlit as st

from src.ingestion import load_data
from src.profiler import profile_data
from src.cleaner import (
    clean_data,
    recommend_cleaning,
    clean_column_names,
    standardize_strings,
    correct_data_types,
    detect_constant_columns,
)
from src.validator import calculate_quality_score, validate_data
from src.reporter import (
    generate_report,
    generate_markdown,
    make_json_safe,
)


# APPLICATION CONFIGURATION

st.set_page_config(
    page_title="CleanSource",
    page_icon="✧",
    layout="wide",
    initial_sidebar_state="collapsed",
)

ROOT = Path(__file__).resolve().parent
css_path = ROOT / "assets" / "styles.css"

if css_path.is_file():
    st.markdown(
        "<style>" + css_path.read_text(encoding="utf-8") + "</style>",
        unsafe_allow_html=True,
    )

# Include preview styling here as well, so the white tables work even
# when an older copy of assets/styles.css is installed.
st.markdown("""
<style>
.data-preview {
    width: 100%;
    overflow-x: auto;
    background: #FFFFFF !important;
    border: 1px solid #BCDDE3;
    border-radius: 12px;
}
.data-preview table {
    width: 100%;
    border-collapse: collapse;
    background: #FFFFFF !important;
    color: #103E46 !important;
    font-size: 13px;
    margin: 0 !important;
}
.data-preview th, .data-preview td {
    color: #103E46 !important;
    border: 0 !important;
    border-bottom: 1px solid #E4EDF0 !important;
    text-align: left;
    padding: 10px 14px !important;
    white-space: nowrap;
}
.data-preview th {
    background: #EAF5F5 !important;
    font-weight: 600;
    border-bottom: 1px solid #BCDDE3 !important;
}
.data-preview td { background: #FFFFFF !important; }
.data-preview tbody tr:last-child td { border-bottom: 0 !important; }
.data-preview tbody tr:hover td { background: #F0FAF8 !important; }
[data-baseweb="select"] > div,
[data-baseweb="select"] > div > div,
[data-baseweb="select"] input {
    background-color: #FFFFFF !important;
    color: #103E46 !important;
    border-color: #BCDDE3 !important;
}
[data-baseweb="select"] svg { color: #103E46 !important; }
[data-baseweb="menu"], [role="listbox"], [role="option"] {
    background-color: #FFFFFF !important;
    color: #103E46 !important;
}
[role="option"]:hover, [role="option"][aria-selected="true"] {
    background-color: #EAF5F5 !important;
}
</style>
""", unsafe_allow_html=True)


# SESSION STATE AND NAVIGATION

DEFAULTS = {
    "page": 1,
    "dataset": None,
    "dataset_key": None,
    "dataset_name": None,
    "profile": None,
    "recommendations": None,
    "original_quality": None,
    "cleaning_options": None,
    "results": None,
    "upload_version": 0,
}

for state_key, default in DEFAULTS.items():
    if state_key not in st.session_state:
        st.session_state[state_key] = default


def navigate(page):
    st.session_state.page = page
    st.rerun()


def reset_dataset():
    upload_version = st.session_state.upload_version + 1
    for state_key, default in DEFAULTS.items():
        st.session_state[state_key] = default
    st.session_state.upload_version = upload_version
    st.rerun()


# DESIGN COMPONENTS

LOGO = """
<svg width="36" height="36" viewBox="0 0 24 24" fill="none"
stroke="#105E5C" stroke-width="1.7"
stroke-linecap="round" stroke-linejoin="round">
<path d="M12 2L14.7 9.3L22 12L14.7 14.7L12 22
L9.3 14.7L2 12L9.3 9.3Z"/>
<path d="M20 2V8M17 5H23"/>
</svg>
"""


def render_header(page):
    left, right = st.columns([1.2, 1])

    with left:
        st.markdown(
            '<div class="brand"><div class="brand-icon">'
            + LOGO
            + '</div><div class="brand-name">Clean<span>Source</span>'
            '</div></div>',
            unsafe_allow_html=True,
        )

    with right:
        parts = ['<div class="progress-track">']
        for index, name in enumerate(["Import", "Profile", "Clean"], 1):
            state = (
                "complete" if index < page
                else "active" if index == page
                else ""
            )
            symbol = "✓" if index < page else str(index)
            parts.append(
                f'<div class="progress-step {state}">'
                f'<div class="step-circle">{symbol}</div>{name}</div>'
            )
            if index < 3:
                parts.append('<div class="progress-line"></div>')
        parts.append("</div>")
        st.markdown("".join(parts), unsafe_allow_html=True)

    st.divider()


def section_heading(title, description=None):
    st.markdown(
        '<div class="section-heading"><h3>'
        + html.escape(title)
        + "</h3></div>",
        unsafe_allow_html=True,
    )
    if description:
        st.markdown(
            '<div class="subtitle">' + html.escape(description) + "</div>",
            unsafe_allow_html=True,
        )


def footer():
    st.markdown(
        '<div class="clean-footer">'
        'CleanSource · Automated Data Quality Workspace'
        ' · student project by Ryan Lane'
        '</div>',
        unsafe_allow_html=True,
    )


def render_data_preview(df):
    """Display a five-row white table with escaped, untrusted data."""
    table = df.head(5).to_html(
        index=False,
        border=0,
        escape=True,
        na_rep="—",
    )
    st.markdown(
        '<div class="data-preview">' + table + "</div>",
        unsafe_allow_html=True,
    )


def display_number(value):
    try:
        number = float(value)
        return f"{number:,.2f}" if math.isfinite(number) else "N/A"
    except (TypeError, ValueError, OverflowError):
        return "N/A"


def display_percent(value):
    return "N/A" if value is None else display_number(value) + "%"


def style_chart(figure, height=320):
    figure.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={"color": "#103E46", "family": "Arial"},
        margin={"l": 15, "r": 15, "t": 45, "b": 15},
        height=height,
        legend_title_text="",
    )
    figure.update_xaxes(gridcolor="#D2E4E8")
    figure.update_yaxes(gridcolor="#D2E4E8")
    return figure


def render_recommendations(items, include_reason=False):
    if not items:
        st.info("No cleaning recommendations were generated.")
        return
    for item in items:
        column = item.get("column")
        prefix = f"{column}: " if column is not None else ""
        message = (
            prefix + str(item.get("issue", ""))
            + " — " + str(item.get("recommendation", ""))
        )
        if "count" in item:
            message += f" ({item['count']})"
        if include_reason and item.get("reason"):
            message += ". " + str(item["reason"])
        st.markdown(
            '<div class="recommendation">'
            '<span class="recommendation-dot"></span>'
            '<span>' + html.escape(message) + '</span></div>',
            unsafe_allow_html=True,
        )


@st.dialog("Cleaning Recommendations", width="large")
def recommendations_popup():
    render_recommendations(
        st.session_state.recommendations, include_reason=True
    )
    st.caption(
        "Review recommendations in context before applying transformations. "
        "Outliers and duplicate rows may be legitimate observations."
    )


@st.dialog("Data Quality Report", width="large")
def report_popup():
    report = st.session_state.results["report"]
    markdown = generate_markdown(report)
    st.markdown(markdown)
    st.download_button(
        "Download Markdown Report",
        data=markdown,
        file_name="cleansource_report.md",
        mime="text/markdown",
        key="popup_markdown",
    )
    st.download_button(
        "Download JSON Report",
        data=json.dumps(make_json_safe(report), indent=4, allow_nan=False),
        file_name="cleansource_report.json",
        mime="application/json",
        key="popup_json",
    )


# DATA IMPORT

SQLITE_EXTENSIONS = {".db", ".sqlite", ".sqlite3"}


def get_database_tables(uploaded):
    with TemporaryDirectory() as directory:
        path = Path(directory) / "database.db"
        path.write_bytes(uploaded.getvalue())
        connection = sqlite3.connect(path)
        try:
            return pd.read_sql_query(
                "SELECT name FROM sqlite_master WHERE type = 'table' "
                "AND name NOT LIKE 'sqlite_%'",
                connection,
            )["name"].tolist()
        finally:
            connection.close()


def import_dataset(uploaded, table=None):
    extension = Path(uploaded.name).suffix.lower()
    with TemporaryDirectory() as directory:
        path = Path(directory) / ("dataset" + extension)
        path.write_bytes(uploaded.getvalue())

        query = None
        if extension in SQLITE_EXTENSIONS:
            if table is None:
                raise ValueError("Select a database table.")
            safe_table = table.replace('"', '""')
            query = 'SELECT * FROM "' + safe_table + '"'

        return load_data(path, query=query)


# PAGE 1 — IMPORT

def import_page():
    render_header(1)

    st.markdown(
        '<div class="upload-hero">'
        '<h1>Prepare your data with confidence.</h1>'
        '<p>Import a dataset to identify quality issues, explore statistics, '
        'and prepare analysis-ready data.</p></div>',
        unsafe_allow_html=True,
    )

    _, center, _ = st.columns([1, 5, 1])
    with center:
        with st.container(border=True):
            section_heading("Import Dataset", "Upload a structured data file.")

            uploaded = st.file_uploader(
                "Select your dataset",
                type=["csv", "xlsx", "json", "db", "sqlite", "sqlite3"],
                label_visibility="collapsed",
                key=f"upload_{st.session_state.upload_version}",
            )

            st.markdown(
                '<div style="text-align:center">'
                '<span class="format-chip">CSV (.csv)</span>'
                '<span class="format-chip">Excel (.xlsx)</span>'
                '<span class="format-chip">JSON (.json)</span>'
                '<span class="format-chip">SQLite (.db, .sqlite, .sqlite3)</span>'
                '</div>',
                unsafe_allow_html=True,
            )

            table = None
            ready = uploaded is not None
            if uploaded is not None:
                extension = Path(uploaded.name).suffix.lower()
                if extension in SQLITE_EXTENSIONS:
                    try:
                        tables = get_database_tables(uploaded)
                        if tables:
                            table = st.selectbox("Select database table", tables)
                        else:
                            st.error("No database tables found.")
                            ready = False
                    except Exception as error:
                        st.error("Unable to read database: " + str(error))
                        ready = False

            if st.button(
                "Continue to Profiling →",
                type="primary",
                disabled=not ready,
                use_container_width=True,
            ):
                try:
                    with st.spinner("Importing and profiling dataset..."):
                        dataset_key = hashlib.sha256(
                            uploaded.getvalue()
                            + uploaded.name.encode("utf-8")
                            + str(table).encode("utf-8")
                        ).hexdigest()
                        df = import_dataset(uploaded, table)
                        profile = profile_data(df)
                        recommendations = recommend_cleaning(df, profile)
                        quality = calculate_quality_score(df)

                        if st.session_state.dataset_key != dataset_key:
                            st.session_state.results = None
                            st.session_state.cleaning_options = None

                        st.session_state.dataset = df
                        st.session_state.dataset_key = dataset_key
                        st.session_state.dataset_name = uploaded.name
                        st.session_state.profile = profile
                        st.session_state.recommendations = recommendations
                        st.session_state.original_quality = quality

                    navigate(2)
                except Exception as error:
                    st.error("Unable to import dataset: " + str(error))

            if st.session_state.dataset is not None:
                if st.button("Return to current dataset", use_container_width=True):
                    navigate(2)

    footer()


# PAGE 2 — PROFILE

def profile_page():
    render_header(2)

    df = st.session_state.dataset
    profile = st.session_state.profile
    quality = st.session_state.original_quality
    recommendations = st.session_state.recommendations
    variable_types = profile["variable_types"]
    numeric_columns = list(profile["descriptive_statistics"])
    missing_count = int(df.isna().sum().sum())
    duplicate_count = profile["duplicates"]["count"]

    with st.container(border=True):
        name, rows, columns, missing = st.columns([2, 1, 1, 1])
        with name:
            st.subheader(st.session_state.dataset_name)
            st.caption("Uploaded dataset · Ready to profile")
        rows.metric("Rows", f"{len(df):,}")
        columns.metric("Columns", len(df.columns))
        missing.metric("Missing Values", f"{missing_count:,}")

    main, side = st.columns([2, 1])

    with main:
        with st.container(border=True):
            section_heading("Dataset Preview", "First 5 rows from your dataset")
            render_data_preview(df)

        with st.container(border=True):
            section_heading(
                "Statistical Profile", "Key characteristics and summary statistics"
            )
            numerical = sum(t == "Numerical" for t in variable_types.values())
            categorical = sum(t == "Categorical" for t in variable_types.values())
            a, b, c, d = st.columns(4)
            a.metric("Numerical Columns", numerical)
            b.metric("Categorical Columns", categorical)
            c.metric("Missing Values", f"{missing_count:,}")
            d.metric("Duplicates", f"{duplicate_count:,}")

            cells = df.shape[0] * df.shape[1]
            missing_pct = 100 * missing_count / cells if cells else 0
            duplicate_pct = 100 * duplicate_count / len(df) if len(df) else 0
            st.caption(
                f"Missing cells: {missing_pct:.2f}% · "
                f"Duplicate rows: {duplicate_pct:.2f}%"
            )

            if numeric_columns:
                selected = st.selectbox(
                    "Statistical summary variable",
                    numeric_columns,
                    key="summary_variable",
                )
                statistics = profile["descriptive_statistics"][selected]
                a, b, c = st.columns(3)
                a.metric("Mean", display_number(statistics.get("mean")))
                b.metric("Median", display_number(statistics.get("median")))
                c.metric("Standard Deviation", display_number(statistics.get("std")))
            else:
                st.caption("No numerical variables available.")

    with side:
        with st.container(border=True):
            section_heading("Cleaning Recommendations")
            render_recommendations(recommendations[:5])
            if len(recommendations) > 5:
                st.caption(f"{len(recommendations) - 5} additional recommendations")
            if st.button("View All Recommendations", use_container_width=True):
                recommendations_popup()

        with st.container(border=True):
            section_heading("Data Quality")
            st.metric("Quality Score", display_number(quality["quality_score"]) + "/100")
            for metric in ("completeness", "uniqueness", "consistency"):
                value = quality.get(metric)
                if value is not None:
                    st.write(f"{metric.capitalize()} — {display_percent(value)}")
                    st.progress(min(1.0, max(0.0, float(value) / 100)))

    with st.container(border=True):
        section_heading(
            "Complete Statistical Profile", "Explore the full dataset characteristics"
        )
        types_tab, stats_tab, missing_tab, distributions_tab, correlations_tab = (
            st.tabs([
                "Variable Types", "Descriptive Statistics", "Missing Values",
                "Distributions", "Correlations"
            ])
        )

        with types_tab:
            variable_table = pd.DataFrame({
                "Variable": [str(col) for col in variable_types],
                "Type": list(variable_types.values()),
                "Unique Values": [df[col].nunique() for col in variable_types],
            })
            st.dataframe(variable_table, hide_index=True, use_container_width=True)

        with stats_tab:
            statistics = pd.DataFrame.from_dict(
                profile["descriptive_statistics"], orient="index"
            )
            if statistics.empty:
                st.info("No numerical variables available.")
            else:
                st.dataframe(statistics.round(3), use_container_width=True)

        with missing_tab:
            missing_table = pd.DataFrame.from_dict(
                profile["missing_values"], orient="index"
            )
            missing_table.index.name = "Variable"
            missing_table = missing_table.reset_index().sort_values(
                "percentage", ascending=False
            )
            missing_table["Variable"] = missing_table["Variable"].astype(str)
            figure = px.bar(
                missing_table,
                x="Variable",
                y="percentage",
                color_discrete_sequence=["#359D8D"],
                labels={"percentage": "Missing (%)"},
            )
            st.plotly_chart(style_chart(figure), use_container_width=True)
            st.dataframe(missing_table, hide_index=True, use_container_width=True)

        with distributions_tab:
            if numeric_columns:
                variable = st.selectbox(
                    "Select variable", numeric_columns, key="distribution_variable"
                )
                # Use a named plotting column even when the source label is numeric.
                plotting_data = pd.DataFrame({"Value": df[variable]})
                left, right = st.columns(2)
                with left:
                    figure = px.histogram(
                        plotting_data, x="Value",
                        title=f"Distribution — {variable}",
                        color_discrete_sequence=["#359D8D"],
                    )
                    st.plotly_chart(style_chart(figure), use_container_width=True)
                with right:
                    figure = px.box(
                        plotting_data, y="Value",
                        title=f"Potential Outliers — {variable}",
                        color_discrete_sequence=["#359D8D"],
                    )
                    st.plotly_chart(style_chart(figure), use_container_width=True)
            else:
                st.info("No numerical variables available.")

        with correlations_tab:
            if len(numeric_columns) >= 2:
                method = st.selectbox("Correlation method", ["pearson", "spearman"])
                correlation = df[numeric_columns].corr(method=method)
                correlation.index = correlation.index.map(str)
                correlation.columns = correlation.columns.map(str)
                figure = px.imshow(
                    correlation,
                    text_auto=".2f",
                    color_continuous_scale=["#467C9D", "#F4FAFA", "#359D8D"],
                    zmin=-1,
                    zmax=1,
                    title=f"{method.capitalize()} Correlation Matrix",
                )
                st.plotly_chart(
                    style_chart(figure, height=min(900, max(400, len(numeric_columns) * 50))),
                    use_container_width=True,
                )
            else:
                st.info("At least two numerical variables are required.")

    st.divider()
    back, _, forward = st.columns([1, 2, 1.4])
    with back:
        if st.button("← Back", use_container_width=True):
            navigate(1)
    with forward:
        if st.button("Continue to Cleaning →", type="primary", use_container_width=True):
            navigate(3)

    footer()


# CLEANING CONTROLS

def cleaning_controls(df):
    saved = st.session_state.cleaning_options or {}
    prefix = "clean_" + st.session_state.dataset_key[:12] + "_"

    def key(name):
        return prefix + str(name)

    def checkbox(label, option, default):
        return st.checkbox(label, value=saved.get(option, default), key=key(option))

    def select(label, choices, widget_name, previous):
        widget_key = key(widget_name)
        if widget_key in st.session_state and st.session_state[widget_key] not in choices:
            del st.session_state[widget_key]
        index = choices.index(previous) if previous in choices else 0
        return st.selectbox(label, choices, index=index, key=widget_key)

    def multiselect(label, choices, option):
        widget_key = key(option)
        if widget_key in st.session_state:
            current = st.session_state[widget_key]
            if any(item not in choices for item in current):
                st.session_state[widget_key] = [item for item in current if item in choices]
        previous = [item for item in saved.get(option, []) if item in choices]
        return st.multiselect(label, choices, default=previous, key=widget_key)

    rename = checkbox("Standardize column names", "clean_column_names", True)
    strings = checkbox(
        "Trim whitespace and normalize empty strings", "standardize_strings", True
    )
    convert = checkbox("Correct numerical data types", "correct_data_types", False)
    duplicates = checkbox("Remove exact duplicate rows", "remove_duplicates", False)

    # Preview preprocessing so option names match the cleaning engine.
    configuration_df = df.copy()
    if rename:
        configuration_df = clean_column_names(configuration_df)
    if strings:
        configuration_df = standardize_strings(configuration_df)
    if convert:
        configuration_df, _ = correct_data_types(configuration_df)
    if duplicates:
        configuration_df = configuration_df.drop_duplicates()

    missing_strategies = {}
    with st.expander("Missing Value Treatment"):
        missing_columns = configuration_df.columns[
            configuration_df.isna().any()
        ].tolist()
        if not missing_columns:
            st.caption("No missing values detected.")

        for index, column in enumerate(missing_columns):
            methods = ["skip", "mode", "drop"]
            if (
                pd.api.types.is_numeric_dtype(configuration_df[column])
                and not pd.api.types.is_bool_dtype(configuration_df[column])
            ):
                methods = ["skip", "mean", "median", "mode", "drop"]

            missing_strategies[column] = select(
                str(column), methods, f"missing_{index}_{column}",
                saved.get("missing_strategies", {}).get(column, "skip"),
            )

    with st.expander("Constant Variables"):
        constants = detect_constant_columns(configuration_df)
        selected_constants = multiselect(
            "Remove selected constant columns", constants, "constant_columns"
        )

    with st.expander("Outlier Analysis"):
        numeric_columns = configuration_df.select_dtypes(include="number").columns.tolist()
        numeric_columns = [col for col in numeric_columns if col not in selected_constants]
        selected_outliers = multiselect(
            "Variables to evaluate", numeric_columns, "outlier_columns"
        )
        method = select(
            "Detection method", ["iqr", "zscore"], "outlier_method",
            saved.get("outlier_method", "iqr"),
        )
        treatment = select(
            "Treatment", ["flag", "cap", "remove"], "outlier_treatment",
            saved.get("outlier_treatment", "flag"),
        )
        st.caption("Outliers can be valid observations. Flagging preserves them.")

    options = {
        "clean_column_names": rename,
        "standardize_strings": strings,
        "correct_data_types": convert,
        "remove_duplicates": duplicates,
        "missing_strategies": missing_strategies,
        "constant_columns": selected_constants,
        "outlier_columns": selected_outliers,
        "outlier_method": method,
        "outlier_treatment": treatment,
    }
    st.session_state.cleaning_options = options
    return options


def execute_pipeline(df, options):
    cleaned, cleaning_log = clean_data(df, options)
    validation = validate_data(df, cleaned, cleaning_log)
    report = generate_report(
        df, cleaned, cleaning_log,
        dataset_name=st.session_state.dataset_name,
        profile=st.session_state.profile,
        validation=validation,
    )
    st.session_state.results = {
        "cleaned": cleaned,
        "cleaning_log": cleaning_log,
        "validation": validation,
        "report": report,
        "options": options,
    }


def pipeline_item(name, enabled, completed):
    if not enabled:
        status, css_class = "Not selected", ""
    elif completed:
        status, css_class = "✓ Run", "completed"
    else:
        status, css_class = "Ready", ""

    st.markdown(
        '<div class="pipeline-item"><span>' + html.escape(name)
        + '</span><span class="pipeline-status ' + css_class + '">'
        + status + '</span></div>',
        unsafe_allow_html=True,
    )


# PAGE 3 — CLEAN AND RESULTS

def cleaning_page():
    render_header(3)
    df = st.session_state.dataset

    with st.container(border=True):
        section_heading(
            "Cleaning Pipeline", "Configure cleaning steps and execute your program."
        )
        left, right = st.columns([1.6, 1])

        with left:
            try:
                options = cleaning_controls(df)
            except Exception as error:
                st.error("Unable to configure cleaning: " + str(error))
                if st.button("← Back to Profile"):
                    navigate(2)
                return

        with right:
            results = st.session_state.results
            completed = results is not None and results["options"] == options
            steps = [
                ("Standardize column names", options["clean_column_names"]),
                ("Trim whitespace", options["standardize_strings"]),
                ("Correct data types", options["correct_data_types"]),
                (
                    "Impute or treat missing values",
                    any(m != "skip" for m in options["missing_strategies"].values()),
                ),
                ("Drop duplicates", options["remove_duplicates"]),
                ("Remove constant variables", bool(options["constant_columns"])),
                ("Evaluate outliers", bool(options["outlier_columns"])),
            ]
            for name, enabled in steps:
                pipeline_item(name, enabled, completed)

            if st.button(
                "▷ Run Cleaning Program", type="primary", use_container_width=True
            ):
                st.session_state.results = None
                try:
                    with st.spinner("Executing cleaning pipeline..."):
                        execute_pipeline(df, options)
                    st.rerun()
                except Exception as error:
                    st.error("Cleaning failed: " + str(error))

            st.caption("Apply the selected cleaning steps to your dataset.")

    if st.session_state.results is not None:
        render_results(options)
    else:
        with st.container(border=True):
            section_heading("Results Summary")
            st.info("Run the cleaning program to view your results.")

    st.divider()
    back, _, reset = st.columns([1, 2, 1])
    with back:
        if st.button("← Back to Profile", use_container_width=True):
            navigate(2)
    with reset:
        if st.button("Import New Dataset", use_container_width=True):
            reset_dataset()
    footer()


def render_results(options):
    results = st.session_state.results
    cleaned = results["cleaned"]
    validation = results["validation"]
    cleaning_log = results["cleaning_log"]
    report = results["report"]
    quality = validation["data_quality"]
    before = quality["quality_before"]
    after = quality["quality_after"]
    stale = results["options"] != options

    with st.container(border=True):
        title, status = st.columns([1, 1])
        with title:
            section_heading("Results Summary")
        with status:
            if stale:
                st.warning("Settings changed. Run cleaning again.")
            else:
                st.success("Cleaning pipeline completed")
        a, b, c, d = st.columns(4)
        a.metric("Rows", f"{quality['rows_before']:,} → {quality['rows_after']:,}")
        b.metric(
            "Missing Values",
            f"{quality['missing_before']:,} → {quality['missing_after']:,}",
        )
        c.metric(
            "Duplicates",
            f"{quality['duplicates_before']:,} → {quality['duplicates_after']:,}",
        )
        d.metric(
            "Formatting Consistency",
            display_percent(before["consistency"]) + " → "
            + display_percent(after["consistency"]),
        )

    with st.container(border=True):
        section_heading("Output Preview", "Preview of the cleaned dataset (first 5 rows)")
        render_data_preview(cleaned)

    with st.container(border=True):
        section_heading("Data Quality Assessment")
        a, b, c = st.columns(3)
        a.metric("Original Quality", display_number(before["quality_score"]))
        b.metric("Cleaned Quality", display_number(after["quality_score"]))
        c.metric("Change", f"{quality['quality_improvement']:+.2f} pts")

        comparison = pd.DataFrame({
            "Metric": ["Completeness", "Uniqueness", "Consistency"],
            "Before": [before["completeness"], before["uniqueness"], before["consistency"]],
            "After": [after["completeness"], after["uniqueness"], after["consistency"]],
        }).melt(
            id_vars="Metric", var_name="Dataset", value_name="Score"
        ).dropna(subset=["Score"])

        figure = px.bar(
            comparison, x="Metric", y="Score", color="Dataset", barmode="group",
            color_discrete_map={"Before": "#A4BFCB", "After": "#359D8D"},
            range_y=[0, 105],
        )
        st.plotly_chart(style_chart(figure), use_container_width=True)
        st.caption(
            "Quality scores reflect completeness, uniqueness and formatting rules; "
            "they do not establish the accuracy of individual values."
        )

    with st.container(border=True):
        section_heading("Integrity Assessment")
        integrity = validation["integrity"]
        if integrity["warnings"]:
            st.warning(integrity["status"])
            for warning in integrity["warnings"]:
                st.write("- " + str(warning))
        else:
            st.success("No configured integrity warnings triggered.")

        with st.expander("Statistical Comparison"):
            statistics = pd.DataFrame.from_dict(
                validation["statistical_comparison"], orient="index"
            )
            if statistics.empty:
                st.caption("No comparable numerical variables.")
            else:
                st.dataframe(statistics.round(3), use_container_width=True)

        with st.expander("Detailed Cleaning Log"):
            st.json(make_json_safe(cleaning_log))

        with st.expander("Executive Summary"):
            st.write(report["executive_summary"])

    _, download, report_button = st.columns([1, 1.3, 1])
    with download:
        st.download_button(
            "↓ Download Clean CSV",
            data=cleaned.to_csv(index=False),
            file_name="cleansource_cleaned.csv",
            mime="text/csv",
            type="primary",
            disabled=stale,
            use_container_width=True,
        )
    with report_button:
        if st.button("View Report", disabled=stale, use_container_width=True):
            report_popup()


# APPLICATION ROUTER

if st.session_state.page > 1 and st.session_state.dataset is None:
    st.session_state.page = 1

if st.session_state.page == 1:
    import_page()
elif st.session_state.page == 2:
    profile_page()
elif st.session_state.page == 3:
    cleaning_page()
else:
    navigate(1)
