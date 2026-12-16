'''he ingestion module is responsible for importing
raw datasets into our data cleaning engine.Regardless of the original
data source,
the module should return a standardized Pandas DataFramethat
the other modules can work with.'''


import pandas as pd
import os
import sqlite3


def load_data(file_path, query=None):
    """
    Load a structured dataset into a Pandas DataFrame.
    """

    # Check if file exists
    if not os.path.isfile(file_path):
        raise FileNotFoundError("File does not exist.")

    # Identify file extension
    extension = os.path.splitext(file_path)[1].lower()

    # Load dataset based on file type
    if extension == ".csv":
        df = pd.read_csv(file_path)

    elif extension == ".xlsx":
        df = pd.read_excel(file_path)

    elif extension == ".json":
        df = pd.read_json(file_path)

    elif extension in (".db", ".sqlite", ".sqlite3"):
        if query is None:
            raise ValueError("A SQL query is required.")

        connection = sqlite3.connect(file_path)

        try:
            df = pd.read_sql_query(query, connection)
        finally:
            connection.close()

    else:
        raise ValueError("Unsupported file type.")

    # Check if dataset is empty
    if df.empty:
        raise ValueError("Dataset is empty.")

    return df


def dataset_summary(df):
    """
    Return basic information about the imported dataset.
    """

    summary = {
        "rows": df.shape[0],
        "columns": df.shape[1],
        "column_names": df.columns.tolist(),
        "memory_bytes": int(df.memory_usage(deep=True).sum())
    }

    return summary
