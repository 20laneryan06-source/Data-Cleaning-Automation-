
"""
Data Reporting Module

Generates structured analytical reports summarizing
dataset characteristics, cleaning operations,
data quality improvements, and integrity concerns.

Supports Markdown and JSON report exports.
"""

import json
import numpy as np
import pandas as pd
import math

from datetime import datetime, timezone
from pathlib import Path

from .profiler import profile_data
from .cleaner import recommend_cleaning
from .validator import validate_data


def generate_dataset_overview(profile):
    """
    Summarize the original dataset characteristics.
    """

    variable_counts = {}

    for variable_type in profile["variable_types"].values():

        variable_counts[variable_type] = (
            variable_counts.get(variable_type, 0) + 1
        )

    total_missing = sum(
        item["count"]
        for item in profile["missing_values"].values()
    )

    return {
        "rows": profile["rows"],
        "columns": profile["columns"],
        "variable_types": variable_counts,
        "total_missing_values": total_missing,
        "duplicate_records": profile["duplicates"]["count"]
    }


def generate_cleaning_summary(cleaning_log):
    """
    Summarize the transformations applied to a dataset.
    """

    operations = cleaning_log.get("operations", {})

    missing_treatments = operations.get(
        "missing_values", {}
    )

    missing_resolved = sum(
        result["missing_resolved"]
        for result in missing_treatments.values()
    )

    outlier_results = operations.get("outliers", {})

    outliers_flagged = sum(
        result["outlier_count"]
        for result in outlier_results.values()
    )

    column_names = operations.get("column_names", {})

    before = column_names.get("before", [])
    after = column_names.get("after", [])

    renamed_columns = sum(
        old != new
        for old, new in zip(before, after)
    )

    return {
        "rows_removed": cleaning_log.get(
            "rows_removed", 0
        ),

        "columns_removed": cleaning_log.get(
            "columns_removed", 0
        ),

        "columns_renamed": renamed_columns,

        "duplicates_removed": operations.get(
            "duplicates_removed", 0
        ),

        "strings_standardized": operations.get(
            "strings_standardized", False
        ),

        "missing_values_resolved": missing_resolved,

        "type_conversions": len(
            operations.get("type_conversions", {})
        ),

        "constant_columns_removed": operations.get(
            "constant_columns_removed", []
        ),

        "outliers_detected": outliers_flagged,

        "operations": operations
    }


def generate_quality_summary(validation):
    """
    Summarize changes in dataset quality metrics.
    """

    quality = validation["data_quality"]

    before = quality["quality_before"]
    after = quality["quality_after"]

    def metric_change(metric):

        original = before.get(metric)
        cleaned = after.get(metric)

        if original is None or cleaned is None:
            return None

        return round(cleaned - original, 2)

    return {
        "quality_score_before": before["quality_score"],

        "quality_score_after": after["quality_score"],

        "quality_improvement": quality["quality_improvement"],

        "completeness_change": metric_change(
            "completeness"
        ),

        "uniqueness_change": metric_change(
            "uniqueness"
        ),

        "consistency_change": metric_change(
            "consistency"
        ),

        "missing_before": quality["missing_before"],

        "missing_after": quality["missing_after"],

        "duplicates_before": quality["duplicates_before"],

        "duplicates_after": quality["duplicates_after"]
    }


def generate_executive_summary(overview, cleaning,
                               quality, integrity):
    """
    Generate a concise rule-based analytical summary.
    """

    statements = []

    statements.append(
        "The original dataset contained "
        + str(overview["rows"])
        + " rows and "
        + str(overview["columns"])
        + " columns."
    )

    statements.append(
        "Initial profiling identified "
        + str(overview["total_missing_values"])
        + " missing values and "
        + str(overview["duplicate_records"])
        + " duplicate records."
    )

    improvement = quality["quality_improvement"]

    if improvement > 0:

        statements.append(
            "The composite data quality score increased by "
            + str(improvement)
            + " points following cleaning."
        )

    elif improvement < 0:

        statements.append(
            "The composite data quality score decreased by "
            + str(abs(improvement))
            + " points following cleaning."
        )

    else:

        statements.append(
            "The composite data quality score remained unchanged."
        )

    statements.append(
        "The cleaning pipeline removed "
        + str(cleaning["rows_removed"])
        + " rows and "
        + str(cleaning["columns_removed"])
        + " columns."
    )

    statements.append(
        "Outlier analysis identified "
        + str(cleaning["outliers_detected"])
        + " potential statistical anomalies across "
        + "the evaluated variables."
    )

    if integrity["warning_count"] > 0:

        statements.append(
            "Validation identified "
            + str(integrity["warning_count"])
            + " integrity concerns requiring review."
        )

    else:

        statements.append(
            "No integrity warnings were triggered "
            + "under the configured validation rules."
        )

    return " ".join(statements)


def generate_report(original, cleaned, cleaning_log,
                    dataset_name="Unnamed Dataset",
                    profile=None, validation=None):
    """
    Generate a consolidated analytical report.

    Previously calculated profiles and validation results
    can be supplied to avoid redundant computations.
    """

    if profile is None:
        profile = profile_data(original)

    if validation is None:

        validation = validate_data(
            original, cleaned, cleaning_log
        )

    overview = generate_dataset_overview(profile)

    cleaning = generate_cleaning_summary(cleaning_log)

    quality = generate_quality_summary(validation)

    integrity = validation["integrity"]

    recommendations = recommend_cleaning(
        original, profile
    )

    executive_summary = generate_executive_summary(
        overview,
        cleaning,
        quality,
        integrity
    )

    report = {
        "dataset_name": dataset_name,

        "generated_at": datetime.now(
            timezone.utc
        ).isoformat(),

        "executive_summary": executive_summary,

        "dataset_overview": overview,

        "original_profile": profile,

        "cleaning_recommendations": recommendations,

        "cleaning_summary": cleaning,

        "quality_summary": quality,

        "statistical_comparison": validation[
            "statistical_comparison"
        ],

        "integrity_assessment": integrity,

        "final_dataset": {
            "rows": cleaned.shape[0],
            "columns": cleaned.shape[1],
            "column_names": cleaned.columns.tolist()
        }
    }

    return report


def format_value(value):
    """
    Format numerical values for readable reports.
    """

    if value is None:
        return "N/A"

    if isinstance(value, (float, np.floating)):

        if not math.isfinite(value):
            return "N/A"

        return format(value, ".2f")

    return str(value)


def markdown_cell(value):
    """
    Escape characters that may disrupt Markdown tables.
    """

    return (
        format_value(value)
        .replace("|", "\\|")
        .replace("\n", " ")
        .replace("\r", " ")
    )


def generate_markdown(report):
    """
    Convert a structured report into readable Markdown.
    """

    lines = []

    overview = report["dataset_overview"]
    cleaning = report["cleaning_summary"]
    quality = report["quality_summary"]
    integrity = report["integrity_assessment"]
    final = report["final_dataset"]

    lines.append("# Automated Data Quality Report")

    lines.append("")
    lines.append("Dataset: " + str(report["dataset_name"]))
    lines.append("Generated: " + report["generated_at"])

    lines.append("")
    lines.append("## Executive Summary")
    lines.append("")
    lines.append(report["executive_summary"])

    lines.append("")
    lines.append("## Dataset Overview")
    lines.append("")
    lines.append("| Metric | Value |")
    lines.append("|---|---:|")

    lines.append(
        "| Original rows | "
        + str(overview["rows"]) + " |"
    )

    lines.append(
        "| Original columns | "
        + str(overview["columns"]) + " |"
    )

    for variable_type, count in overview[
        "variable_types"
    ].items():

        lines.append(
            "| " + markdown_cell(variable_type)
            + " variables | " + str(count) + " |"
        )

    lines.append("")
    lines.append("## Before-and-After Comparison")
    lines.append("")
    lines.append("| Metric | Before | After |")
    lines.append("|---|---:|---:|")

    comparisons = [
        ("Rows", overview["rows"], final["rows"]),

        ("Columns", overview["columns"], final["columns"]),

        ("Missing values", quality["missing_before"],
         quality["missing_after"]),

        ("Duplicates", quality["duplicates_before"],
         quality["duplicates_after"]),

        ("Quality score", quality["quality_score_before"],
         quality["quality_score_after"])
    ]

    for name, before, after in comparisons:

        lines.append(
            "| " + name
            + " | " + format_value(before)
            + " | " + format_value(after) + " |"
        )

    lines.append("")
    lines.append("## Cleaning Operations")
    lines.append("")

    operations = [
        ("Rows removed", cleaning["rows_removed"]),

        ("Columns removed", cleaning["columns_removed"]),

        ("Columns renamed", cleaning["columns_renamed"]),

        ("Duplicates removed", cleaning["duplicates_removed"]),

        ("Missing values resolved during treatment",
         cleaning["missing_values_resolved"]),

        ("Data type conversions", cleaning["type_conversions"]),

        ("Outlier flags", cleaning["outliers_detected"])
    ]

    for name, value in operations:

        lines.append(
            "- " + name + ": " + str(value)
        )

    lines.append("")
    lines.append("## Data Quality Improvements")
    lines.append("")

    metrics = [
        ("Composite quality score",
         quality["quality_improvement"]),

        ("Completeness",
         quality["completeness_change"]),

        ("Uniqueness",
         quality["uniqueness_change"]),

        ("Formatting consistency",
         quality["consistency_change"])
    ]

    for name, value in metrics:

        lines.append(
            "- " + name + ": "
            + format_value(value)
            + " points"
        )

    lines.append("")
    lines.append("## Statistical Comparison")
    lines.append("")

    statistics = report["statistical_comparison"]

    if statistics:

        lines.append(
            "| Variable | Mean Before | Mean After "
            "| Median Before | Median After "
            "| Mean Change (%) |"
        )

        lines.append(
            "|---|---:|---:|---:|---:|---:|"
        )

        for column, result in statistics.items():

            values = [
                column,
                result["mean_before"],
                result["mean_after"],
                result["median_before"],
                result["median_after"],
                result["mean_change_percent"]
            ]

            lines.append(
                "| "
                + " | ".join(
                    markdown_cell(value)
                    for value in values
                )
                + " |"
            )

    else:

        lines.append(
            "No comparable numerical variables were available."
        )

    lines.append("")
    lines.append("## Original Cleaning Recommendations")
    lines.append("")

    recommendations = report["cleaning_recommendations"]

    if recommendations:

        for item in recommendations:

            column = item.get("column", "Dataset")

            description = (
                "- " + str(column)
                + ": " + item["issue"]
                + ". Recommended action: "
                + item["recommendation"]
            )

            if "reason" in item:

                description += ". Reason: " + item["reason"]

            lines.append(description)

    else:

        lines.append(
            "No cleaning recommendations were generated."
        )

    lines.append("")
    lines.append("## Integrity Assessment")
    lines.append("")
    lines.append("Status: " + integrity["status"])

    if integrity["warnings"]:

        for warning in integrity["warnings"]:

            lines.append("- " + warning)

    else:

        lines.append(
            "No configured integrity warnings were triggered."
        )

    lines.append("")
    lines.append("## Methodological Limitations")
    lines.append("")

    lines.append(
        "- Quality scores are based on custom, equally "
        "weighted quality metrics."
    )

    lines.append(
        "- Statistical outliers are not necessarily "
        "incorrect observations."
    )

    lines.append(
        "- Cleaning recommendations require domain "
        "knowledge and human review."
    )

    lines.append(
        "- Statistical changes are descriptive and "
        "do not establish statistical significance."
    )

    return "\n".join(lines)


def make_json_safe(value):
    """
    Convert Pandas and NumPy values into JSON-compatible
    Python data types.
    """

    if value is None or value is pd.NA or value is pd.NaT:
        return None

    if isinstance(value, dict):

        return {
            str(key): make_json_safe(item)
            for key, item in value.items()
        }

    if isinstance(value, (list, tuple, np.ndarray)):

        return [
            make_json_safe(item)
            for item in value
        ]

    if isinstance(value, np.generic):

        return make_json_safe(value.item())

    if isinstance(value, float):

        if not math.isfinite(value):
            return None

    if isinstance(value, (datetime, pd.Timestamp)):

        return value.isoformat()

    if isinstance(value, (str, int, float, bool)):

        return value

    return str(value)


def export_report(report, file_path):
    """
    Export a report as a Markdown or JSON file.
    """

    path = Path(file_path)

    extension = path.suffix.lower()

    if extension not in [".md", ".json"]:

        raise ValueError(
            "Report format must be .md or .json."
        )

    path.parent.mkdir(
        parents=True, exist_ok=True
    )

    if extension == ".md":

        path.write_text(
            generate_markdown(report),
            encoding="utf-8"
        )

    elif extension == ".json":

        safe_report = make_json_safe(report)

        with path.open("w", encoding="utf-8") as file:

            json.dump(
                safe_report,
                file,
                indent=4,
                ensure_ascii=False,
                allow_nan=False
            )

    return str(path)
