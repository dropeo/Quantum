# Quantum Architecture

## Overview

Quantum is a data pipeline that transforms raw retail data into analytical insights.

```
┌─────────────────────────────────────────────────────────────┐
│                    RAW DATA (CSV Files)                      │
│  - sales.csv (550k lines)                                   │
│  - catalog.csv (catalog)                                    │
│  - customers.csv (15k records)                              │
│  - orders.csv (344k orders)                                 │
└───────────────────────┬─────────────────────────────────────┘
                        │
        ┌───────────────▼─────────────────┐
        │  PIPELINE ORCHESTRATION          │
        │  (src/quantum/pipeline.py)       │
        │  - Coordinate steps              │
        │  - Error handling                │
        │  - Logging                       │
        └───────┬───────────────────────────┘
                │
    ┌───────────┴────────────┬──────────────┬──────────────┐
    │                        │              │              │
    ▼                        ▼              ▼              ▼
┌─────────────┐    ┌──────────────┐  ┌──────────┐  ┌──────────┐
│   GENERATE  │    │    CLEAN     │  │WAREHOUSE │  │   EXPORT │
│  Test Data  │    │   & Validate │  │  Star    │  │  Parquet │
│             │    │              │  │  Schema  │  │  & CSV   │
└─────────────┘    └────────┬─────┘  └────┬─────┘  └──────┬───┘
                           │              │               │
                    ┌──────▼──────────────▼─────┐         │
                    │  DATA WAREHOUSE           │         │
                    │  (DuckDB)                 │         │
                    │  - 1 Fact (fct_sales)    │         │
                    │  - 5 Dimensions           │         │
                    │  - 3 ML Tables            │         │
                    └──────┬──────────┬─────────┘         │
                           │          │                   │
        ┌──────────────────┘          └───────────────────┼────────┐
        │                                                 │        │
        ▼                                                 ▼        ▼
    ┌─────────────────┐              ┌─────────────┐  ┌──────────────────┐
    │  ML MODELS      │              │   EXPORT    │  │  DASHBOARD       │
    │                 │              │   (Parquet) │  │  (Streamlit)     │
    │ - Forecasting   │              │   & CSV     │  │                  │
    │ - Segmentation  │              │             │  │ - Overview       │
    │ - Anomalies     │              │  for Power  │  │ - Customers      │
    │                 │              │  BI import  │  │ - Forecast       │
    └────────┬────────┘              └─────────────┘  │ - Anomalies      │
             │                                         │ - Quality        │
             └─────────────────────┬───────────────────┤ - File Upload    │
                                   │                   └──────────────────┘
                            ┌──────▼──────┐
                            │  RESULTS:   │
                            │             │
                            │  - ml_forecast
                            │  - ml_forecast_backtest
                            │  - ml_forecast_metrics
                            │  - ml_customer_segments
                            │  - ml_segment_profile
                            │  - ml_anomalies
                            └─────────────┘
```

---

## Directory Structure

```
quantum/
├── src/quantum/              # Core pipeline code
│   ├── __init__.py
│   ├── __main__.py           # Entry point: python -m quantum
│   ├── config.py             # Configuration (paths, models)
│   ├── pipeline.py           # Main orchestration
│   ├── generate.py           # Generate test data
│   ├── clean.py              # Data cleaning & validation
│   ├── quality.py            # Quality metrics & rules
│   ├── warehouse.py          # Star schema DDL & writes
│   ├── calendar.py           # Date dimension
│   ├── export.py             # Export to Parquet/CSV
│   │
│   └── ml/                   # Machine Learning models
│       ├── __init__.py
│       ├── forecast.py       # Time series forecasting
│       ├── segmentation.py   # Customer segmentation (K-Means)
│       └── anomalies.py      # Anomaly detection (Isolation Forest)
│
├── app/                      # Streamlit dashboard
│   ├── main.py               # App entry point
│   ├── common.py             # Shared utilities
│   │
│   └── views/                # Dashboard pages
│       ├── overview.py       # Sales overview & trends
│       ├── customers.py      # Segmentation & cohorts
│       ├── forecast.py       # ML forecast visualization
│       ├── anomalies.py      # Anomaly detection results
│       ├── quality.py        # Data quality metrics
│       └── upload.py         # File profiler
│
├── tests/                    # Test suite (72 tests)
│   ├── conftest.py           # pytest fixtures & setup
│   ├── test_pipeline.py      # Pipeline integration tests
│   ├── test_clean.py         # Data cleaning unit tests
│   ├── test_warehouse.py     # Star schema validation
│   ├── test_models.py        # ML model accuracy tests
│   ├── test_profiling.py     # File profiler tests
│   └── test_calendar.py      # Date dimension tests
│
├── docs/                     # Documentation
│   ├── ARCHITECTURE.md       # This file
│   ├── screenshots/          # Dashboard screenshots
│   │
│   └── adr/                  # Architecture Decision Records
│       ├── ADR-001-duckdb-choice.md
│       ├── ADR-002-streamlit-dashboard.md
│       └── ADR-003-data-quality-strategy.md
│
├── data/                     # Data directories (git-ignored)
│   ├── raw/                  # Input CSVs
│   ├── warehouse/            # DuckDB file
│   └── powerbi/              # Exported Parquet files
│
├── Dockerfile               # Docker image definition
├── docker-compose.yml       # Local dev environment
├── pyproject.toml           # Python project config
├── requirements.txt         # Production dependencies
├── requirements-dev.txt     # Development dependencies
├── .github/workflows/ci.yml # GitHub Actions CI/CD
└── README.md                # Main documentation
```

---

## Data Flow: Step by Step

### 1. Generate Test Data
```python
quantum generate
```
- Creates realistic retail data with intentional quality issues
- **Output:** `data/raw/` (4 CSV files)
- **Purpose:** Reproducible test environment

### 2. Data Cleaning & Validation
```python
quality.validate(input_df)
```
- Applies 20+ quality rules
- Logs all transformations
- Flags suspicious records
- **Output:** Cleaned DataFrame, quality report

### 3. Build Warehouse (Star Schema)
```python
warehouse.build()
```
- Creates `data/warehouse.duckdb` (DuckDB)
- Schema: 1 Fact + 5 Dimensions + 3 ML tables
- Optimized for OLAP queries
- **Tables:**
  - `fct_sales` (550k rows) - fact table
  - `dim_date` - date dimension
  - `dim_product` - product dimension
  - `dim_store` - store dimension
  - `dim_customer` - customer dimension
  - `dim_region` - geographic dimension

### 4. Run ML Models
- **Forecast:** Time series (Facebook Prophet) → `ml_forecast`
- **Segmentation:** K-Means clustering → `ml_customer_segments`
- **Anomalies:** Isolation Forest → `ml_anomalies`

### 5. Export Results
```python
export.to_powerbi()
```
- Exports star schema to Parquet (for Power BI)
- Also exports to CSV for Excel/Google Sheets
- **Output:** `data/powerbi/*.parquet`

### 6. Dashboard
```bash
streamlit run app/main.py
```
- Loads `data/warehouse.duckdb`
- Renders 6 interactive views
- Port: 8501

---

## Key Design Decisions

See [ADR](docs/adr/) for detailed rationale on:
1. **DuckDB** (vs PostgreSQL/SQLite) - `ADR-001`
2. **Streamlit** (vs Tableau/React) - `ADR-002`
3. **Quality Rules** (vs Great Expectations) - `ADR-003`

---

## Performance Characteristics

| Operation | Time | Notes |
|-----------|------|-------|
| Generate test data | 10s | Pandas, single process |
| Clean & validate | 5s | 20 quality rules |
| Build warehouse | 15s | Star schema normalization |
| Run ML models | 30s | Forecast + Segmentation + Anomalies |
| Export to Parquet | 5s | 6 tables × 1-10 columns each |
| **Total pipeline** | **~65s** | On first run; subsequent: ~40s |
| Dashboard load | <1s | Cached data, in-memory |
| Dashboard query | <100ms | DuckDB analytical queries |

---

## Scalability Limits

- **Rows:** Current 550k sales; works up to 10M rows
- **Columns:** 50+ columns per table supported
- **Concurrency:** Dashboard handles 10+ users
- **Refresh rate:** Monthly/Weekly updates (not real-time)

For higher scales:
- Migrate warehouse to PostgreSQL
- Use Airflow for scheduling
- Replace Streamlit with custom dashboard

---

## Testing Strategy

**72 Integration Tests** cover:
- ✅ Data pipeline completeness
- ✅ Star schema correctness
- ✅ ML model accuracy (backtest metrics)
- ✅ Quality rule application
- ✅ Export data integrity
- ✅ Dashboard initialization

**Run tests:**
```bash
pytest -v              # Verbose output
pytest --cov           # With coverage report
pytest -k test_model   # Specific tests
```

---

## Development Workflow

1. **Local:** `docker compose up` (self-contained environment)
2. **Code:** Edit `src/quantum/` or `app/`
3. **Test:** `pytest` before committing
4. **Quality:** `ruff check .` and `ruff format`
5. **Git:** Commit and push to trigger CI/CD
6. **CI:** GitHub Actions runs all tests + Docker build

---

## Deployment

**Docker:**
```bash
docker build -t quantum .
docker run -p 8501:8501 quantum
```

Runs complete pipeline + dashboard on port 8501.

**Production Considerations:**
- Mount `data/` as persistent volume
- Schedule pipeline with cron/Airflow
- Add authentication layer for dashboard
- Monitor quality metrics for data drift

---

## Future Enhancements

- [ ] Real-time data ingestion (Kafka)
- [ ] API layer for predictions
- [ ] Multi-tenancy (multiple stores)
- [ ] Advanced ML (XGBoost, LSTM)
- [ ] Data visualization library (custom React)
