# CleanSource

![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)
![SQL](https://img.shields.io/badge/SQL-SQLite-4479A1?logo=sqlite)
![Pandas](https://img.shields.io/badge/Pandas-150458?logo=pandas)
![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?logo=streamlit&logoColor=white)
![Status](https://img.shields.io/badge/Status-MVP%20Complete-359D8D)
![License](https://img.shields.io/badge/License-MIT-green)

**CleanSource is an automated data profiling, cleaning, and validation application designed to streamline the preparation of structured datasets across industries.**

## Overview

Raw datasets often contain missing values, duplicate records, inconsistent formatting, incorrect data types, and potential statistical anomalies. CleanSource combines Python-based automation with an interactive web interface to help analysts identify these issues, select appropriate transformations, and evaluate their effects.

The application uses explainable, rule-based recommendations and preserves the original dataset. It requires no paid APIs or external AI services.

## Features

- **Multi-format ingestion:** CSV, Excel (.xlsx), JSON, and SQLite (.db, .sqlite, .sqlite3).
- **Automated profiling:** Variable classification, missingness, duplicates, cardinality, descriptive statistics, skewness, and kurtosis.
- **Statistical visualization:** Histograms, box plots, missing-value charts, and Pearson and Spearman correlation matrices.
- **Cleaning recommendations:** Dataset-specific recommendations based on observed data characteristics.
- **Configurable transformations:** Column name normalization, whitespace removal, numerical type conversion, duplicate removal, mean/median/mode imputation, and optional constant-column removal.
- **Outlier analysis:** IQR and Z-score detection with options to flag, cap, or remove observations.
- **Data validation:** Before-and-after quality metrics, statistical comparisons, and integrity warnings.
- **Reporting and exports:** Cleaning logs, automatically generated executive summaries, cleaned CSV files, and Markdown/JSON reports.

## Analytical Workflow

| Stage | Functionality |
|---|---|
| **1. Import** | Upload a supported dataset or select a table from a SQLite database. |
| **2. Profile** | Preview data, explore statistics and visualizations, and review cleaning recommendations. |
| **3. Clean & Validate** | Configure and execute transformations, compare results, inspect warnings, and export the cleaned dataset and reports. |

## Statistical Methodology

| Method | Application |
|---|---|
| Descriptive statistics | Summarize central tendency, dispersion, and distribution characteristics. |
| Skewness | Inform recommendations for mean versus median imputation. |
| Interquartile range (IQR) | Flag observations outside the conventional 1.5 × IQR fences. |
| Z-score | Identify observations exceeding a configurable standardized-distance threshold. |
| Pearson and Spearman correlations | Explore linear and monotonic relationships between numerical variables. |
| Data quality scoring | Compare completeness, uniqueness, and applicable string-formatting consistency. |

## Technology Stack

| Technology | Application |
|---|---|
| Python | Core automation and analytical logic |
| SQLite / SQL | Database ingestion and querying |
| Pandas | Data manipulation and transformations |
| NumPy | Numerical computation |
| SciPy | Statistical tooling |
| Plotly | Interactive statistical visualizations |
| Streamlit | Web application and session management |
| HTML / CSS | Custom frontend styling |
| OpenPyXL | Excel file support |
| Git & GitHub | Version control and documentation |

## Getting Started

### Prerequisites

- Python 3
- Git (optional if downloading the repository as a ZIP)

### Installation

Clone or download this repository, then open a terminal in the project directory.

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

On Windows, you can use the Python launcher instead:

```powershell
py -m pip install -r requirements.txt
py -m streamlit run app.py
```

Open the local URL displayed in the terminal (typically http://localhost:8501).

## Project Architecture

```text
.
├── .streamlit/
│   └── config.toml
├── assets/
│   └── styles.css
├── src/
│   ├── __init__.py
│   ├── ingestion.py
│   ├── profiler.py
│   ├── cleaner.py
│   ├── validator.py
│   └── reporter.py
├── tests/
│   ├── test_cleaner.py
│   ├── test_validator.py
│   └── test_reporter.py
├── app.py
├── requirements.txt
├── README.md
├── .gitignore
└── LICENSE
```

The modular architecture separates the analytical engine from the frontend, making individual components easier to maintain and test.

## Testing

The test scripts use synthetic datasets with known data quality issues to check transformations, original-data preservation, quality metrics, integrity warnings, and report serialization.

From the project directory:

```bash
python tests/test_cleaner.py
python tests/test_validator.py
python tests/test_reporter.py
```

## Methodological Limitations

- Quality scores are custom, equally weighted indicators, not guarantees of data accuracy.
- Cleaning recommendations are heuristics and should be reviewed in the context of the dataset.
- Statistical outliers and duplicate rows may represent legitimate observations.
- Imputation and row removal can alter distributions and introduce bias; the validation module highlights selected changes for review.

## Author

**Ryan Lane**  
Behavioral and Social Data Science @ The University of Texas at Austin

CleanSource is an independent student project exploring data analytics, statistical programming, automation, and software development.

## License

This project is licensed under the [MIT License](LICENSE).
