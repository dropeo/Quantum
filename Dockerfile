FROM python:3.12-slim AS base
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PYTHONPATH=/app/src
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

# Imagem usada no CI e no desenvolvimento: dependências de teste incluídas.
FROM base AS dev
COPY requirements-dev.txt .
RUN pip install -r requirements-dev.txt
COPY . .
CMD ["pytest"]

FROM base AS app
COPY pyproject.toml ./
COPY src src
COPY sql sql
COPY app app
COPY .streamlit .streamlit
RUN useradd --create-home --uid 10001 quantum \
    && mkdir /data && chown quantum /data
USER quantum
ENV QUANTUM_DATA_DIR=/data
EXPOSE 8501
HEALTHCHECK --interval=15s --timeout=5s --start-period=20s \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8501/_stcore/health')"
CMD ["streamlit", "run", "app/main.py"]
