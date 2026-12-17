# CleanSource

![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?logo=sqlite)
![Pandas](https://img.shields.io/badge/Pandas-150458?logo=pandas)
![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?logo=streamlit&logoColor=white)
![Status](https://img.shields.io/badge/Status-MVP%20Complete-359D8D)
![License](https://img.shields.io/badge/License-MIT-green)

**Spend less time cleaning data and more time analyzing it.**

CleanSource helps you identify data quality issues, explore statistical characteristics, and prepare structured datasets for analysis. Instead of writing repetitive cleaning scripts, upload a dataset, review suggested transformations, and compare the results through an interactive web application.

CleanSource preserves your original dataset and gives you control over potentially destructive operations. It uses transparent, rule-based recommendations and runs locally without paid APIs.

## Who is CleanSource for?

CleanSource serves data analysts, researchers, students, and other professionals who work with structured data across business, finance, economics, and the social sciences. Use it to prepare a new dataset for exploratory analysis, identify common data quality issues, or document the transformations applied before beginning a larger analytical project.

## Key features

- **Import datasets:** CSV, Excel (.xlsx), JSON, and SQLite (.db, .sqlite, .sqlite3).
- **Explore data:** Preview records, identify variable types, calculate descriptive statistics, and visualize distributions, missing values, and correlations.
- **Identify quality issues:** Detect missing values, duplicate records, constant variables, and potential outliers.
- **Clean with control:** Standardize column names, trim whitespace, convert numerical types, resolve missing values, and optionally remove duplicate records or constant columns.
- **Validate transformations:** Compare quality metrics and descriptive statistics before and after cleaning, and review integrity warnings.
- **Export results:** Download cleaned CSV datasets and analytical reports in Markdown or JSON, including summaries and cleaning logs.

## Getting started

### Prerequisites

- Python 3 and pip.
- Git (optional if downloading the repository as a ZIP).
- A web browser.

No account, API key, or paid subscription is required to run the application locally.

### Install CleanSource

1. Clone this repository using the URL under GitHub's **Code** menu, or select **Download ZIP** and extract it.
2. Open a terminal in the project directory.
3. Install the required libraries:

```bash
python -m pip install -r requirements.txt
```

### Configure and run CleanSource

CleanSource includes a default Streamlit configuration; no additional configuration is required for normal use. To customize the theme, edit `.streamlit/config.toml`.

Start the application from the project directory:

```bash
python -m streamlit run app.py
```

On Windows, substitute `py` for `python` in these commands if needed.

Open the local URL shown in the terminal (typically http://localhost:8501). Press Ctrl+C in the terminal to stop the application.

## How to use CleanSource

| Stage | What to do |
|---|---|
| **1. Import** | Upload a supported file. For SQLite databases, select the table you want to analyze. |
| **2. Profile** | Review the dataset preview, descriptive statistics, visualizations, and cleaning recommendations. |
| **3. Clean & validate** | Select the transformations to apply, run the cleaning program, and review the resulting quality metrics and integrity warnings. Download the cleaned dataset or analytical report. |

Review recommendations before applying transformations, especially when removing records or filling missing values.

## Statistical methodology

| Method | Purpose |
|---|---|
| Descriptive statistics | Summarize central tendency, variability, cardinality, skewness, and kurtosis. |
| Mean, median, and mode imputation | Resolve selected missing values using an appropriate summary statistic. |
| Interquartile range (IQR) and Z-score | Identify potential outliers and optionally flag, cap, or remove them. |
| Pearson and Spearman correlations | Explore linear and monotonic relationships between numerical variables. |
| Composite quality score | Compare completeness, uniqueness, and applicable string-formatting consistency. |

CleanSource uses a modular analytical pipeline to separate ingestion, profiling, cleaning, validation, and reporting from the user interface.

### Limitations

- Automated recommendations cannot determine whether an observation is genuinely incorrect without domain knowledge.
- Imputation, duplicate removal, and outlier treatment can introduce bias or alter distributions.
- The composite quality score is a custom indicator, not a guarantee of data accuracy. Statistical comparisons are descriptive rather than formal significance tests.

## Technology stack

| Technology | Application |
|---|---|
| Python, Pandas, NumPy | Data manipulation and analytical automation |
| SciPy | Statistical tooling |
| SQLite / SQL | Database ingestion and querying |
| Plotly | Interactive statistical visualizations |
| Streamlit, HTML, CSS | Web interface and custom styling |
| OpenPyXL | Excel file ingestion |
| Git & GitHub | Version control and documentation |

## Testing

Run the included synthetic-data test scripts from the project directory to check cleaning behavior, validation metrics, and report generation.

```bash
python tests/test_cleaner.py
python tests/test_validator.py
python tests/test_reporter.py
```

## Troubleshooting

| Issue | Solution |
|---|---|
| Python or Streamlit command not found | Verify Python is installed. On Windows, use `py -m streamlit run app.py`. |
| Missing Python library | Install dependencies using the same Python interpreter you use to launch CleanSource. |
| `No module named 'src'` | Run the app from the repository root and confirm the lowercase `src` folder is alongside `app.py`. |
| Dataset fails to load | Verify the file is supported, readable, and nonempty. For SQLite, select a table containing records. |
| Browser does not open | Open the local URL printed in the terminal manually. |

## Contributing and support

Open a GitHub issue to report a bug, request a feature, or ask a question. Include the file format, steps to reproduce the issue, and any relevant error messages. Use synthetic or anonymized data rather than sharing private datasets.

To contribute a change, fork the repository, create a feature branch, test your changes, and submit a pull request describing what you improved.

## Author

**Ryan Lane**  
Behavioral and Social Data Science @ The University of Texas at Austin

CleanSource is an independent student project exploring data analytics, statistical programming, and automation.

## License

CleanSource is open source under the [MIT License](LICENSE).
