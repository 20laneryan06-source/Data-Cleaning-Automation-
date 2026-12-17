"""
CleanSource

Three-stage data profiling, cleaning, validation,
and reporting application.

Developed by Ryan Lane.
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import json
import sqlite3
import hashlib
import html

from pathlib import Path
from tempfile import TemporaryDirectory

from src.ingestion import load_data
from src.profiler import profile_data

from src.cleaner import (
    clean_data,
    recommend_cleaning,
    clean_column_names,
    standardize_strings,
    correct_data_types,
    detect_constant_columns
)

from src.validator import (
    calculate_quality_score,
    validate_data
)

from src.reporter import (
    generate_report,
    generate_markdown,
    make_json_safe
)


# ==========================================
# APPLICATION CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="CleanSource",
    page_icon="✧",
    layout="wide",
    initial_sidebar_state="collapsed"
)

ROOT = Path(__file__).resolve().parent

css_path = ROOT / "assets" / "styles.css"

if css_path.exists():

    st.markdown(
        "<style>"
        + css_path.read_text(encoding="utf-8")
        + "</style>",
        unsafe_allow_html=True
    )


# ==========================================
# SESSION STATE
# ==========================================

defaults = {
    "page": 1,
    "dataset": None,
    "dataset_name": None,
    "dataset_key": None,
    "profile": None,
    "recommendations": [],
    "original_quality": None,
    "results": None
}

for key, value in defaults.items():

    if key not in st.session_state:

        st.session_state[key] = value


def navigate(page):

    st.session_state.page = page
    st.rerun()


def reset_dataset():

    for key, value in defaults.items():

        st.session_state[key] = value

    st.rerun()


# ==========================================
# DESIGN COMPONENTS
# ==========================================

LOGO = """
<svg width="36" height="36"
viewBox="0 0 24 24" fill="none"
stroke="#105E5C" stroke-width="1.7"
stroke-linecap="round"
stroke-linejoin="round">
<path d="M12 2L14.7 9.3L22 12
L14.7 14.7L12 22L9.3 14.7
L2 12L9.3 9.3Z"/>
<path d="M20 2V8M17 5H23"/>
</svg>
"""

def render_data_preview(df):

    table = df.head(5).to_html(
        index=False,
        border=0,
        escape=True,
        na_rep="—"
    )

    st.markdown(
        '<div class="data-preview">'
        + table
        + '</div>',
        unsafe_allow_html=True
    )
def render_header(page):

    left, right = st.columns([1.2, 1])

    with left:

        st.markdown(
            '<div class="brand">'
            '<div class="brand-icon">'
            + LOGO
            + '</div>'
            '<div class="brand-name">'
            'Clean<span>Source</span>'
            '</div></div>',
            unsafe_allow_html=True
        )

    with right:

        stages = ["Import", "Profile", "Clean"]

        parts = ['<div class="progress-track">']

        for index, stage in enumerate(stages, start=1):

            state = ""

            if index < page:
                state = "complete"

            elif index == page:
                state = "active"

            symbol = "✓" if index < page else str(index)

            parts.append(
                f'<div class="progress-step {state}">'
                f'<div class="step-circle">{symbol}</div>'
                f'{stage}</div>'
            )

            if index < 3:

                parts.append(
                    '<div class="progress-line"></div>'
                )

        parts.append("</div>")

        st.markdown(
            "".join(parts),
            unsafe_allow_html=True
        )

    st.divider()


def section_heading(title, description=None):

    st.markdown(
        '<div class="section-heading">'
        '<h3>' + html.escape(title) + '</h3>'
        '</div>',
        unsafe_allow_html=True
    )

    if description:

        st.markdown(
            '<div class="subtitle">'
            + html.escape(description)
            + '</div>',
            unsafe_allow_html=True
        )

def footer():

    st.markdown(
        '<div class="clean-footer">'
        'CleanSource · Automated Data Quality Workspace'
        ' · student project by Ryan Lane'
        '</div>',
        unsafe_allow_html=True
    )

def style_chart(figure):

    figure.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(
            color="#103E46",
            family="Arial"
        ),
        margin=dict(
            l=15,
            r=15,
            t=45,
            b=15
        ),
        height=320,
        legend_title_text=""
    )

    figure.update_xaxes(
        gridcolor="#D2E4E8"
    )

    figure.update_yaxes(
        gridcolor="#D2E4E8"
    )

    return figure


def recommendation_text(item):

    column = item.get("column")

    issue = str(item.get("issue", ""))

    action = str(
        item.get("recommendation", "")
    )

    if column is not None:

        text = (
            str(column) + ": "
            + issue + " — " + action
        )

    else:

        text = issue + " — " + action

    if "count" in item:

        text += " (" + str(item["count"]) + ")"

    return text


def render_recommendations(items):

    if not items:

        st.info("No cleaning issues were identified.")
        return

    for item in items:

        text = html.escape(
            recommendation_text(item)
        )

        st.markdown(
            '<div class="recommendation">'
            '<span class="recommendation-dot"></span>'
            '<span>' + text + '</span>'
            '</div>',
            unsafe_allow_html=True
        )


@st.dialog("Cleaning Recommendations", width="large")
def recommendations_popup():

    items = st.session_state.recommendations

    st.caption(
        "Review these recommendations before "
        "applying transformations."
    )

    render_recommendations(items)

    for item in items:

        if "reason" in item:

            st.caption(
                str(item.get("column", "Dataset"))
                + ": " + item["reason"]
            )

    st.info(
        "Recommendations require human review. "
        "Outliers and duplicate observations may "
        "represent legitimate data."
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
        key="popup_markdown"
    )

    st.download_button(
        "Download JSON Report",
        data=json.dumps(
            make_json_safe(report),
            indent=4,
            allow_nan=False
        ),
        file_name="cleansource_report.json",
        mime="application/json",
        key="popup_json"
    )


# ==========================================
# DATA IMPORT
# ==========================================

def get_database_tables(uploaded):

    with TemporaryDirectory() as directory:

        path = Path(directory) / "database.db"

        path.write_bytes(uploaded.getvalue())

        connection = sqlite3.connect(path)

        try:

            tables = pd.read_sql_query(
                "SELECT name FROM sqlite_master "
                "WHERE type = 'table' "
                "AND name NOT LIKE 'sqlite_%'",
                connection
            )["name"].tolist()

        finally:

            connection.close()

    return tables


def import_dataset(uploaded, table=None):

    with TemporaryDirectory() as directory:

        path = (
            Path(directory)
            / Path(uploaded.name).name
        )

        path.write_bytes(uploaded.getvalue())

        query = None

        if table is not None:

            safe_table = table.replace('"', '""')

            query = (
                'SELECT * FROM "'
                + safe_table + '"'
            )

        df = load_data(path, query=query)

    return df


# ==========================================
# PAGE 1 - IMPORT
# ==========================================

def import_page():

    render_header(1)

    st.markdown(
        """
        <div class="upload-hero">
            <h1>Prepare your data with confidence.</h1>
            <p>
                Import a dataset to automatically identify
                quality issues, explore statistics,
                and prepare analysis-ready data.
            </p>
        </div>
        """,
        unsafe_allow_html=True
    )

    left, center, right = st.columns([1, 5, 1])

    with center:

        with st.container(border=True):

            section_heading(
                "Import Dataset",
                "Upload a structured data file to begin."
            )

            uploaded = st.file_uploader(
                "Select your dataset",
                type=[
                    "csv",
                    "xlsx",
                    "json",
                    "db",
                    "sqlite",
                    "sqlite3"
                ],
                label_visibility="collapsed"
            )

            st.markdown(
                """
                <div style="text-align:center">
                    <span class="format-chip">CSV</span>
                    <span class="format-chip">Excel</span>
                    <span class="format-chip">JSON</span>
                    <span class="format-chip">SQLite</span>
                </div>
                """,
                unsafe_allow_html=True
            )

            table = None
            ready = uploaded is not None

            if uploaded is not None:

                extension = Path(
                    uploaded.name
                ).suffix.lower()

                if extension in (
                    ".db", ".sqlite", ".sqlite3"
                ):

                    try:

                        tables = get_database_tables(
                            uploaded
                        )

                        if tables:

                            table = st.selectbox(
                                "Select database table",
                                tables
                            )

                        else:

                            st.error(
                                "No database tables found."
                            )

                            ready = False

                    except Exception as error:

                        st.error(str(error))
                        ready = False

            st.caption(
                "Maximum file size: 200 MB. "
                "No external AI APIs are required."
            )

            if st.button(
                "Continue to Profiling →",
                type="primary",
                disabled=not ready,
                use_container_width=True
            ):

                try:

                    with st.spinner(
                        "Importing and profiling dataset..."
                    ):

                        dataset_key = hashlib.sha256(
                            uploaded.getvalue()
                            + uploaded.name.encode()
                            + str(table).encode()
                        ).hexdigest()

                        df = import_dataset(
                            uploaded, table
                        )

                        profile = profile_data(df)

                        recommendations = (
                            recommend_cleaning(
                                df, profile
                            )
                        )

                        quality = (
                            calculate_quality_score(df)
                        )

                        if (
                            st.session_state.dataset_key
                            != dataset_key
                        ):

                            st.session_state.results = None

                        st.session_state.dataset = df

                        st.session_state.dataset_name = (
                            uploaded.name
                        )

                        st.session_state.dataset_key = (
                            dataset_key
                        )

                        st.session_state.profile = profile

                        st.session_state.recommendations = (
                            recommendations
                        )

                        st.session_state.original_quality = (
                            quality
                        )

                    navigate(2)

                except Exception as error:

                    st.error(
                        "Unable to import dataset: "
                        + str(error)
                    )

    st.write("")

    a, b, c = st.columns(3)

    with a:

        with st.container(border=True):

            st.subheader("01 · Profile")

            st.caption(
                "Understand variable types, distributions "
                "and data quality issues."
            )

    with b:

        with st.container(border=True):

            st.subheader("02 · Clean")

            st.caption(
                "Configure statistically informed "
                "data cleaning operations."
            )

    with c:

        with st.container(border=True):

            st.subheader("03 · Validate")

            st.caption(
                "Review improvements and export "
                "your cleaned dataset."
            )

    footer()


# ==========================================
# PAGE 2 - PROFILE
# ==========================================

def profile_page():

    render_header(2)

    df = st.session_state.dataset

    profile = st.session_state.profile

    recommendations = (
        st.session_state.recommendations
    )

    quality = st.session_state.original_quality

    missing_count = int(
        df.isna().sum().sum()
    )

    duplicate_count = profile["duplicates"]["count"]

    # FILE OVERVIEW

    with st.container(border=True):

        name, rows, columns, missing = st.columns(
            [2, 1, 1, 1]
        )

        with name:

            st.subheader(
                st.session_state.dataset_name
            )

            st.caption("Uploaded dataset · Ready to profile")

        with rows:

            st.metric(
                "Rows",
                f"{len(df):,}"
            )

        with columns:

            st.metric(
                "Columns",
                len(df.columns)
            )

        with missing:

            st.metric(
                "Missing Values",
                f"{missing_count:,}"
            )

    # MAIN TWO-COLUMN LAYOUT

    main, side = st.columns([2, 1])

    with main:

        with st.container(border=True):

            section_heading(
                "Dataset Preview",
                "First 5 rows from your dataset"
            )

            st.dataframe(
                df.head(5),
                hide_index=True,
                use_container_width=True
            )

        with st.container(border=True):

            section_heading(
                "Statistical Profile",
                "Key characteristics and summary statistics"
            )

            variable_types = profile["variable_types"]

            numerical = sum(
                value == "Numerical"
                for value in variable_types.values()
            )

            categorical = sum(
                value == "Categorical"
                for value in variable_types.values()
            )

            total_cells = df.shape[0] * df.shape[1]

            missing_percent = (
                missing_count / total_cells * 100
                if total_cells else 0
            )

            duplicate_percent = (
                duplicate_count / len(df) * 100
                if len(df) else 0
            )

            a, b, c, d = st.columns(4)

            a.metric(
                "Numerical Columns",
                numerical
            )

            b.metric(
                "Categorical Columns",
                categorical
            )

            c.metric(
                "Missing Values",
                f"{missing_count:,}"
            )

            d.metric(
                "Duplicates",
                f"{duplicate_count:,}"
            )

            st.caption(
                f"Missing cells: {missing_percent:.2f}%"
                f" · Duplicate rows: {duplicate_percent:.2f}%"
            )

            numeric_columns = list(
                profile["descriptive_statistics"].keys()
            )

            if numeric_columns:

                selected = st.selectbox(
                    "Statistical summary variable",
                    numeric_columns,
                    key="summary_variable"
                )

                stats = profile[
                    "descriptive_statistics"
                ][selected]

                a, b, c = st.columns(3)

                a.metric(
                    "Mean",
                    f"{stats['mean']:,.2f}"
                )

                b.metric(
                    "Median",
                    f"{stats['median']:,.2f}"
                )

                c.metric(
                    "Standard Deviation",
                    f"{stats['std']:,.2f}"
                )

    with side:

        with st.container(border=True):

            section_heading(
                "Cleaning Recommendations"
            )

            render_recommendations(
                recommendations[:5]
            )

            if len(recommendations) > 5:

                st.caption(
                    f"{len(recommendations) - 5} "
                    "additional recommendations"
                )

            if st.button(
                "View All Recommendations",
                use_container_width=True
            ):

                recommendations_popup()

        with st.container(border=True):

            section_heading("Data Quality")

            st.metric(
                "Quality Score",
                f"{quality['quality_score']:.2f}/100"
            )

            for key in [
                "completeness",
                "uniqueness",
                "consistency"
            ]:

                value = quality[key]

                if value is not None:

                    st.write(
                        key.capitalize()
                        + f" — {value:.2f}%"
                    )

                    st.progress(
                        min(1.0, max(0.0, value / 100))
                    )

    # COMPLETE STATISTICAL PROFILE

    with st.container(border=True):

        section_heading(
            "Complete Statistical Profile",
            "Explore the full dataset characteristics"
        )

        tabs = st.tabs([
            "Variable Types",
            "Descriptive Statistics",
            "Missing Values",
            "Distributions",
            "Correlations"
        ])

        with tabs[0]:

            variable_table = pd.DataFrame(
                list(variable_types.items()),
                columns=["Variable", "Type"]
            )

            variable_table["Unique Values"] = [
                df[column].nunique()
                for column in variable_types
            ]

            st.dataframe(
                variable_table,
                hide_index=True,
                use_container_width=True
            )

        with tabs[1]:

            statistics = pd.DataFrame.from_dict(
                profile["descriptive_statistics"],
                orient="index"
            )

            if statistics.empty:

                st.info(
                    "No numerical variables available."
                )

            else:

                st.dataframe(
                    statistics.round(3),
                    use_container_width=True
                )

        with tabs[2]:

            missing_table = pd.DataFrame.from_dict(
                profile["missing_values"],
                orient="index"
            )

            missing_table.index.name = "Variable"

            missing_table = (
                missing_table.reset_index()
                .sort_values(
                    "percentage",
                    ascending=False
                )
            )

            missing_table["Variable"] = (
                missing_table["Variable"].astype(str)
            )

            figure = px.bar(
                missing_table,
                x="Variable",
                y="percentage",
                color_discrete_sequence=["#359D8D"],
                labels={
                    "percentage": "Missing (%)"
                }
            )

            st.plotly_chart(
                style_chart(figure),
                use_container_width=True
            )

            st.dataframe(
                missing_table,
                hide_index=True,
                use_container_width=True
            )

        with tabs[3]:

            if numeric_columns:

                variable = st.selectbox(
                    "Select variable",
                    numeric_columns,
                    key="distribution_variable"
                )

                left, right = st.columns(2)

                with left:

                    figure = px.histogram(
                        df,
                        x=variable,
                        title="Distribution",
                        color_discrete_sequence=[
                            "#359D8D"
                        ]
                    )

                    st.plotly_chart(
                        style_chart(figure),
                        use_container_width=True
                    )

                with right:

                    figure = px.box(
                        df,
                        y=variable,
                        title="Potential Outliers",
                        color_discrete_sequence=[
                            "#359D8D"
                        ]
                    )

                    st.plotly_chart(
                        style_chart(figure),
                        use_container_width=True
                    )

            else:

                st.info(
                    "No numerical variables available."
                )

        with tabs[4]:

            if len(numeric_columns) >= 2:

                method = st.selectbox(
                    "Correlation method",
                    ["pearson", "spearman"]
                )

                correlation = df[
                    numeric_columns
                ].corr(method=method)

                figure = px.imshow(
                    correlation,
                    text_auto=".2f",
                    color_continuous_scale=[
                        "#467C9D",
                        "#F4FAFA",
                        "#359D8D"
                    ],
                    zmin=-1,
                    zmax=1,
                    title=(
                        method.capitalize()
                        + " Correlation Matrix"
                    )
                )

                figure = style_chart(figure)

                figure.update_layout(
                    height=min(
                        900,
                        max(400, len(numeric_columns) * 50)
                    )
                )

                st.plotly_chart(
                    figure,
                    use_container_width=True
                )

            else:

                st.info(
                    "At least two numerical variables "
                    "are required."
                )

    st.divider()

    back, spacer, forward = st.columns([1, 2, 1.4])

    with back:

        if st.button(
            "← Back",
            use_container_width=True
        ):

            navigate(1)

    with forward:

        if st.button(
            "Continue to Cleaning →",
            type="primary",
            use_container_width=True
        ):

            navigate(3)

    footer()


# ==========================================
# CLEANING CONFIGURATION
# ==========================================

def cleaning_controls(df):

    widget_prefix = (
        "clean_" + st.session_state.dataset_key[:12]
    )

    def key(name):

        return widget_prefix + "_" + str(name)

    rename = st.checkbox(
        "Standardize column names",
        value=True,
        key=key("rename")
    )

    strings = st.checkbox(
        "Trim whitespace and normalize empty strings",
        value=True,
        key=key("strings")
    )

    convert = st.checkbox(
        "Correct numerical data types",
        value=False,
        key=key("convert")
    )

    duplicates = st.checkbox(
        "Remove exact duplicate rows",
        value=False,
        key=key("duplicates")
    )

    # Preview transformations to synchronize
    # variable names with the cleaning engine.

    configuration_df = df.copy()

    if rename:

        configuration_df = clean_column_names(
            configuration_df
        )

    if strings:

        configuration_df = standardize_strings(
            configuration_df
        )

    if convert:

        configuration_df, _ = correct_data_types(
            configuration_df
        )

    if duplicates:

        configuration_df = (
            configuration_df.drop_duplicates()
        )

    missing_strategies = {}

    with st.expander("Missing Value Treatment"):

        missing_columns = configuration_df.columns[
            configuration_df.isna().any()
        ].tolist()

        if not missing_columns:

            st.caption(
                "No missing values detected."
            )

        for index, column in enumerate(missing_columns):

            methods = ["skip", "mode", "drop"]

            if (
                pd.api.types.is_numeric_dtype(
                    configuration_df[column]
                )
                and not pd.api.types.is_bool_dtype(
                    configuration_df[column]
                )
            ):

                methods = [
                    "skip",
                    "mean",
                    "median",
                    "mode",
                    "drop"
                ]

            missing_strategies[column] = st.selectbox(
                str(column),
                methods,
                key=key(
                    "missing_" + str(index)
                    + "_" + str(column)
                )
            )

    with st.expander("Constant Variables"):

        constants = detect_constant_columns(
            configuration_df
        )

        selected_constants = st.multiselect(
            "Remove selected constant columns",
            constants,
            key=key("constants")
        )

    with st.expander("Outlier Analysis"):

        numeric_columns = configuration_df.select_dtypes(
            include="number"
        ).columns.tolist()

        numeric_columns = [
            column for column in numeric_columns
            if column not in selected_constants
        ]

        selected_outliers = st.multiselect(
            "Variables to evaluate",
            numeric_columns,
            key=key("outliers")
        )

        method = st.selectbox(
            "Detection method",
            ["iqr", "zscore"],
            key=key("method")
        )

        treatment = st.selectbox(
            "Treatment",
            ["flag", "cap", "remove"],
            key=key("treatment")
        )

        st.caption(
            "Outliers may be valid observations. "
            "Flagging is the safest default."
        )

    return {
        "clean_column_names": rename,
        "standardize_strings": strings,
        "correct_data_types": convert,
        "remove_duplicates": duplicates,
        "missing_strategies": missing_strategies,
        "constant_columns": selected_constants,
        "outlier_columns": selected_outliers,
        "outlier_method": method,
        "outlier_treatment": treatment
    }


# ==========================================
# EXECUTE PIPELINE
# ==========================================

def execute_pipeline(df, options):

    cleaned, cleaning_log = clean_data(
        df, options
    )

    validation = validate_data(
        df, cleaned, cleaning_log
    )

    report = generate_report(
        df,
        cleaned,
        cleaning_log,
        dataset_name=st.session_state.dataset_name,
        profile=st.session_state.profile,
        validation=validation
    )

    st.session_state.results = {
        "cleaned": cleaned,
        "cleaning_log": cleaning_log,
        "validation": validation,
        "report": report,
        "options": options
    }


def pipeline_item(name, enabled, completed):

    if enabled and completed:

        status = "✓ Completed"
        css_class = "completed"

    elif enabled:

        status = "Ready"
        css_class = ""

    else:

        status = "Not selected"
        css_class = ""

    st.markdown(
        '<div class="pipeline-item">'
        '<span>' + html.escape(name) + '</span>'
        '<span class="pipeline-status '
        + css_class + '">'
        + status + '</span></div>',
        unsafe_allow_html=True
    )


# ==========================================
# PAGE 3 - CLEAN AND RESULTS
# ==========================================

def cleaning_page():

    render_header(3)

    df = st.session_state.dataset

    with st.container(border=True):

        section_heading(
            "Cleaning Pipeline",
            "Configure cleaning steps and execute your program."
        )

        left, right = st.columns([1.6, 1])

        with left:

            options = cleaning_controls(df)

        with right:

            results = st.session_state.results

            completed = (
                results is not None
                and results["options"] == options
            )

            pipeline_item(
                "Standardize column names",
                options["clean_column_names"],
                completed
            )

            pipeline_item(
                "Trim whitespace",
                options["standardize_strings"],
                completed
            )

            pipeline_item(
                "Correct data types",
                options["correct_data_types"],
                completed
            )

            pipeline_item(
                "Impute or treat missing values",
                any(
                    method != "skip"
                    for method in options[
                        "missing_strategies"
                    ].values()
                ),
                completed
            )

            pipeline_item(
                "Drop duplicates",
                options["remove_duplicates"],
                completed
            )

            pipeline_item(
                "Remove constant variables",
                bool(options["constant_columns"]),
                completed
            )

            pipeline_item(
                "Evaluate outliers",
                bool(options["outlier_columns"]),
                completed
            )

            st.write("")

            if st.button(
                "▷ Run Cleaning Program",
                type="primary",
                use_container_width=True
            ):

                st.session_state.results = None

                try:

                    with st.spinner(
                        "Executing cleaning pipeline..."
                    ):

                        execute_pipeline(
                            df, options
                        )

                    st.rerun()

                except Exception as error:

                    st.error(
                        "Cleaning failed: "
                        + str(error)
                    )

            st.caption(
                "Apply the selected cleaning steps "
                "to your dataset."
            )

    if st.session_state.results is not None:

        render_results(options)

    else:

        with st.container(border=True):

            section_heading("Results Summary")

            st.info(
                "Run the cleaning program to view "
                "your results."
            )

    st.divider()

    back, spacer, reset = st.columns([1, 2, 1])

    with back:

        if st.button(
            "← Back to Profile",
            use_container_width=True
        ):

            navigate(2)

    with reset:

        if st.button(
            "Import New Dataset",
            use_container_width=True
        ):

            reset_dataset()

    footer()


# ==========================================
# RESULTS COMPONENT
# ==========================================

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

    # RESULTS SUMMARY

    with st.container(border=True):

        title, status = st.columns([1, 1])

        with title:

            section_heading("Results Summary")

        with status:

            if stale:

                st.warning(
                    "Settings changed. Run cleaning again."
                )

            else:

                st.success(
                    "Cleaning pipeline completed"
                )

        a, b, c, d = st.columns(4)

        a.metric(
            "Rows",
            f"{quality['rows_before']:,} → "
            f"{quality['rows_after']:,}"
        )

        b.metric(
            "Missing Values",
            f"{quality['missing_before']:,} → "
            f"{quality['missing_after']:,}"
        )

        c.metric(
            "Duplicates",
            f"{quality['duplicates_before']:,} → "
            f"{quality['duplicates_after']:,}"
        )

        before_consistency = before["consistency"]

        after_consistency = after["consistency"]

        before_text = (
            f"{before_consistency:.1f}%"
            if before_consistency is not None
            else "N/A"
        )

        after_text = (
            f"{after_consistency:.1f}%"
            if after_consistency is not None
            else "N/A"
        )

        d.metric(
            "Formatting Consistency",
            before_text + " → " + after_text
        )

    # OUTPUT PREVIEW

    with st.container(border=True):

        section_heading(
            "Output Preview",
            "Preview of the cleaned dataset (first 5 rows)"
        )

        st.dataframe(
            cleaned.head(5),
            hide_index=True,
            use_container_width=True
        )

    # QUALITY COMPARISON

    with st.container(border=True):

        section_heading("Data Quality Assessment")

        a, b, c = st.columns(3)

        a.metric(
            "Original Quality",
            f"{before['quality_score']:.2f}"
        )

        b.metric(
            "Cleaned Quality",
            f"{after['quality_score']:.2f}"
        )

        c.metric(
            "Change",
            f"{quality['quality_improvement']:+.2f} pts"
        )

        comparison = pd.DataFrame({
            "Metric": [
                "Completeness",
                "Uniqueness",
                "Consistency"
            ],
            "Before": [
                before["completeness"],
                before["uniqueness"],
                before["consistency"]
            ],
            "After": [
                after["completeness"],
                after["uniqueness"],
                after["consistency"]
            ]
        })

        comparison = comparison.melt(
            id_vars="Metric",
            var_name="Dataset",
            value_name="Score"
        ).dropna()

        figure = px.bar(
            comparison,
            x="Metric",
            y="Score",
            color="Dataset",
            barmode="group",
            color_discrete_map={
                "Before": "#A4BFCB",
                "After": "#359D8D"
            },
            range_y=[0, 105]
        )

        st.plotly_chart(
            style_chart(figure),
            use_container_width=True
        )

        st.caption(
            "Quality scores measure defined completeness, "
            "uniqueness and formatting rules. They do not "
            "guarantee the accuracy of individual values."
        )

    # INTEGRITY WARNINGS

    with st.container(border=True):

        section_heading("Integrity Assessment")

        integrity = validation["integrity"]

        if integrity["warnings"]:

            st.warning(
                integrity["status"]
            )

            for warning in integrity["warnings"]:

                st.write("- " + warning)

        else:

            st.success(
                "No configured integrity warnings triggered."
            )

        with st.expander(
            "Statistical Comparison"
        ):

            statistics = pd.DataFrame.from_dict(
                validation["statistical_comparison"],
                orient="index"
            )

            if statistics.empty:

                st.caption(
                    "No comparable numerical variables."
                )

            else:

                st.dataframe(
                    statistics.round(3),
                    use_container_width=True
                )

        with st.expander(
            "Detailed Cleaning Log"
        ):

            st.json(
                make_json_safe(cleaning_log)
            )

    # DOWNLOADS

    st.write("")

    spacer, download, report_button = st.columns(
        [1, 1.3, 1]
    )

    with download:

        st.download_button(
            "↓ Download Clean CSV",
            data=cleaned.to_csv(index=False),
            file_name="cleansource_cleaned.csv",
            mime="text/csv",
            type="primary",
            disabled=stale,
            use_container_width=True
        )

    with report_button:

        if st.button(
            "View Report",
            disabled=stale,
            use_container_width=True
        ):

            report_popup()


# ==========================================
# APPLICATION ROUTER
# ==========================================

if (
    st.session_state.page > 1
    and st.session_state.dataset is None
):

    st.session_state.page = 1

page = st.session_state.page

if page == 1:

    import_page()

elif page == 2:

    profile_page()

elif page == 3:

    cleaning_page()
