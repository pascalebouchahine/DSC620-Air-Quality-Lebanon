# Air Quality and Weather in Lebanese Cities

## DSC620 — Data Engineering Final Project

**Student:** Pascale Bou Chahine  
**Student ID:** 201805933  
**University:** Lebanese American University  
**Instructor:** Dr. Ahmad Audi  
**Semester:** Fall 2026  
**Project type:** Individual project — Topic T2

## 1. Project Overview

This project implements an end-to-end data engineering pipeline that integrates hourly air-quality and meteorological data with geographical information for four Lebanese cities: Beirut, Tripoli, Sidon, and Zahle.

The pipeline extracts data from three external sources, preserves raw responses, validates and transforms records, integrates datasets, loads a dimensional SQLite warehouse, and presents analytical results through an interactive Plotly Dash dashboard.

### Research Question

Which of Beirut, Tripoli, Sidon, and Zahle has the highest monthly mean PM2.5 concentration in 2025, and how is hourly PM2.5 associated with wind speed and precipitation?

### Intended Users

- Environmental researchers
- Municipal authorities
- Public-health analysts
- Environmental policymakers
- Students and members of the public interested in air quality

## 2. Data Sources

| Source | Type | Purpose |
|---|---|---|
| Open-Meteo Air Quality API | REST API / JSON | Hourly air-quality estimates |
| Open-Meteo Historical Weather API | REST API / JSON | Hourly meteorological estimates |
| GeoNames Lebanon | ZIP / tab-delimited file | City identifiers and geographical attributes |

Source documentation:

- https://open-meteo.com/en/docs/air-quality-api
- https://open-meteo.com/en/docs/historical-weather-api
- https://download.geonames.org/export/dump/LB.zip

Open-Meteo data are used for noncommercial academic analysis with attribution. GeoNames data are attributed under CC BY 4.0. Users should review the current provider terms before running the pipeline.

No API keys are required.

Open-Meteo values represent model-based estimates rather than direct monitoring-station observations.

## 3. Pipeline Architecture

```mermaid
flowchart TD
    A[Air Quality API] --> D[Raw Data and Manifest]
    B[Historical Weather API] --> D
    C[GeoNames File] --> D
    D --> E[Source-Specific Staging]
    E --> F[Data Quality Validation]
    F --> G[Quarantine]
    F --> H[Data Integration]
    H --> I[Business Rules and Time-Zone Conversion]
    I --> J[SQLite Star Schema]
    J --> K[Statistical Analysis]
    J --> L[Interactive Dash Dashboard]
```

The pipeline separates extraction, transformation, quality validation, loading, and visualization into modular components.

Raw responses are preserved without modification. Manifest files and SHA-256 checksums support traceability and reproducibility.

## 4. Repository Structure

```text
T2_final/
├── src/
│   ├── extract/
│   ├── transform/
│   ├── quality/
│   ├── load/
│   └── config.py
├── dashboard/
│   └── app.py
├── tests/
│   └── test_pipeline.py
├── docs/
│   ├── evidence/
│   └── results/
├── data/                  # Generated locally
├── run_pipeline.py
├── verify_warehouse.py
├── analyze_results.py
├── requirements.txt
└── README.md
```

## 5. Installation and Execution

### Prerequisites

- Python 3.13
- Internet connection for live extraction
- Git for cloning the repository
- Windows PowerShell or a compatible terminal

### Windows Setup

Open the repository folder in VS Code and execute:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
```

### Run the Complete Pipeline

```powershell
.\.venv\Scripts\python.exe run_pipeline.py
```

This command performs extraction, staging, validation, integration, warehouse loading, and replay-based idempotence verification.

### Run Automated Tests

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

### Verify the Warehouse

```powershell
.\.venv\Scripts\python.exe verify_warehouse.py
```

### Generate Analytical Results

```powershell
.\.venv\Scripts\python.exe analyze_results.py
```

The analytical CSV files are saved in `docs/results/`.

### Launch the Dashboard

```powershell
.\.venv\Scripts\python.exe -m dashboard.app
```

Open the following address in a web browser:

http://127.0.0.1:8050/

Press Ctrl+C in the terminal to stop the dashboard.

### Linux and macOS Setup

```bash
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip check
python -m pytest -q
python run_pipeline.py
python verify_warehouse.py
python analyze_results.py
python -m dashboard.app
```

## 6. Data Transformation and Quality

The pipeline implements source-specific staging, data-type conversion, duplicate detection, missing-value validation, numerical range checks, geographical validation, source integration, and quarantine handling.

Business rules include:

- Conversion from UTC to Asia/Beirut local time.
- Retention of UTC timestamps as unique temporal keys.
- Restriction to the requested local calendar year.
- Classification of wet hours using precipitation greater than zero.
- Conversion of zero GeoNames population values to NULL.
- Selection of populated geographical features for city identification.

The extraction includes December 2024 as a boundary buffer to ensure complete local-year coverage for 2025.

### Full-Year Execution Results

| Metric | Records |
|---|---:|
| Air-quality records extracted | 38,016 |
| Weather records extracted | 38,016 |
| GeoNames records extracted | 24,746 |
| Matched hourly records | 38,016 |
| Unmatched hourly records | 0 |
| Intentional calendar-boundary exclusions | 2,976 |
| Final fact records | 35,040 |
| Quarantined records | 0 |

The calendar-boundary exclusions are intentional and are not data-quality failures.

## 7. Dimensional Data Warehouse

The SQLite warehouse follows a star-schema design.

- `dim_city`: geographical identifiers and city attributes.
- `dim_datetime`: UTC timestamps and local calendar attributes.
- `fact_city_hour`: hourly air-quality and weather measurements.
- Source-specific staging tables and a quarantine table support traceability.

The fact-table grain is one city per UTC hour.

The composite fact key consists of the city identifier and UTC hour.

### Warehouse Verification

| Metric | Result |
|---|---:|
| City dimension records | 4 |
| Datetime dimension records | 8,760 |
| Fact table records | 35,040 |
| Records per city | 8,760 |
| Duplicate fact keys | 0 |
| Foreign key violations | 0 |
| Quarantined records | 0 |
| SQLite integrity check | OK |

UTC keys prevent ambiguity during repeated local clock hours associated with daylight-saving transitions.

## 8. Analytical Results

### Annual Mean PM2.5

| City | Mean PM2.5 (µg/m³) |
|---|---:|
| Zahle | 23.94 |
| Beirut | 21.63 |
| Tripoli | 18.08 |
| Sidon | 15.97 |

Zahle recorded the highest annual mean PM2.5 concentration and ranked highest in nine of the twelve months.

Beirut ranked highest in January, March, and November.

### Weather Associations

Hourly PM2.5 exhibited negative Pearson and Spearman correlations with wind speed and precipitation across all four cities.

Mean PM2.5 concentrations were lower during wet hours than dry hours in every city.

These findings describe statistical associations and do not establish causality.

## 9. Interactive Dashboard

The Plotly Dash dashboard includes:

- Interactive city selection.
- Dynamic key performance indicators.
- Monthly PM2.5 trends.
- Annual city comparisons.
- Wind-speed category analysis.
- Wet-versus-dry precipitation analysis.
- Pearson and Spearman correlations.
- Monthly city rankings.
- Sample-size information supporting responsible interpretation.

Dashboard screenshots are available in `docs/evidence/`.

Numerical results are available in `docs/results/`.

## 10. Reliability and Reproducibility

The pipeline implements:

- HTTP timeout and retry handling.
- Raw-data preservation.
- SHA-256 checksum verification.
- Execution logging.
- Source-specific data-quality checks.
- Quarantine handling.
- Warehouse integrity verification.
- Automated pytest tests.
- Replay-based idempotence verification.

### Replay an Existing Raw Snapshot

Use the raw snapshot path printed during the original pipeline execution.

```powershell
.\.venv\Scripts\python.exe run_pipeline.py --replay "PATH_TO_RAW_SNAPSHOT"
```

Replaying the same snapshot produces identical warehouse table fingerprints.

Live extraction may produce different values if external providers revise historical estimates.

### Optional Small Live Run

```powershell
.\.venv\Scripts\python.exe run_pipeline.py --months 2025-01
```

Warning: the small live run replaces the current warehouse with a smaller dataset. Use a separate working copy for demonstrations or replay the full-year snapshot afterward.

### Automated Testing

The test suite covers:

1. Quarantine behavior.
2. Daylight-saving-time handling.
3. End-to-end pipeline execution.

Latest local verification: 3 tests passed.

Synthetic test fixtures are used for software validation and are not environmental research observations.

### Continuous Integration (GitHub Actions)

The repository includes a continuous integration workflow located at `.github/workflows/ci.yml`.

The workflow is configured to execute automatically on every push and pull request. It can also be triggered manually.

The CI workflow performs:

- Python 3.13 environment setup.
- Installation of pinned dependencies.
- Dependency compatibility verification.
- Python syntax validation.
- Execution of all automated pytest tests.
- A small end-to-end pipeline execution using controlled raw-data fixtures.
- Verification of warehouse loading and idempotence.
- Upload of machine-readable test results as a GitHub Actions artifact.

The fixture-based execution avoids unnecessary external API requests and provides a deterministic validation environment.

This continuous integration workflow is implemented as an additional engineering extension to improve reliability, portability, and reproducibility.

## 11. Limitations and Future Work

- Air-quality and weather values are model-based estimates.
- Only four Lebanese cities are included.
- The analytical period covers one calendar year.
- Correlation does not establish causation.
- Seasonal effects and other confounding variables may influence associations.
- Some wind-speed categories contain relatively few observations.
- External providers may revise historical estimates.

Future work could include additional cities, multi-year comparisons, monitoring-station validation, lagged weather analysis, incremental extraction, and scheduled pipeline execution.

## 12. Contributions and AI Disclosure

This is an individual academic project.

Generative AI (ChatGPT) assisted with pipeline design, dashboard development, automated testing, and documentation.

I executed the pipeline locally, investigated execution errors, implemented revisions, verified warehouse integrity, ran automated tests, reviewed analytical outputs, and validated dashboard functionality.

## 13. Acknowledgments

- Open-Meteo and its underlying data providers.
- GeoNames geographical database.
- Python, pandas, SciPy, SQLite, Plotly, Dash, and pytest.
- Lebanese American University — DSC620 Data Engineering.