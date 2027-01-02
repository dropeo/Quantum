"""Perfil rápido de um ficheiro CSV qualquer: tipos, valores em falta, duplicados."""

from __future__ import annotations

import csv
import io

import pandas as pd

MAX_BYTES = 50 * 1024 * 1024
MAX_COLUMNS = 1000
TYPE_THRESHOLD = 0.95


class UploadError(ValueError):
    pass


def read_csv(data: bytes) -> pd.DataFrame:
    if len(data) > MAX_BYTES:
        raise UploadError("O ficheiro tem mais de 50 MB.")
    if not data.strip():
        raise UploadError("O ficheiro está vazio.")
    for encoding in ("utf-8-sig", "latin-1"):
        try:
            text = data.decode(encoding)
            break
        except UnicodeDecodeError:
            continue
    # Antes de ler: 50 MB só de separadores dariam milhões de colunas e esgotavam a memória
    header = text.lstrip().partition("\n")[0]
    if max(header.count(sep) for sep in ",;\t|") >= MAX_COLUMNS:
        raise UploadError(f"O ficheiro tem mais de {MAX_COLUMNS} colunas.")
    try:
        frame = pd.read_csv(
            io.StringIO(text), sep=None, engine="python", dtype=str, keep_default_na=False
        )
    except (pd.errors.ParserError, csv.Error) as exc:
        raise UploadError(f"Não foi possível ler o CSV: {exc}") from exc
    if frame.empty:
        raise UploadError("O ficheiro não tem linhas de dados.")
    return frame


def _as_number(values: pd.Series) -> pd.Series:
    cleaned = values.str.strip().str.replace(" ", "", regex=False)
    # 1.234,56 e 1234,56 (formato português) passam a 1234.56
    pt = cleaned.str.contains(",", regex=False)
    cleaned = cleaned.where(
        ~pt, cleaned.str.replace(".", "", regex=False).str.replace(",", ".", regex=False)
    )
    return pd.to_numeric(cleaned, errors="coerce")


def _as_date(values: pd.Series) -> pd.Series:
    iso = pd.to_datetime(values, format="ISO8601", errors="coerce")
    dmy = pd.to_datetime(values, format="%d/%m/%Y", errors="coerce")
    return iso.fillna(dmy)


def infer_type(values: pd.Series) -> str:
    present = values[values.str.strip() != ""]
    if present.empty:
        return "vazia"
    if _as_number(present).notna().mean() >= TYPE_THRESHOLD:
        return "número"
    if _as_date(present).notna().mean() >= TYPE_THRESHOLD:
        return "data"
    if present.str.lower().isin(["true", "false", "sim", "não", "nao", "0", "1"]).all():
        return "booleano"
    return "texto"


def profile(frame: pd.DataFrame) -> tuple[dict, pd.DataFrame]:
    columns = []
    for name in frame.columns:
        values = frame[name].astype(str)
        missing = (values.str.strip() == "").sum()
        kind = infer_type(values)
        present = values[values.str.strip() != ""]
        row = {
            "coluna": name,
            "tipo": kind,
            "em_falta": int(missing),
            "em_falta_pct": float(missing / len(frame)),
            "distintos": int(present.nunique()),
            "exemplo": present.iloc[0] if len(present) else "",
            "mínimo": None,
            "máximo": None,
        }
        if kind == "número":
            nums = _as_number(present)
            row["mínimo"], row["máximo"] = f"{nums.min():g}", f"{nums.max():g}"
        elif kind == "data":
            dates = _as_date(present)
            row["mínimo"] = dates.min().date().isoformat()
            row["máximo"] = dates.max().date().isoformat()
        columns.append(row)

    summary = {
        "rows": len(frame),
        "columns": frame.shape[1],
        "duplicate_rows": int(frame.duplicated().sum()),
        "missing_cells": int(sum(c["em_falta"] for c in columns)),
    }
    return summary, pd.DataFrame(columns)


def numeric_values(frame: pd.DataFrame, column: str) -> pd.Series:
    values = frame[column].astype(str)
    return _as_number(values[values.str.strip() != ""]).dropna()
