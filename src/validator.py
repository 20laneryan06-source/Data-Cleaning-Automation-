
"""
Data Validation Module

Evaluates data quality, compares statistical properties,
and identifies potential data integrity issues before
and after automated cleaning.
"""

import pandas as pd
import numpy as np
from pandas.api.types import is_numeric_dtype, is_bool_dtype


def calculate_completeness(df):
    """
    Calculate the percentage of nonmissing data cells.
    """

    total_cells = df.shape[0] * df.shape[1]

    if total_cells == 0:
        return 0.0

    missing_cells = int(df.isna().sum().sum())

    completeness = (
        (total_cells - missing_cells) / total_cells
    ) * 100

    return round(completeness, 2)


def calculate_uniqueness(df):
    """
    Calculate the percentage of nonduplicate records.
    """

    if len(df) == 0:
        return 0.0

    duplicates = int(df.duplicated().sum())

    uniqueness = (
        (len(df) - duplicates) / len(df)
    ) * 100

    return round(uniqueness, 2)


def calculate_consistency(df):
    """
    Measure string formatting consistency using
    whitespace and empty-string validation rules.
    """

    total_checked = 0
    inconsistent = 0

    for column in df.select_dtypes(
        include=["object", "string", "category"]
    ).columns:

        for value in df[column].dropna():

            if isinstance(value, str):

                total_checked += 1

                if value != value.strip() or value.strip() == "":
                    inconsistent += 1

    if total_checked == 0:
        return None

    consistency = (
        (total_checked - inconsistent) / total_checked
    ) * 100

    return round(consistency, 2)


def calculate_quality_score(df):
    """
    Generate a composite data quality score using
    equally weighted applicable quality dimensions.
    """

    completeness = calculate_completeness(df)

    uniqueness = calculate_uniqueness(df)

    consistency = calculate_consistency(df)

    metrics = [completeness, uniqueness]

    if consistency is not None:
        metrics.append(consistency)

    if df.empty:
        score = 0.0
    else:
        score = sum(metrics) / len(metrics)

    return {
        "completeness": completeness,
        "uniqueness": uniqueness,
        "consistency": consistency,
        "quality_score": round(score, 2)
    }


def get_column_mapping(original, cleaned, cleaning_log=None):
    """
    Match original column names to cleaned column names
    using the recorded column renaming operation.
    """

    mapping = {
        column: column for column in original.columns
    }

    if cleaning_log is not None:

        operations = cleaning_log.get("operations", {})

        renamed = operations.get("column_names", {})

        before = renamed.get("before", [])
        after = renamed.get("after", [])

        if len(before) == len(after):
            mapping.update(dict(zip(before, after)))

    return {
        old: new
        for old, new in mapping.items()
        if new in cleaned.columns
    }


def compare_statistics(original, cleaned, cleaning_log=None):
    """
    Compare descriptive statistics for numerical
    variables before and after cleaning.
    """

    comparisons = {}

    mapping = get_column_mapping(
        original, cleaned, cleaning_log
    )

    for old_column, new_column in mapping.items():

        before = original[old_column]
        after = cleaned[new_column]

        if not is_numeric_dtype(before):
            continue

        if not is_numeric_dtype(after):
            continue

        if is_bool_dtype(before) or is_bool_dtype(after):
            continue

        before = before.replace(
            [np.inf, -np.inf], np.nan
        ).dropna()

        after = after.replace(
            [np.inf, -np.inf], np.nan
        ).dropna()

        if before.empty or after.empty:
            continue

        mean_before = float(before.mean())
        mean_after = float(after.mean())

        median_before = float(before.median())
        median_after = float(after.median())

        std_before = float(before.std())
        std_after = float(after.std())

        if mean_before != 0:

            mean_change = (
                (mean_after - mean_before)
                / abs(mean_before)
            ) * 100

        else:
            mean_change = None

        comparisons[new_column] = {
            "original_column": old_column,

            "observations_before": len(before),
            "observations_after": len(after),

            "mean_before": mean_before,
            "mean_after": mean_after,

            "mean_change_percent": (
                round(mean_change, 2)
                if mean_change is not None
                else None
            ),

            "median_before": median_before,
            "median_after": median_after,

            "std_before": std_before,
            "std_after": std_after,

            "min_before": float(before.min()),
            "min_after": float(after.min()),

            "max_before": float(before.max()),
            "max_after": float(after.max())
        }

    return comparisons


def validate_integrity(original, cleaned,
                       cleaning_log=None,
                       row_loss_threshold=20,
                       mean_change_threshold=10):
    """
    Identify potential data integrity concerns.

    Thresholds are configurable review heuristics,
    not formal statistical significance tests.
    """

    warnings = []

    original_rows = len(original)
    cleaned_rows = len(cleaned)

    original_columns = len(original.columns)
    cleaned_columns = len(cleaned.columns)

    rows_removed = original_rows - cleaned_rows

    row_loss_percent = (
        rows_removed / original_rows * 100
        if original_rows else 0
    )

    if cleaned.empty:

        warnings.append(
            "Cleaned dataset is empty."
        )

    if row_loss_percent > row_loss_threshold:

        warnings.append(
            "Row loss exceeds configured threshold: "
            + str(round(row_loss_percent, 2)) + "%"
        )

    if cleaned_rows > original_rows:

        warnings.append(
            "Unexpected increase in dataset rows."
        )

    if cleaned_columns < original_columns:

        warnings.append(
            str(original_columns - cleaned_columns)
            + " column(s) removed. Review for data loss."
        )

    if cleaned_columns > original_columns:

        warnings.append(
            "Dataset contains additional columns."
        )

    if cleaned.columns.duplicated().any():

        warnings.append(
            "Duplicate column names detected."
        )

    if cleaned.duplicated().sum() > 0:

        warnings.append(
            "Duplicate records remain in cleaned dataset."
        )

    numeric_data = cleaned.select_dtypes(include="number")

    infinite_values = int(
        numeric_data.isin([np.inf, -np.inf]).sum().sum()
    )

    if infinite_values > 0:

        warnings.append(
            str(infinite_values)
            + " infinite numerical values detected."
        )

    comparisons = compare_statistics(
        original, cleaned, cleaning_log
    )

    for column, result in comparisons.items():

        change = result["mean_change_percent"]

        if change is not None:

            if abs(change) > mean_change_threshold:

                warnings.append(
                    "Substantial mean change in column "
                    + str(column) + ": "
                    + str(change) + "%"
                )

    return {
        "rows_removed": rows_removed,
        "columns_removed": original_columns - cleaned_columns,
        "row_loss_percent": round(row_loss_percent, 2),
        "infinite_values": infinite_values,
        "warning_count": len(warnings),
        "warnings": warnings,
        "status": "Review Required" if warnings else "Passed"
    }


def compare_datasets(original, cleaned):
    """
    Generate before-and-after data quality comparisons.
    """

    original_quality = calculate_quality_score(original)
    cleaned_quality = calculate_quality_score(cleaned)

    original_missing = int(original.isna().sum().sum())
    cleaned_missing = int(cleaned.isna().sum().sum())

    original_duplicates = int(original.duplicated().sum())
    cleaned_duplicates = int(cleaned.duplicated().sum())

    quality_improvement = (
        cleaned_quality["quality_score"]
        - original_quality["quality_score"]
    )

    return {
        "rows_before": len(original),
        "rows_after": len(cleaned),

        "columns_before": len(original.columns),
        "columns_after": len(cleaned.columns),

        "missing_before": original_missing,
        "missing_after": cleaned_missing,
        "missing_reduction": (
            original_missing - cleaned_missing
        ),

        "duplicates_before": original_duplicates,
        "duplicates_after": cleaned_duplicates,
        "duplicate_reduction": (
            original_duplicates - cleaned_duplicates
        ),

        "quality_before": original_quality,
        "quality_after": cleaned_quality,

        "quality_improvement": round(
            quality_improvement, 2
        )
    }


def validate_data(original, cleaned, cleaning_log=None,
                  row_loss_threshold=20,
                  mean_change_threshold=10):
    """
    Generate a consolidated validation report.

    Returns data quality comparisons, statistical
    comparisons, and potential integrity concerns.
    """

    if original.empty:
        raise ValueError("Original dataset is empty.")

    validation = {
        "data_quality": compare_datasets(
            original, cleaned
        ),

        "statistical_comparison": compare_statistics(
            original, cleaned, cleaning_log
        ),

        "integrity": validate_integrity(
            original,
            cleaned,
            cleaning_log,
            row_loss_threshold,
            mean_change_threshold
        )
    }

    return validation
