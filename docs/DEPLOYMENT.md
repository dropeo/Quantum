# Deployment Guide

## Local Development

### Python Setup

```bash
# Clone
git clone https://github.com/dropeo/Quantum.git
cd Quantum

# Virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install
pip install -r requirements-dev.txt

# Run pipeline
python -m quantum

# View dashboard
streamlit run app/main.py --logger.level=info
```

**URLs:**
- Dashboard: http://localhost:8501
- Data warehouse: `data/warehouse.duckdb` (readable in DuckSQL)

### Docker Setup (Recommended)

```bash
git clone https://github.com/dropeo/Quantum.git
cd Quantum

# Build and run
docker compose up --build

# Custom port
PORT=8600 docker compose up

# View logs
docker compose logs -f web

# Stop
docker compose down

# Remove volumes (reset data)
docker compose down -v
```

**URLs:**
- Dashboard: http://localhost:8501 (or your custom PORT)

---

## Environment Variables

Create `.env` file (optional, defaults provided):

```env
# Pipeline configuration
QUANTUM_DATA_DIR=./data

# Dashboard
STREAMLIT_LOGGER_LEVEL=info
STREAMLIT_CLIENT_SHOW_ERROR_DETAILS=true

# Docker
PORT=8501
```

---

## Production Deployment

### Docker Image

**Build:**
```bash
docker build -t quantum:latest .
docker tag quantum:latest quantum:1.0.0
docker push quantum:1.0.0  # Push to registry if needed
```

**Run:**
```bash
docker run \
  -p 8501:8501 \
  -v quantum_data:/app/data \
  -e STREAMLIT_LOGGER_LEVEL=warning \
  quantum:1.0.0
```

### Kubernetes

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: quantum-dashboard
spec:
  replicas: 1
  selector:
    matchLabels:
      app: quantum
  template:
    metadata:
      labels:
        app: quantum
    spec:
      containers:
      - name: dashboard
        image: quantum:1.0.0
        ports:
        - containerPort: 8501
        volumeMounts:
        - name: data
          mountPath: /app/data
      volumes:
      - name: data
        persistentVolumeClaim:
          claimName: quantum-data
---
apiVersion: v1
kind: Service
metadata:
  name: quantum-dashboard
spec:
  selector:
    app: quantum
  ports:
  - port: 80
    targetPort: 8501
  type: LoadBalancer
```

### Scheduled Pipeline Runs

**Using cron:**
```bash
# Run pipeline daily at 2 AM
0 2 * * * cd /app/quantum && python -m quantum >> /var/log/quantum.log 2>&1
```

**Using Airflow:**
```python
from airflow import DAG
from airflow.operators.docker_operator import DockerOperator

dag = DAG('quantum_pipeline', schedule_interval='0 2 * * *')

task = DockerOperator(
    task_id='run_pipeline',
    image='quantum:latest',
    command='python -m quantum',
    dag=dag
)
```

**Using GitHub Actions:**
```yaml
name: Pipeline Run
on:
  schedule:
    - cron: '0 2 * * *'  # Daily at 2 AM UTC

jobs:
  run:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: docker/build-push-action@v5
        with:
          context: .
          push: false
          load: true
          tags: quantum:latest
      - run: docker run -v ${{ github.workspace }}/data:/app/data quantum:latest
      - uses: actions/upload-artifact@v4
        with:
          name: warehouse
          path: data/warehouse.duckdb
```

---

## Persistence & Data

### Data Directory Structure

```
data/
├── raw/                 # Input CSVs
│   ├── orders.csv
│   ├── order_items.csv
│   ├── customers.json
│   ├── products.csv
│   └── stores.csv
├── warehouse/           # DuckDB file (atomic, versioned)
│   └── warehouse.duckdb
└── powerbi/             # Exported for Power BI
    ├── dim_date.parquet
    ├── dim_store.parquet
    ├── dim_product.parquet
    ├── dim_customer.parquet
    └── fct_sales.parquet
```

### Backup Strategy

```bash
# Backup warehouse
cp data/warehouse.duckdb data/backups/warehouse_$(date +%Y%m%d_%H%M%S).duckdb

# Backup to cloud (AWS S3)
aws s3 sync data/backups/ s3://my-bucket/quantum-backups/

# Restore from backup
cp data/backups/warehouse_20261201_020000.duckdb data/warehouse.duckdb
```

### Versioning Warehouse

```bash
# After successful pipeline run
git add data/warehouse.duckdb
git commit -m "data: Warehouse update $(date +%Y-%m-%d)"
git tag warehouse-$(date +%Y%m%d)
```

---

## Monitoring

### Health Checks

```bash
# Dashboard health
curl http://localhost:8501/_stcore/health

# Pipeline test
docker exec quantum python -m pytest tests/test_pipeline.py -v

# Database check
docker exec quantum python -c "
import duckdb
db = duckdb.connect('data/warehouse.duckdb', read_only=True)
print(db.execute('SELECT COUNT(*) FROM fct_sales').fetchone())
"
```

### Logging

```bash
# Docker logs
docker compose logs web
docker compose logs web --tail 100 -f

# File logging
python -m quantum > logs/pipeline_$(date +%Y%m%d_%H%M%S).log 2>&1

# Structured logging
python -c "
import logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/quantum.log'),
        logging.StreamHandler()
    ]
)
"
```

### Performance Monitoring

```bash
# Pipeline timing
time python -m quantum

# Dashboard response time
curl -w '@curl-format.txt' -o /dev/null -s http://localhost:8501

# Resource usage
docker stats quantum_web_1
```

---

## Troubleshooting

### Dashboard won't start

```bash
# Check port availability
lsof -i :8501  # Linux/Mac
netstat -ano | findstr :8501  # Windows

# Use different port
PORT=8600 docker compose up

# View detailed logs
docker compose logs web --tail 50
```

### Pipeline fails

```bash
# Run with verbose logging
python -m quantum --debug

# Check data files exist
ls -la data/raw/

# Verify DuckDB integrity
duckdb data/warehouse.duckdb "SELECT count(*) FROM information_schema.tables"

# Run specific test
pytest tests/test_pipeline.py::test_pipeline_writes_warehouse_and_exports -v
```

### Out of memory

```bash
# Increase Docker memory
docker compose down
docker update --memory=4g quantum_web_1
docker compose up

# Or in docker-compose.yml
services:
  web:
    mem_limit: 4g
```

### Slow dashboard

```bash
# Check if data is cached
streamlit run app/main.py --logger.level=debug

# Optimize DuckDB queries
# See: docs/ARCHITECTURE.md#performance-characteristics

# Profile pipeline
python -m cProfile -s cumtime -m quantum > profiling.txt
```

---

## Scaling Considerations

| Scenario | Recommendation |
|----------|-----------------|
| **10x more data** (5M sales) | Migrate warehouse to PostgreSQL |
| **Real-time updates** | Add Kafka for event streaming |
| **Multiple dashboards** | Use Streamlit Cloud or custom deployment |
| **Advanced ML** | Upgrade to Kubernetes + Kubeflow |

See [docs/ARCHITECTURE.md#scalability-limits](ARCHITECTURE.md#scalability-limits) for details.

---

## Support

- **Issues:** GitHub Issues
- **Documentation:** [README.md](../README.md), [ARCHITECTURE.md](ARCHITECTURE.md)
- **Contributing:** [CONTRIBUTING.md](../CONTRIBUTING.md)
