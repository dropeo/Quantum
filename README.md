<p align="center">
  <img src="app/logo.svg" height="40" alt="Quantum" />
</p>

<h1 align="center">Quantum</h1>

<p align="center">
  <strong>Turns 344k retail orders into a Power BI-ready warehouse, with sales forecasting, customer segmentation and anomaly alerts.</strong>
</p>

<p align="center">
  🌐 <a href="https://quantum-system-alpha.vercel.app"><strong>Live demo · quantum-system-alpha.vercel.app</strong></a>
</p>

<p align="center">
  <a href="https://github.com/dropeo/Quantum/actions/workflows/ci.yml">
    <img alt="CI Status" src="https://github.com/dropeo/Quantum/actions/workflows/ci.yml/badge.svg">
  </a>
  <a href="https://codecov.io/gh/dropeo/Quantum">
    <img alt="Code Coverage" src="https://img.shields.io/codecov/c/gh/dropeo/Quantum?style=flat&logo=codecov">
  </a>
  <a href="https://github.com/dropeo/Quantum/blob/main/LICENSE">
    <img alt="License" src="https://img.shields.io/github/license/dropeo/Quantum">
  </a>
  <a href="#">
    <img alt="Python 3.12+" src="https://img.shields.io/badge/python-3.12%2B-blue">
  </a>
  <a href="#">
    <img alt="Code Style: Ruff" src="https://img.shields.io/badge/code%20style-ruff-000000.svg">
  </a>
</p>

<p align="center">
  <strong>Python</strong> · <strong>DuckDB</strong> · <strong>Pandas</strong> · <strong>scikit-learn</strong> · <strong>Streamlit</strong> · <strong>Power BI</strong> · <strong>Docker</strong>
</p>

<p align="center">
  <img src="docs/screenshots/overview.png" alt="Quantum Dashboard Overview" width="900" />
</p>

---

## ✨ What It Does

Quantum transforms raw retail data into actionable insights through a complete data pipeline:

- **Data Pipeline:** Ingests and cleans CSV exports with 20+ quality rules
- **ML Models:** Forecasts revenue, segments customers, detects anomalies  
- **Analytics Dashboard:** 6 interactive Streamlit views with filters and drill-downs
- **Star Schema Warehouse:** DuckDB-based analytical model, Power BI compatible
- **Quality Assurance:** 72 deterministic integration tests verify accuracy

**Project Scale:**
- 344k orders, 550k sales lines, 15k customers
- 7 store locations (6 physical + 1 online)
- Complete test data with intentional quality issues for validation
- **Forecast Accuracy:** 9.9% WAPE (vs 15.7% baseline)

---

## 📋 Table of Contents

- [Quick Start](#quick-start)
- [Dashboard](#dashboard)
- [Architecture](#architecture)
- [Tech Stack](#tech-stack)
- [Data Processing](#data-processing)
- [ML Models](#ml-models)
- [Development](#development)
- [Contributing](#contributing)

---

## 🌐 Live Demo

📊 **[quantum-system-alpha.vercel.app](https://quantum-system-alpha.vercel.app)** — Runs 100% in the browser: import your own sales CSV (or generate 12 months of sample data) and see KPIs, retention, a forecast with a 95% interval, z-score anomalies and data quality.

**Safe import:** every file is checked (extension, type, up to 5 MB, UTF-8, no binary), scanned cell by cell (formula injection, SQL, scripts/HTML, control characters) and previewed before it is accepted. Suspicious rows are quarantined and nothing is sent to a server.

**How the web numbers are calculated:** KPIs compare the last 30 days with the previous 30; active customers bought in the last 90 days; retention = customers from the previous quarter who came back; forecast = linear regression over complete months with a 95% interval (±1.96σ of the residuals); anomalies = days in the last 90 with daily revenue |z-score| > 2.5.

---

## 🚀 Quick Start

### Docker (Recommended)

```bash
git clone https://github.com/dropeo/Quantum.git
cd Quantum
docker compose up --build
```

Dashboard: **http://localhost:8501** (customize port: `PORT=8600 docker compose up`)

### Python

```bash
# Setup
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt

# Run Pipeline
python -m quantum

# View Dashboard
streamlit run app/main.py
```

**First run:** Pipeline generates test data and builds warehouse (~1 min). Subsequent runs: ~40 sec.

---

## 📊 Dashboard

6 Interactive Views:

**Overview** – Revenue, margin, orders, average ticket, customer count. YoY variance, monthly trends, revenue by category/store, heatmap of sales by weekday × month. Filterable by date, store, category.

**Customers** – RFM segmentation (Champions, Loyal, Occasional, Inactive). Segment composition by count and revenue. Cohort retention: how many first-time buyers return in subsequent months.

**Forecast** – 90-day daily revenue prediction with 80% confidence interval. Model accuracy vs 2 naive baselines.

**Anomalies** – Store-day combinations with unusual sales (high/low). Expected vs actual values highlighted.

**Data Quality** – Audit trail of all 20 cleaning rules applied. Rows affected by each rule.

**File Profiler** – Upload any CSV, get instant profiling: detected type, missing %, distinct values, min/max, distribution.

<table>
  <tr>
    <td><img src="docs/screenshots/customers.png" alt="Customers" width="400" /></td>
    <td><img src="docs/screenshots/forecast.png" alt="Forecast" width="400" /></td>
  </tr>
  <tr>
    <td><img src="docs/screenshots/anomalies.png" alt="Anomalies" width="400" /></td>
    <td><img src="docs/screenshots/quality.png" alt="Quality" width="400" /></td>
  </tr>
</table>

---

## 🏗️ Architecture

**Data Pipeline Flow:**

```
Raw Data (CSV)
    ↓ [python -m quantum]
Validate & Clean (20 rules) [pandas]
    ↓
Warehouse (Star Schema) [DuckDB]
    ├── dim_date, dim_store, dim_product, dim_customer
    └── fct_sales (550k rows)
    ↓
ML Models [scikit-learn]
    ├── Revenue Forecast (2-stage model)
    ├── Customer Segmentation (K-means RFM)
    └── Anomaly Detection (Isolation Forest)
    ↓
Export [Parquet + CSV]
    ↓
Dashboard [Streamlit 6 views]
```

**Documentation:**
- [Architecture Details](docs/ARCHITECTURE.md) – System design, data flow, performance, scaling
- [ADR-001](docs/adr/ADR-001-duckdb-choice.md) – DuckDB choice (vs PostgreSQL/SQLite)
- [ADR-002](docs/adr/ADR-002-streamlit-dashboard.md) – Streamlit dashboard (vs Tableau/React)
- [ADR-003](docs/adr/ADR-003-data-quality-strategy.md) – Data quality rules (vs Great Expectations)

---

## 🧹 Data Cleaning

20 Data Quality Rules – Each tested: generator injects defects, tests verify exact detection & fix.

| Issue | Solution | Impact |
|-------|----------|--------|
| Duplicate orders | Remove | 2.3% of rows |
| Multiple date formats | Parse to ISO | 15% of dates |
| Store name variations | Normalize (e.g., "LISBOA CHIADO" ← "lisboa - chiado") | 1% of stores |
| Missing prices | Calculate from list price + discount | 0.5% of items |
| Invalid quantities | Remove | 0.3% of items |
| Nonexistent customers | Treat as anonymous | 0.1% of sales |
| Bad dates/names | Correct or null | 0.2% of records |

Dashboard shows: % records with issues, % automatically fixed, % flagged for review.

---

## 🤖 ML Models

### Revenue Forecast (Two-Stage)

**Stage 1:** Linear trend (logarithmic scale) captures growth
**Stage 2:** Gradient boosting on residuals captures seasonality, weekly patterns, holidays

**Features:** Calendar variables, Portuguese holidays (including moveable: Easter, Carnival, etc)

**Accuracy:**
| Method | WAPE (%) |
|--------|----------|
| **Quantum Model** | **9.9%** |
| Same day, 52 weeks ago | 15.7% |
| Average of last 4 weeks | 16.1% |

**Output:** Daily forecast + 80% confidence interval (derived from 90-day backtest period)

### Customer Segmentation (RFM + K-Means)

Recency, Frequency, Monetary (log-transformed, normalized) → 4 clusters

Naming by profile (not algorithm output): **Champions** (high all), **Loyal** (high RFM), **Occasional** (low frequency), **Inactive** (no recent purchases)

**Result:** 22% of customers = 66% of revenue (Pareto principle)

### Anomaly Detection (Isolation Forest)

Statistical detection of unusual store-days. Each day compared to median of same weekday (prior 6 weeks). Flagged when outside expected range.

---

## 💻 Tech Stack

| Layer | Technology |
|-------|------------|
| **Data Processing** | Python 3.12, Pandas, NumPy |
| **Warehouse** | DuckDB (file-based OLAP), SQL |
| **ML/AI** | scikit-learn (forecast: 2-stage, segmentation: k-means, anomalies: IF) |
| **Dashboard** | Streamlit 1.68, Plotly |
| **Testing** | pytest, pytest-cov (72 tests) |
| **Code Quality** | Ruff (linting + formatting) |
| **CI/CD** | GitHub Actions (lint, test, docker) |
| **Containerization** | Docker, docker-compose |
| **Export** | Parquet, CSV (Power BI compatible) |

---

## 👨‍💻 Development

### Setup

```bash
pip install -r requirements-dev.txt

# Format code
ruff format .

# Lint
ruff check . --fix

# Run tests (72 tests)
pytest -v
pytest --cov=src/quantum --cov-report=html

# Install git hooks
pre-commit install
```

### Project Layout

```
quantum/
├── src/quantum/
│   ├── pipeline.py       # Orchestration
│   ├── clean.py          # 20 quality rules
│   ├── warehouse.py      # DuckDB operations
│   ├── generate.py       # Test data generation
│   ├── export.py         # Parquet/CSV export
│   └── ml/
│       ├── forecast.py   # 2-stage revenue model
│       ├── segmentation.py  # RFM k-means
│       └── anomalies.py  # Isolation forest
├── app/
│   ├── main.py           # Streamlit router
│   └── views/            # 6 dashboard pages
├── tests/                # 72 integration tests
├── docs/                 # Architecture, ADRs, screenshots
├── sql/                  # Star schema (DuckDB)
└── docker-compose.yml    # Local environment
```

### Common Tasks

```bash
# Generate test data
python -m quantum generate

# Run complete pipeline
python -m quantum

# View dashboard
streamlit run app/main.py

# Docker
docker compose up --build
PORT=8600 docker compose up  # Custom port
```

---

## 🤝 Contributing

[CONTRIBUTING.md](CONTRIBUTING.md) includes:
- Development workflow
- Code style guide  
- Commit conventions
- Testing requirements
- Pull request process

---

## 🧪 Testing

**72 Integration Tests** cover:
- ✅ Data pipeline completeness (all stages run)
- ✅ Star schema correctness (referential integrity)
- ✅ ML model accuracy (backtest metrics)
- ✅ Quality rules (injected defects are found/fixed)
- ✅ Export integrity (Parquet/CSV have expected rows)
- ✅ Dashboard initialization (pages render without error)

```bash
pytest                                           # Run all
pytest --cov=src/quantum --cov-report=html     # With coverage
pytest tests/test_models.py -v                 # Specific module
pytest -k test_forecast_accuracy -v            # Specific test
```

---

## 📜 License

MIT License – See [LICENSE](LICENSE)

---

## 🇵🇹 Português

O Quantum pega nos ficheiros que os sistemas de uma cadeia de lojas exportam (vendas das lojas físicas e da loja online, catálogo, ficha de clientes) e transforma-os num modelo analítico em que se pode confiar. Em cima desse modelo corre três análises: previsão da receita para os próximos 90 dias, segmentação de clientes e deteção de dias anómalos por loja. Os resultados ficam num dashboard e num modelo em estrela pronto a abrir no Power BI.

Os dados são de uma cadeia fictícia, com seis lojas em Portugal e uma loja online, entre janeiro de 2023 e novembro de 2026: 344 mil encomendas, 550 mil linhas de venda e 15 mil clientes. Gerei-os eu, de propósito com os defeitos que aparecem em exportações reais, para que a limpeza tivesse trabalho a sério e para saber de antemão o que os modelos deviam encontrar. Isso permite que os testes verifiquem se os resultados estão certos, e não só se o código corre.

---

## 👤 Author

**João Pedro de Oliveira** · Full-Stack Developer · Porto, Portugal
[Portfolio](https://dropedev.vercel.app) · [LinkedIn](https://www.linkedin.com/in/dropedev)
