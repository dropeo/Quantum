# ADR-001: Use DuckDB for Analytical Data Warehouse

## Status
Accepted

## Context
Quantum needed an analytical database to serve:
- Large datasets (550k+ sales records, 15k customers)
- Complex SQL queries (star schema with 20+ tables)
- Fast aggregations for dashboards and ML models
- Local development and CI/CD without external services

Options considered:
- PostgreSQL: Traditional, proven, requires server
- SQLite: Too limited for star schema, poor performance on 100k+ rows
- DuckDB: OLAP-optimized, file-based, in-process, modern SQL

## Decision
Use DuckDB as the primary analytical data warehouse.

## Rationale
1. **Performance:** DuckDB is 10-100x faster than SQLite and PostgreSQL for analytical queries on this scale
2. **Simplicity:** File-based database eliminates server setup in dev/CI
3. **SQL Standard:** Full SQL support, minimal query rewriting vs alternatives
4. **Integrations:** Native Pandas, Arrow, and Parquet support
5. **Cost:** Zero operational overhead (no cloud database bill)
6. **Modern:** Active development, newer than SQLite, better optimizer

## Consequences
- **Positive:**
  - Very fast analytical queries
  - Single-file database easy to version control and backup
  - No external dependencies or infrastructure
  - Great for ML feature engineering (native statistics)
  
- **Negative:**
  - Less mature than PostgreSQL (but very stable)
  - Limited OLTP operations (not relevant for this use case)
  - Smaller ecosystem than PostgreSQL

## Implementation
- Warehouse file: `warehouse.duckdb`
- Star schema: 1 fact table (fct_sales) + 5 dimension tables
- Migrations: SQL scripts in `src/quantum/sql/`
- Testing: Integration tests verify schema and data integrity
