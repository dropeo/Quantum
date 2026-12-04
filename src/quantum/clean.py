"""Leitura e limpeza dos ficheiros de origem.

Cada regra regista no relatório quantas linhas afetou e o que foi feito, para
que a limpeza seja auditável e não um conjunto de correções silenciosas.
"""

from __future__ import annotations

import json
import re
import unicodedata
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import pandas as pd

from quantum.config import END_DATE
from quantum.quality import QualityReport

MAX_QUANTITY = 50

REQUIRED_COLUMNS = {
    "stores": {
        "store_id",
        "name",
        "city",
        "region",
        "latitude",
        "longitude",
        "channel",
        "opened_on",
    },
    "products": {"sku", "name", "category", "list_price", "unit_cost"},
    "customers": {"customer_id", "name", "email", "city", "signup_date", "birth_date"},
    "orders": {"order_id", "order_date", "store", "customer_id", "payment_method"},
    "order_items": {"order_id", "line", "sku", "quantity", "unit_price", "discount_pct"},
}


class DataValidationError(ValueError):
    """O ficheiro não tem a estrutura esperada."""


@dataclass
class CleanData:
    stores: pd.DataFrame
    products: pd.DataFrame
    customers: pd.DataFrame
    orders: pd.DataFrame
    items: pd.DataFrame
    report: QualityReport


# --------------------------------------------------------------------------- utilitários


def normalize_key(text: object) -> str:
    """'  Lisboa - CHIADO ' e 'lisboa chiado' dão a mesma chave."""
    if text is None or (isinstance(text, float) and pd.isna(text)):
        return ""
    decomposed = unicodedata.normalize("NFKD", str(text))
    ascii_only = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    return re.sub(r"[^a-z0-9]+", " ", ascii_only.casefold()).strip()


def canonicalize(values: pd.Series) -> tuple[pd.Series, int]:
    """Uniformiza variantes da mesma palavra para a grafia mais frequente."""
    stripped = values.astype("string").str.strip()
    keys = stripped.map(normalize_key)
    canonical = stripped.groupby(keys).agg(lambda s: s.value_counts().index[0])
    result = keys.map(canonical)
    changed = int((result != stripped).fillna(False).sum())
    return result, changed


def require_columns(frame: pd.DataFrame, table: str) -> None:
    missing = REQUIRED_COLUMNS[table] - set(frame.columns)
    if missing:
        cols = ", ".join(sorted(missing))
        raise DataValidationError(f"{table}: faltam as colunas {cols}")


def parse_decimal(values: pd.Series) -> tuple[pd.Series, int]:
    text = values.astype("string").str.strip()
    comma = text.str.contains(",", regex=False).fillna(False)
    parsed = pd.to_numeric(text.str.replace(",", ".", regex=False), errors="coerce")
    return parsed, int(comma.sum())


def parse_dates(values: pd.Series) -> tuple[pd.Series, int, int]:
    """Aceita AAAA-MM-DD, AAAA-MM-DD HH:MM:SS e DD/MM/AAAA."""
    text = values.astype("string").str.strip()
    with_time = text.str.contains(":", regex=False).fillna(False)
    slash = text.str.contains("/", regex=False).fillna(False)
    iso = pd.to_datetime(text.where(~slash), format="ISO8601", errors="coerce")
    dmy = pd.to_datetime(text.where(slash), format="%d/%m/%Y", errors="coerce")
    parsed = iso.fillna(dmy).dt.normalize()
    return parsed, int(slash.sum()), int(with_time.sum())


# --------------------------------------------------------------------------- tabelas


def clean_stores(raw: pd.DataFrame, report: QualityReport) -> pd.DataFrame:
    require_columns(raw, "stores")
    df = raw.copy()
    df["latitude"] = pd.to_numeric(df["latitude"], errors="coerce")
    df["longitude"] = pd.to_numeric(df["longitude"], errors="coerce")
    df["opened_on"] = pd.to_datetime(df["opened_on"])
    report.count("stores", len(raw), len(df))
    return df


def clean_products(raw: pd.DataFrame, report: QualityReport) -> pd.DataFrame:
    require_columns(raw, "products")
    df = raw.copy()
    df["category"], changed = canonicalize(df["category"])
    report.add("products", "Categoria escrita de outra forma", changed, "Uniformizada")
    df["list_price"], _ = parse_decimal(df["list_price"])
    df["unit_cost"], _ = parse_decimal(df["unit_cost"])
    df["name"] = df["name"].str.strip()
    report.count("products", len(raw), len(df))
    return df


def clean_customers(
    records: list[dict], report: QualityReport, reference_date: date = END_DATE
) -> tuple[pd.DataFrame, dict[str, str]]:
    raw = pd.DataFrame(records)
    require_columns(raw, "customers")
    df = raw.copy()

    email = df["email"].astype("string").str.strip().str.lower()
    report.add(
        "customers",
        "Email com maiúsculas ou espaços",
        int((email != df["email"]).sum()),
        "Convertido para minúsculas",
    )
    df["email"] = email

    name = df["name"].astype("string").str.strip()
    titled = name.str.title()
    report.add("customers", "Nome sem maiúsculas", int((titled != name).sum()), "Corrigido")
    df["name"] = titled

    df["city"], changed = canonicalize(df["city"])
    report.add("customers", "Cidade escrita de outra forma", changed, "Uniformizada")

    df["signup_date"] = pd.to_datetime(df["signup_date"], errors="coerce")

    # a mesma pessoa registada mais de uma vez: fica o registo mais antigo
    df = df.sort_values(["signup_date", "customer_id"])
    keep = ~df.duplicated("email", keep="first")
    first_id = df.groupby("email")["customer_id"].transform("first")
    id_map = dict(zip(df.loc[~keep, "customer_id"], first_id[~keep], strict=True))
    report.add(
        "customers",
        "Cliente registado em duplicado",
        len(id_map),
        "Registos fundidos; compras passam para o registo original",
    )
    df = df[keep].sort_values("customer_id").reset_index(drop=True)

    birth = pd.to_datetime(df["birth_date"], errors="coerce")
    impossible = birth.notna() & (
        (birth < pd.Timestamp("1910-01-01")) | (birth > pd.Timestamp(reference_date))
    )
    report.add("customers", "Data de nascimento impossível", impossible.sum(), "Removida (vazio)")
    df["birth_date"] = birth.mask(impossible)

    report.count("customers", len(raw), len(df))
    return df, id_map


def clean_orders(
    raw: pd.DataFrame,
    stores: pd.DataFrame,
    customers: pd.DataFrame,
    id_map: dict[str, str],
    report: QualityReport,
) -> pd.DataFrame:
    require_columns(raw, "orders")
    df = raw.copy()

    dup = df.duplicated()
    report.add("orders", "Encomenda duplicada", dup.sum(), "Removida")
    df = df[~dup]
    same_id = df.duplicated("order_id")
    report.add(
        "orders",
        "Mesmo número de encomenda com dados diferentes",
        same_id.sum(),
        "Mantida a primeira",
    )
    df = df[~same_id]

    df["order_date"], slash, with_time = parse_dates(df["order_date"])
    report.add("orders", "Data no formato DD/MM/AAAA", slash, "Convertida")
    report.add("orders", "Data com hora", with_time, "Hora descartada")
    bad_date = df["order_date"].isna()
    report.add("orders", "Data ilegível", bad_date.sum(), "Removida")
    df = df[~bad_date]

    lookup = {
        normalize_key(n): sid for sid, n in zip(stores["store_id"], stores["name"], strict=True)
    }
    store_text = df["store"].astype("string")
    df["store_id"] = store_text.map(normalize_key).map(lookup)
    variant = df["store_id"].notna() & ~store_text.isin(stores["name"])
    report.add(
        "orders", "Nome da loja escrito de outra forma", variant.sum(), "Associado à loja certa"
    )
    unknown = df["store_id"].isna()
    report.add("orders", "Loja desconhecida", unknown.sum(), "Removida")
    df = df[~unknown]

    cust = df["customer_id"].astype("string").str.strip().replace("", pd.NA)
    remapped = cust.isin(list(id_map))
    report.add(
        "orders", "Cliente em registo duplicado", remapped.sum(), "Passou para o registo original"
    )
    cust = cust.replace(id_map)
    invalid = cust.notna() & ~cust.isin(customers["customer_id"])
    report.add("orders", "Cliente inexistente", invalid.sum(), "Tratada como venda anónima")
    df["customer_id"] = cust.mask(invalid)

    df = df[["order_id", "order_date", "store_id", "customer_id", "payment_method"]]
    return df.reset_index(drop=True)


def clean_items(
    raw: pd.DataFrame,
    orders: pd.DataFrame,
    products: pd.DataFrame,
    report: QualityReport,
) -> pd.DataFrame:
    require_columns(raw, "order_items")
    df = raw.copy()

    dup = df.duplicated()
    report.add("order_items", "Linha duplicada", dup.sum(), "Removida")
    df = df[~dup]

    orphan = ~df["order_id"].isin(orders["order_id"])
    report.add("order_items", "Linha de encomenda inexistente", orphan.sum(), "Removida")
    df = df[~orphan]

    unknown = ~df["sku"].isin(products["sku"])
    report.add("order_items", "Produto desconhecido", unknown.sum(), "Removida")
    df = df[~unknown]

    qty = pd.to_numeric(df["quantity"], errors="coerce")
    non_pos = qty.isna() | (qty <= 0)
    report.add("order_items", "Quantidade zero ou negativa", non_pos.sum(), "Removida")
    absurd = qty > MAX_QUANTITY
    report.add(
        "order_items",
        f"Quantidade acima de {MAX_QUANTITY}",
        absurd.sum(),
        "Removida (erro de digitação)",
    )
    df = df[~(non_pos | absurd)]
    df["quantity"] = pd.to_numeric(df["quantity"]).astype("int64")

    df["discount_pct"] = pd.to_numeric(df["discount_pct"], errors="coerce").fillna(0)
    price, comma = parse_decimal(df["unit_price"])
    report.add("order_items", "Preço com vírgula decimal", comma, "Convertido")
    missing = price.isna()
    list_price = df["sku"].map(products.set_index("sku")["list_price"])
    imputed = (list_price * (1 - df["discount_pct"] / 100)).round(2)
    report.add(
        "order_items",
        "Preço em falta",
        missing.sum(),
        "Calculado a partir do preço de tabela e do desconto",
    )
    df["unit_price"] = price.fillna(imputed)
    df["line"] = pd.to_numeric(df["line"]).astype("int64")

    return df[["order_id", "line", "sku", "quantity", "unit_price", "discount_pct"]].reset_index(
        drop=True
    )


# --------------------------------------------------------------------------- API


def read_raw(directory: Path) -> dict[str, object]:
    def csv(name: str) -> pd.DataFrame:
        return pd.read_csv(directory / name, dtype=str, keep_default_na=False)

    with open(directory / "customers.json", encoding="utf-8") as fh:
        customers = json.load(fh)
    return {
        "stores": csv("stores.csv"),
        "products": csv("products.csv"),
        "customers": customers,
        "orders": csv("orders.csv"),
        "order_items": csv("order_items.csv"),
    }


def clean_all(raw: dict[str, object]) -> CleanData:
    report = QualityReport()
    stores = clean_stores(raw["stores"], report)
    products = clean_products(raw["products"], report)
    customers, id_map = clean_customers(raw["customers"], report)
    orders = clean_orders(raw["orders"], stores, customers, id_map, report)
    items = clean_items(raw["order_items"], orders, products, report)

    empty = ~orders["order_id"].isin(items["order_id"])
    report.add("orders", "Encomenda sem linhas válidas", empty.sum(), "Removida")
    orders = orders[~empty].reset_index(drop=True)

    report.count("orders", len(raw["orders"]), len(orders))
    report.count("order_items", len(raw["order_items"]), len(items))
    return CleanData(stores, products, customers, orders, items, report)
