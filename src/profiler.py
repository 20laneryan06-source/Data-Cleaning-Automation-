

import pandas as pd
import numpy as np
from scipy import stats


def classify_variables(df):
    """
    Classify columns based on their data types.
    """

    variable_types = {}

    for column in df.columns:

        if pd.api.types.is_bool_dtype(df[column]):
            variable_types[column] = "Boolean"

        elif pd.api.types.is_numeric_dtype(df[column]):
            variable_types[column] = "Numerical"

        elif pd.api.types.is_datetime64_any_dtype(df[column]):
            variable_types[column] = "Datetime"

        else:
            variable_types[column] = "Categorical"

    return variable_types


def missing_values(df):
    """
    Calculate missing value counts and percentages.
    """

    missing = {}

    for column in df.columns:

        count = int(df[column].isna().sum())
        percentage = (count / len(df)) * 100 if len(df) else 0

        missing[column] = {
            "count": count,
            "percentage": round(percentage, 2)
        }

    return missing


def detect_duplicates(df):
    """
    Identify duplicate rows within the dataset.
    """

    count = int(df.duplicated().sum())
    percentage = (count / len(df)) * 100 if len(df) else 0

    return {
        "count": count,
        "percentage": round(percentage, 2)
    }


def descriptive_statistics(df):
    """
    Calculate descriptive statistics for numerical variables.
    """

    numerical_data = df.select_dtypes(include="number")

    statistics = {}

    for column in numerical_data.columns:

        data = numerical_data[column]

        statistics[column] = {
            "mean": data.mean(),
            "median": data.median(),
            "std": data.std(),
            "variance": data.var(),
            "min": data.min(),
            "max": data.max(),
            "range": data.max() - data.min(),
            "q1": data.quantile(0.25),
            "q3": data.quantile(0.75),
            "skewness": data.skew(),
            "kurtosis": data.kurt(),
            "unique_values": data.nunique()
        }

    return statistics


def profile_data(df):
    """
    Generate a consolidated dataset profile.
    """

    if df.empty:
        raise ValueError("Dataset is empty.")

    profile = {
        "rows": df.shape[0],
        "columns": df.shape[1],
        "variable_types": classify_variables(df),
        "missing_values": missing_values(df),
        "duplicates": detect_duplicates(df),
        "descriptive_statistics": descriptive_statistics(df)
    }

    return profile
