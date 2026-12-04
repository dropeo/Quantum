# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2026-12-04

### Added
- Complete data pipeline with 20 quality rules
- Star schema warehouse (DuckDB)
- Three ML models:
  - Two-stage revenue forecasting (9.9% WAPE)
  - Customer segmentation (RFM + K-means)
  - Anomaly detection (Isolation Forest)
- Streamlit dashboard with 6 interactive views
- 72 comprehensive integration tests (80%+ coverage target)
- Architecture Decision Records (ADRs) for key choices
- Automated CI/CD with GitHub Actions
- Docker containerization for easy deployment
- Power BI export (Parquet + CSV)
- Code quality enforcement (Ruff)
- Pre-commit hooks for local development

### Documentation
- Comprehensive README with quick start
- Architecture documentation with data flow diagrams
- Contributing guidelines
- Changelog

### Technical Details
- Python 3.12
- DuckDB for analytical warehouse
- Pandas for data processing
- scikit-learn for ML models
- Streamlit for dashboard
- pytest for testing
- Ruff for code quality

## Planned

### v1.1.0
- [ ] Real-time data ingestion (Kafka)
- [ ] API layer for predictions (FastAPI)
- [ ] Advanced ML models (XGBoost, LSTM)
- [ ] Multi-tenant support

### v2.0.0
- [ ] Mobile app (Flutter)
- [ ] Integration with banking APIs
- [ ] Advanced visualization (custom React dashboard)
- [ ] Data governance and lineage tracking

---

## How to use this document

When adding a new feature, bug fix, or enhancement:

1. Add entry under appropriate heading (Added, Fixed, Changed, Deprecated, Removed, Security)
2. Include GitHub issue reference if applicable
3. Use clear, user-focused language (not technical jargon)
4. Update version number following Semantic Versioning

Example:
```
### Added
- New customer lifetime value (CLV) metric in segmentation (#42)
- Dashboard export to PDF feature (#45)

### Fixed
- Forecast model accuracy drift on seasonal products (#48)

### Changed
- Increased default forecast confidence interval to 90% (#50)
```
