
"""
Data Cleaning Module

Automates data cleaning and transformation processes
for structured datasets while preserving data integrity
and maintaining a record of applied changes.
"""

import pandas as pd
import numpy as np
import re


def clean_column_names(df):
    """
    Standardize column names and prevent naming collisions.
    """

    df = df.copy()

    new_columns = []
    used_names = set()

    for column in df.columns:

        name = str(column).strip().lower()
        name = re.sub(r"[^a-z0-9]+", "_", name)
        name = name.strip("_")

        if not name:
            name = "column"

        original_name = name
        counter = 2

        while name in used_names:
            name = original_name + "_" + str(counter)
            counter += 1

        used_names.add(name)
        new_columns.append(name)

    df.columns = new_columns

    return df


def remove_duplicates(df):
    """
    Remove exact duplicate rows.
    """

    df = df.copy()

    before = len(df)

    df = df.drop_duplicates()

    removed = before - len(df)

    return df, removed


def standardize_strings(df):
    """
    Remove unnecessary whitespace from string values
    and convert empty strings into missing values.
    """

    df = df.copy()

    for column in df.select_dtypes(include=["object", "string"]):

        df[column] = df[column].map(
            lambda value: value.strip()
            if isinstance(value, str)
            else value
        )

        df[column] = df[column].replace("", np.nan)

    return df


def correct_data_types(df):
    """
    Convert string columns to numerical types when
    every nonmissing value can be converted safely.

    Preserve strings containing leading zeros because
    they may represent identifiers or postal codes.
    """

    df = df.copy()

    conversions = {}

    for column in df.select_dtypes(include=["object", "string"]):

        data = df[column].dropna()

        if data.empty:
            continue

        column_name = str(column).lower()

        name_parts = re.split(r"[^a-z0-9]+", column_name)

        protected_names = {
            "id", "zip", "postal", "code",
            "phone", "account", "identifier"
        }

        if protected_names.intersection(name_parts):
            continue

        leading_zeros = data.astype(str).str.match(
            r"^[+-]?0\d+$"
        ).any()

        if leading_zeros:
            continue

        converted = pd.to_numeric(data, errors="coerce")

        if converted.notna().all():

            original_type = str(df[column].dtype)

            df[column] = pd.to_numeric(
                df[column], errors="coerce"
            )

            conversions[column] = {
                "original_type": original_type,
                "new_type": str(df[column].dtype)
            }

    return df, conversions


def handle_missing_values(df, strategies=None):
    """
    Treat missing values using selected methods.

    Supported methods:
    mean, median, mode, drop, and skip.
    """

    df = df.copy()

    if strategies is None:
        strategies = {}

    treatments = {}

    for column, method in strategies.items():

        if column not in df.columns:
            raise ValueError("Column not found: " + str(column))

        before = int(df[column].isna().sum())

        if before == 0 or method == "skip":
            continue

        if method == "mean":

            if not pd.api.types.is_numeric_dtype(df[column]):
                raise ValueError("Mean requires numerical data.")

            value = df[column].mean()
            df[column] = df[column].fillna(value)

        elif method == "median":

            if not pd.api.types.is_numeric_dtype(df[column]):
                raise ValueError("Median requires numerical data.")

            value = df[column].median()
            df[column] = df[column].fillna(value)

        elif method == "mode":

            modes = df[column].mode()

            if not modes.empty:
                df[column] = df[column].fillna(modes.iloc[0])

        elif method == "drop":

            df = df.dropna(subset=[column])

        else:

            raise ValueError(
                "Unsupported missing value treatment: " + method
            )

        after = int(df[column].isna().sum())

        treatments[column] = {
            "method": method,
            "missing_before": before,
            "missing_after": after,
            "missing_resolved": before - after
        }

    return df, treatments


def detect_constant_columns(df):
    """
    Identify columns containing only one observed value.
    """

    constant_columns = []

    for column in df.columns:

        if df[column].nunique(dropna=True) == 1:
            constant_columns.append(column)

    return constant_columns


def remove_constant_columns(df, columns=None):
    """
    Remove explicitly selected constant columns.
    """

    df = df.copy()

    if columns is None:
        columns = []

    constant_columns = detect_constant_columns(df)

    removed = []

    for column in columns:

        if column in constant_columns:

            df = df.drop(columns=[column])
            removed.append(column)

    return df, removed


def handle_outliers(df, columns=None, method="iqr",
                    treatment="flag", threshold=3):
    """
    Detect and optionally treat statistical outliers.

    Detection methods:
    iqr and zscore

    Treatment methods:
    flag, cap, and remove
    """

    df = df.copy()

    if method not in ["iqr", "zscore"]:
        raise ValueError("Invalid outlier detection method.")

    if treatment not in ["flag", "cap", "remove"]:
        raise ValueError("Invalid outlier treatment.")

    if threshold <= 0:
        raise ValueError("Threshold must be positive.")

    if columns is None:

        columns = df.select_dtypes(
            include="number"
        ).columns.tolist()

    results = {}

    for column in columns:

        if column not in df.columns:
            continue

        if not pd.api.types.is_numeric_dtype(df[column]):
            continue

        data = df[column].replace(
            [np.inf, -np.inf], np.nan
        ).dropna()

        if len(data) < 4 or data.nunique() <= 1:
            continue

        if method == "iqr":

            q1 = data.quantile(0.25)
            q3 = data.quantile(0.75)

            iqr = q3 - q1

            if iqr == 0:
                continue

            lower = q1 - 1.5 * iqr
            upper = q3 + 1.5 * iqr

        elif method == "zscore":

            mean = data.mean()
            std = data.std()

            if std == 0 or pd.isna(std):
                continue

            lower = mean - threshold * std
            upper = mean + threshold * std

        mask = (
            (df[column] < lower) |
            (df[column] > upper)
        ).fillna(False)

        count = int(mask.sum())

        results[column] = {
            "method": method,
            "treatment": treatment,
            "outlier_count": count,
            "lower_bound": lower,
            "upper_bound": upper,
            "outlier_indices": df.index[mask].tolist()
        }

        if treatment == "cap":

            df[column] = df[column].astype(float).clip(
                lower=lower,
                upper=upper
            )

        elif treatment == "remove":

            df = df.loc[~mask].copy()

    return df, results


def recommend_cleaning(df, profile=None):
    """
    Generate cleaning recommendations using dataset
    characteristics and optional profiling results.

    Recommendations do not modify the dataset.
    """

    recommendations = []

    if profile is None:
        profile = {}

    duplicates = profile.get(
        "duplicates",
        {"count": int(df.duplicated().sum())}
    )

    if duplicates["count"] > 0:

        recommendations.append({
            "issue": "Duplicate records",
            "count": duplicates["count"],
            "recommendation": "Review and remove duplicates"
        })

    for column in df.columns:

        missing = int(df[column].isna().sum())

        percentage = (
            missing / len(df) * 100 if len(df) else 0
        )

        if missing > 0:

            data = df[column].dropna()

            if data.empty:

                method = "skip"
                reason = "Column contains no observed values"

            elif percentage > 40:

                method = "skip"
                reason = "High missingness requires manual review"

            elif pd.api.types.is_numeric_dtype(df[column]):

                skewness = data.skew()

                if pd.isna(skewness) or len(data) < 3:

                    method = "median"
                    reason = "Insufficient distribution information"

                elif abs(skewness) > 1:

                    method = "median"
                    reason = "Variable has a skewed distribution"

                else:

                    method = "mean"
                    reason = "Variable has limited skewness"

            else:

                method = "mode"
                reason = "Most frequently observed category"

            recommendations.append({
                "column": column,
                "issue": "Missing values",
                "count": missing,
                "percentage": round(percentage, 2),
                "recommendation": method,
                "reason": reason
            })

        if df[column].nunique(dropna=True) == 1:

            recommendations.append({
                "column": column,
                "issue": "Constant variable",
                "recommendation": "Review for possible removal"
            })

    _, outlier_results = handle_outliers(
        df, method="iqr", treatment="flag"
    )

    for column, result in outlier_results.items():

        if result["outlier_count"] > 0:

            recommendations.append({
                "column": column,
                "issue": "Potential statistical outliers",
                "count": result["outlier_count"],
                "recommendation": "Review flagged observations"
            })

    return recommendations


def clean_data(df, options=None):
    """
    Execute a configurable data cleaning pipeline.

    Returns:
    cleaned DataFrame and cleaning log.

    Potentially destructive operations require
    explicit user selection.
    """

    if df.empty:
        raise ValueError("Dataset is empty.")

    if options is None:
        options = {}

    cleaned = df.copy()

    cleaning_log = {
        "original_rows": df.shape[0],
        "original_columns": df.shape[1],
        "original_missing_values": int(
            df.isna().sum().sum()
        ),
        "operations": {}
    }

    # Standardize column names

    if options.get("clean_column_names", True):

        original_names = cleaned.columns.tolist()

        cleaned = clean_column_names(cleaned)

        cleaning_log["operations"]["column_names"] = {
            "before": original_names,
            "after": cleaned.columns.tolist()
        }

    # Standardize string formatting

    if options.get("standardize_strings", True):

        cleaned = standardize_strings(cleaned)

        cleaning_log["operations"]["strings_standardized"] = True

    # Correct numerical data types

    if options.get("correct_data_types", False):

        cleaned, conversions = correct_data_types(cleaned)

        cleaning_log["operations"]["type_conversions"] = conversions

    # Remove duplicate records

    if options.get("remove_duplicates", False):

        cleaned, removed = remove_duplicates(cleaned)

        cleaning_log["operations"]["duplicates_removed"] = removed

    # Treat missing values

    strategies = options.get("missing_strategies", {})

    if strategies:

        cleaned, treatments = handle_missing_values(
            cleaned, strategies
        )

        cleaning_log["operations"]["missing_values"] = treatments

    # Remove selected constant columns

    constant_columns = options.get("constant_columns", [])

    if constant_columns:

        cleaned, removed = remove_constant_columns(
            cleaned, constant_columns
        )

        cleaning_log["operations"]["constant_columns_removed"] = removed

    # Detect and treat outliers

    outlier_columns = options.get("outlier_columns", [])

    if outlier_columns:

        cleaned, results = handle_outliers(
            cleaned,
            columns=outlier_columns,
            method=options.get("outlier_method", "iqr"),
            treatment=options.get("outlier_treatment", "flag")
        )

        cleaning_log["operations"]["outliers"] = results

    # Generate final cleaning summary

    cleaning_log["final_rows"] = cleaned.shape[0]

    cleaning_log["final_columns"] = cleaned.shape[1]

    cleaning_log["final_missing_values"] = int(
        cleaned.isna().sum().sum()
    )

    cleaning_log["rows_removed"] = (
        df.shape[0] - cleaned.shape[0]
    )

    cleaning_log["columns_removed"] = (
        df.shape[1] - cleaned.shape[1]
    )

    cleaned = cleaned.reset_index(drop=True)

    return cleaned, cleaning_log
