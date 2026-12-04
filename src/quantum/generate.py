"""Gera os ficheiros de origem de uma cadeia de retalho fictícia.

Os dados imitam exportações de sistemas reais (POS, loja online, CRM), com
padrões que vale a pena descobrir (sazonalidade por categoria, crescimento do
online, clientes que deixam de comprar) e com os problemas típicos de dados
de origem: duplicados, formatos de data misturados, nomes de lojas escritos de
formas diferentes, preços com vírgula decimal, referências inválidas.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

from quantum import calendar as cal
from quantum.config import END_DATE, SEED, START_DATE

# --------------------------------------------------------------------------- catálogo

STORES = [
    # id, nome, cidade, região, lat, lon, canal, abertura, peso, crescimento anual
    ("S01", "Lisboa Chiado", "Lisboa", "Lisboa", 38.7104, -9.1420, "Loja", None, 1.40, 0.05),
    ("S02", "Porto Santa Catarina", "Porto", "Norte", 41.1496, -8.6067, "Loja", None, 1.25, 0.06),
    ("S03", "Braga Centro", "Braga", "Norte", 41.5503, -8.4200, "Loja", None, 0.80, 0.04),
    ("S04", "Coimbra Baixa", "Coimbra", "Centro", 40.2089, -8.4290, "Loja", None, 0.70, 0.02),
    ("S05", "Faro Marina", "Faro", "Algarve", 37.0154, -7.9350, "Loja", None, 0.70, 0.07),
    (
        "S06",
        "Aveiro Fórum",
        "Aveiro",
        "Centro",
        40.6413,
        -8.6537,
        "Loja",
        date(2025, 3, 14),
        0.60,
        0.10,
    ),
    ("S07", "Loja Online", "Online", "Online", None, None, "Online", None, 1.10, 0.35),
]

CATEGORIES = {
    # categoria: (peso base, margem, sazonalidade mensal jan..dez)
    "Eletrónica": (0.17, 0.22, [0.8, 0.7, 0.8, 0.8, 0.85, 0.9, 0.9, 0.9, 1.0, 1.0, 1.6, 1.8]),
    "Casa": (0.18, 0.40, [1.0, 0.9, 1.0, 1.0, 1.0, 0.9, 0.9, 0.9, 1.0, 1.1, 1.2, 1.4]),
    "Desporto": (0.14, 0.38, [1.5, 1.2, 1.1, 1.1, 1.2, 1.1, 1.0, 0.9, 1.0, 0.8, 0.8, 1.1]),
    "Moda": (0.24, 0.55, [1.2, 0.9, 1.0, 1.1, 1.1, 1.2, 1.4, 1.2, 1.0, 1.1, 1.1, 1.3]),
    "Livros": (0.12, 0.30, [0.8, 0.8, 0.9, 1.0, 1.0, 1.0, 1.1, 1.2, 1.5, 1.0, 0.9, 1.4]),
    "Beleza": (0.15, 0.50, [0.8, 0.9, 0.9, 1.0, 1.1, 1.4, 1.5, 1.3, 0.9, 0.9, 1.0, 1.4]),
}

PRODUCTS = {
    "Eletrónica": [
        ("Auscultadores sem fios", 79.90),
        ("Coluna Bluetooth", 49.90),
        ("Carregador USB-C 65 W", 34.90),
        ("Smartwatch", 149.90),
        ("Teclado mecânico", 89.90),
        ("Rato ergonómico", 39.90),
        ("Webcam Full HD", 59.90),
        ("Powerbank 20 000 mAh", 29.90),
        ("Monitor 27 polegadas", 229.00),
        ("SSD externo 1 TB", 99.90),
    ],
    "Casa": [
        ("Máquina de café", 89.90),
        ("Jogo de toalhas", 34.90),
        ("Candeeiro de mesa", 44.90),
        ("Conjunto de panelas", 119.00),
        ("Edredão 140x200", 59.90),
        ("Aspirador sem fio", 179.00),
        ("Liquidificadora", 49.90),
        ("Caixa organizadora", 14.90),
        ("Almofada decorativa", 19.90),
        ("Caneca térmica", 17.90),
    ],
    "Desporto": [
        ("Tapete de yoga", 24.90),
        ("Par de halteres 5 kg", 34.90),
        ("Garrafa térmica", 19.90),
        ("Bola de futebol", 22.90),
        ("Sapatilhas de corrida", 89.90),
        ("Mochila de caminhada", 64.90),
        ("Corda de saltar", 9.90),
        ("Raquete de padel", 119.00),
        ("Relógio GPS", 199.00),
        ("Faixas elásticas", 14.90),
    ],
    "Moda": [
        ("T-shirt de algodão", 14.90),
        ("Calças de ganga", 49.90),
        ("Casaco impermeável", 89.90),
        ("Ténis casuais", 69.90),
        ("Cinto de pele", 29.90),
        ("Mala de ombro", 59.90),
        ("Camisola de lã", 44.90),
        ("Vestido de verão", 39.90),
        ("Boné", 16.90),
        ("Óculos de sol", 34.90),
    ],
    "Livros": [
        ("Romance policial", 18.90),
        ("Guia de viagem", 22.50),
        ("Livro de culinária", 27.90),
        ("Biografia", 21.90),
        ("Banda desenhada", 14.90),
        ("Livro infantil", 12.90),
        ("Manual de programação", 39.90),
        ("Ensaio de história", 24.90),
        ("Ficção científica", 19.90),
        ("Livro de fotografia", 34.90),
    ],
    "Beleza": [
        ("Creme hidratante", 19.90),
        ("Perfume 50 ml", 64.90),
        ("Protetor solar FPS 50", 16.90),
        ("Champô nutritivo", 8.90),
        ("Paleta de maquilhagem", 29.90),
        ("Escova de dentes elétrica", 49.90),
        ("Sérum facial", 32.90),
        ("Gel de banho", 5.90),
        ("Kit de manicure", 24.90),
        ("Secador de cabelo", 54.90),
    ],
}

FIRST_NAMES = [
    "Ana",
    "João",
    "Maria",
    "Pedro",
    "Inês",
    "Tiago",
    "Beatriz",
    "Rui",
    "Sofia",
    "Miguel",
    "Catarina",
    "Diogo",
    "Marta",
    "André",
    "Rita",
    "Francisco",
    "Joana",
    "Gonçalo",
    "Carla",
    "Bruno",
    "Mariana",
    "Ricardo",
    "Leonor",
    "Nuno",
    "Teresa",
    "Hugo",
    "Filipa",
    "Paulo",
    "Helena",
    "Vasco",
    "Patrícia",
    "Luís",
    "Clara",
    "Daniel",
    "Sara",
    "Tomás",
]
LAST_NAMES = [
    "Silva",
    "Santos",
    "Ferreira",
    "Pereira",
    "Oliveira",
    "Costa",
    "Rodrigues",
    "Martins",
    "Jesus",
    "Sousa",
    "Fernandes",
    "Gonçalves",
    "Gomes",
    "Lopes",
    "Marques",
    "Alves",
    "Almeida",
    "Ribeiro",
    "Pinto",
    "Carvalho",
    "Teixeira",
    "Moreira",
    "Correia",
    "Mendes",
    "Nunes",
    "Soares",
    "Vieira",
    "Monteiro",
    "Cardoso",
    "Rocha",
]
OTHER_CITIES = ["Viseu", "Leiria", "Évora", "Setúbal", "Viana do Castelo", "Guarda"]

WEEKDAY = {
    "Loja": np.array([0.80, 0.85, 0.90, 0.95, 1.15, 1.45, 0.90]),
    "Online": np.array([1.15, 1.10, 1.05, 1.00, 0.95, 0.85, 1.00]),
}
MONTH = {
    "default": np.array([0.90, 0.80, 0.90, 0.95, 1.0, 1.0, 1.10, 1.05, 0.95, 0.95, 1.10, 1.50]),
    "S05": np.array([0.60, 0.60, 0.75, 0.90, 1.0, 1.30, 1.70, 1.90, 1.20, 0.85, 0.70, 0.90]),
}
PAYMENTS = {
    "Loja": ["Cartão", "MB Way", "Numerário"],
    "Online": ["Cartão", "MB Way", "PayPal"],
}
CAT_INDEX = {c: i for i, c in enumerate(CATEGORIES)}
BASE_ORDERS_PER_DAY = 28.0
N_CUSTOMERS = 15000


@dataclass(frozen=True)
class AnomalyEvent:
    store_id: str
    start: date
    end: date
    factor: float
    description: str


# Eventos reais que o detetor de anomalias deve encontrar.
ANOMALY_EVENTS = [
    AnomalyEvent("S03", date(2025, 2, 10), date(2025, 3, 2), 0.0, "Loja fechada para obras"),
    AnomalyEvent(
        "S05", date(2024, 8, 14), date(2024, 8, 14), 0.05, "Falha no sistema de pagamentos"
    ),
    AnomalyEvent(
        "S07", date(2026, 5, 19), date(2026, 5, 19), 0.20, "Site em baixo durante a manhã"
    ),
]
# Encomenda de empresa: loja, dia e linhas (produto, quantidade).
BULK_ORDER = ("S02", date(2025, 10, 7), [("P009", 45), ("P010", 40)])


@dataclass
class InjectedIssues:
    """O que foi estragado de propósito. Só os testes usam isto."""

    duplicate_orders: int = 0
    duplicate_items: int = 0
    alt_date_format: int = 0
    datetime_format: int = 0
    invalid_customer_ref: int = 0
    non_positive_quantity: int = 0
    absurd_quantity: int = 0
    comma_decimal_price: int = 0
    missing_price: int = 0
    orphan_items: int = 0
    duplicate_customers: int = 0
    invalid_birth_dates: int = 0
    category_typos: int = 0
    store_name_variants: int = 0
    extra: dict = field(default_factory=dict)


@dataclass
class RawData:
    stores: pd.DataFrame
    products: pd.DataFrame
    customers: list[dict]
    orders: pd.DataFrame
    items: pd.DataFrame
    issues: InjectedIssues


# --------------------------------------------------------------------------- geração


def _stores_frame() -> pd.DataFrame:
    rows = [
        {
            "store_id": s[0],
            "name": s[1],
            "city": s[2],
            "region": s[3],
            "latitude": s[4],
            "longitude": s[5],
            "channel": s[6],
            "opened_on": (s[7] or date(2015, 1, 1)).isoformat(),
        }
        for s in STORES
    ]
    return pd.DataFrame(rows)


def _products_frame(rng: np.random.Generator) -> pd.DataFrame:
    rows = []
    n = 1
    for category, items in PRODUCTS.items():
        margin = CATEGORIES[category][1]
        for name, price in items:
            cost = round(price * (1 - margin) * rng.uniform(0.92, 1.08), 2)
            rows.append(
                {
                    "sku": f"P{n:03d}",
                    "name": name,
                    "category": category,
                    "list_price": f"{price:.2f}",
                    "unit_cost": f"{cost:.2f}",
                }
            )
            n += 1
    return pd.DataFrame(rows)


def _customers(rng: np.random.Generator, start: date, end: date) -> pd.DataFrame:
    span = (end - start).days
    city_pool = [s[2] for s in STORES if s[6] == "Loja"] + OTHER_CITIES
    city_weights = np.array([1.4, 1.25, 0.8, 0.7, 0.7, 0.6] + [0.25] * len(OTHER_CITIES))
    city_weights /= city_weights.sum()

    existing = rng.random(N_CUSTOMERS) < 0.35
    signup_offset = np.where(
        existing,
        -rng.integers(30, 1500, N_CUSTOMERS),
        # mais registos ao longo do tempo: a base de clientes cresce
        (np.sqrt(rng.random(N_CUSTOMERS)) * span).astype(int),
    )
    signup = [start + timedelta(days=int(o)) for o in signup_offset]

    churns = rng.random(N_CUSTOMERS) < 0.38
    churn_offset = []
    for i in range(N_CUSTOMERS):
        if churns[i]:
            begin = max(int(signup_offset[i]), 0) + 60
            churn_offset.append(int(rng.integers(begin, span + 400)) if begin < span else None)
        else:
            churn_offset.append(None)

    # atividade muito desigual: poucos clientes muito frequentes, muitos ocasionais
    activity = rng.lognormal(mean=0.0, sigma=1.0, size=N_CUSTOMERS)
    bargain = rng.random(N_CUSTOMERS) < 0.18
    online_prop = rng.beta(2, 3, N_CUSTOMERS)
    cities = rng.choice(city_pool, size=N_CUSTOMERS, p=city_weights)
    online_prop = np.where(np.isin(cities, OTHER_CITIES), 1.0, online_prop)

    first = rng.choice(FIRST_NAMES, N_CUSTOMERS)
    last1 = rng.choice(LAST_NAMES, N_CUSTOMERS)
    last2 = rng.choice(LAST_NAMES, N_CUSTOMERS)
    birth_year = rng.integers(1950, 2006, N_CUSTOMERS)
    domains = rng.choice(["example.com", "example.org", "example.net"], N_CUSTOMERS)

    rows = []
    for i in range(N_CUSTOMERS):
        name = f"{first[i]} {last1[i]} {last2[i]}"
        email = f"{_ascii(first[i])}.{_ascii(last2[i])}{i + 1}@{domains[i]}".lower()
        birth = date(int(birth_year[i]), int(rng.integers(1, 13)), int(rng.integers(1, 29)))
        rows.append(
            {
                "customer_id": f"C{i + 1:05d}",
                "name": name,
                "email": email,
                "city": cities[i],
                "signup_date": signup[i],
                "birth_date": birth,
                "_activity": activity[i],
                "_bargain": bargain[i],
                "_online": online_prop[i],
                "_churn": None if churn_offset[i] is None else start + timedelta(churn_offset[i]),
            }
        )
    return pd.DataFrame(rows)


def _ascii(text: str) -> str:
    table = str.maketrans("áàãâéêíóôõúçÁÉÍÓÚÇ", "aaaaeeiooouc" + "AEIOUC")
    return text.translate(table)


def _orders(
    rng: np.random.Generator,
    customers: pd.DataFrame,
    products: pd.DataFrame,
    start: date,
    end: date,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    categories = list(CATEGORIES)
    cat_base = np.array([CATEGORIES[c][0] for c in categories])
    cat_month = np.array([CATEGORIES[c][2] for c in categories])  # (6, 12)

    skus = products["sku"].to_numpy()
    prices = products["list_price"].astype(float).to_numpy()
    cat_prod_idx, cat_prod_w = [], []
    for c in categories:
        idx = np.flatnonzero(products["category"].to_numpy() == c)
        w = rng.uniform(0.6, 1.4, len(idx)) / np.sqrt(prices[idx])
        cat_prod_idx.append(idx)
        cat_prod_w.append(w / w.sum())

    signup = pd.to_datetime(customers["signup_date"]).to_numpy()
    churn = pd.to_datetime(customers["_churn"]).to_numpy()
    activity = customers["_activity"].to_numpy()
    bargain = customers["_bargain"].to_numpy()
    online = customers["_online"].to_numpy()
    city = customers["city"].to_numpy()
    cust_ids = customers["customer_id"].to_numpy()

    store_city = {s[0]: s[2] for s in STORES}
    events = {}
    for ev in ANOMALY_EVENTS:
        d = ev.start
        while d <= ev.end:
            events[(ev.store_id, d)] = ev.factor
            d += timedelta(days=1)

    o_num, o_ts, o_store, o_cust, o_pay = [], [], [], [], []
    i_num, i_line, i_prod, i_qty, i_disc = [], [], [], [], []
    order_no = 0
    total_days = (end - start).days + 1

    for offset in range(total_days):
        day = start + timedelta(days=offset)
        years = offset / 365.25
        day64 = np.datetime64(day)
        active = (signup <= day64) & (np.isnat(churn) | (churn > day64))
        promo = cal.is_sales_season(day) or cal.black_friday_week(day)
        mood = np.where(bargain, 3.0 if promo else 0.35, 1.0)
        base_weight = activity * active * mood

        month_cat = cat_base * cat_month[:, day.month - 1]
        if cal.black_friday_week(day):
            month_cat = month_cat * np.array([2.2, 1.3, 1.2, 1.4, 1.0, 1.3])
        if cal.is_sales_season(day):
            month_cat = month_cat * np.array([1.0, 1.2, 1.1, 1.6, 1.0, 1.0])
        cat_p = month_cat / month_cat.sum()

        for store_id, _, _, _, _, _, channel, opened, weight, growth in STORES:
            if opened and day < opened:
                continue
            if channel == "Loja" and cal.is_store_closed(day):
                continue
            month_profile = MONTH.get(store_id, MONTH["default"])
            lam = (
                BASE_ORDERS_PER_DAY
                * weight
                * (1 + growth) ** years
                * WEEKDAY[channel][day.weekday()]
                * month_profile[day.month - 1]
            )
            if promo:
                lam *= 1.25
            if cal.black_friday(day.year) == day:
                lam *= 2.2
            dtc = (date(day.year, 12, 25) - day).days
            if 0 <= dtc <= 21:
                lam *= 1 + 0.035 * (21 - dtc)
            if channel == "Loja" and day in cal.holidays(day.year):
                lam *= 0.6
            if opened and (day - opened).days < 30:
                lam *= 1.4  # inauguração
            lam *= events.get((store_id, day), 1.0)
            lam *= rng.lognormal(0, 0.12)
            n_orders = rng.poisson(lam)
            if n_orders == 0:
                continue

            if channel == "Online":
                w = base_weight * online
                identified = np.ones(n_orders, dtype=bool)
            else:
                w = base_weight * (city == store_city[store_id]) * (1 - online)
                identified = rng.random(n_orders) < 0.68
            total_w = w.sum()
            chosen = (
                rng.choice(len(cust_ids), size=n_orders, p=w / total_w)
                if total_w > 0
                else np.full(n_orders, -1)
            )
            chosen = np.where(identified, chosen, -1)

            numbers = np.arange(order_no + 1, order_no + n_orders + 1)
            order_no += n_orders
            pay_options = PAYMENTS[channel]
            o_num.append(numbers)
            o_ts.append(day64 + rng.integers(9 * 3600, 22 * 3600, n_orders).astype("m8[s]"))
            o_store.append(np.full(n_orders, store_id))
            o_cust.append(chosen)
            o_pay.append(np.asarray(pay_options)[rng.choice(3, size=n_orders, p=[0.5, 0.35, 0.15])])

            n_lines = np.minimum(1 + rng.poisson(0.6, n_orders), 5)
            total = int(n_lines.sum())
            starts = np.repeat(np.cumsum(n_lines) - n_lines, n_lines)
            cats = rng.choice(len(categories), size=total, p=cat_p)
            prod = np.empty(total, dtype=np.int64)
            for ci in np.unique(cats):
                mask = cats == ci
                prod[mask] = rng.choice(cat_prod_idx[ci], size=int(mask.sum()), p=cat_prod_w[ci])
            r = rng.random(total)
            discount = np.where(r < 0.05, 0.10, 0.0)
            if cal.is_sales_season(day):
                hit = np.isin(cats, [CAT_INDEX["Moda"], CAT_INDEX["Casa"]]) & (r < 0.45)
                discount[hit] = rng.choice([0.20, 0.30, 0.40], size=int(hit.sum()))
            if cal.black_friday_week(day):
                hit = (cats == CAT_INDEX["Eletrónica"]) & (r < 0.55)
                discount[hit] = rng.choice([0.15, 0.20, 0.25, 0.30], size=int(hit.sum()))

            i_num.append(np.repeat(numbers, n_lines))
            i_line.append(np.arange(total) - starts + 1)
            i_prod.append(prod)
            i_qty.append(rng.choice([1, 2, 3], size=total, p=[0.8, 0.15, 0.05]))
            i_disc.append(discount)

        if day == BULK_ORDER[1]:
            order_no += 1
            o_num.append(np.array([order_no]))
            o_ts.append(np.array([day64 + np.timedelta64(11, "h")]).astype("M8[s]"))
            o_store.append(np.array([BULK_ORDER[0]]))
            o_cust.append(np.array([-1]))
            o_pay.append(np.array(["Cartão"]))
            lines = BULK_ORDER[2]
            i_num.append(np.full(len(lines), order_no))
            i_line.append(np.arange(1, len(lines) + 1))
            i_prod.append(np.array([int(np.flatnonzero(skus == sku)[0]) for sku, _ in lines]))
            i_qty.append(np.array([qty for _, qty in lines]))
            i_disc.append(np.full(len(lines), 0.10))

    cust_idx = np.concatenate(o_cust)
    orders = pd.DataFrame(
        {
            "order_id": _ids(np.concatenate(o_num)),
            "order_ts": pd.to_datetime(np.concatenate(o_ts)),
            "store_id": np.concatenate(o_store),
            "customer_id": np.where(cust_idx >= 0, cust_ids[np.maximum(cust_idx, 0)], ""),
            "payment_method": np.concatenate(o_pay),
        }
    )
    prod = np.concatenate(i_prod)
    disc = np.concatenate(i_disc)
    items = pd.DataFrame(
        {
            "order_id": _ids(np.concatenate(i_num)),
            "line": np.concatenate(i_line),
            "sku": skus[prod],
            "quantity": np.concatenate(i_qty),
            "unit_price": np.round(prices[prod] * (1 - disc), 2),
            "discount_pct": np.round(disc * 100).astype(int),
        }
    )
    return orders, items


def _ids(numbers: np.ndarray) -> np.ndarray:
    return np.char.add("A", np.char.zfill(numbers.astype(str), 7))


# --------------------------------------------------------------------------- sujidade


def _store_variant(rng: np.random.Generator, name: str) -> str:
    choice = rng.integers(0, 4)
    if choice == 0:
        return name.upper()
    if choice == 1:
        return f"  {name} "
    if choice == 2:
        return name.lower().replace(" ", " - ", 1)
    return name.replace("ó", "o").replace("Ó", "O")


def _dirty(rng: np.random.Generator, data: RawData) -> RawData:
    issues = data.issues
    orders = data.orders.copy()
    items = data.items.copy()
    store_names = dict(zip(data.stores["store_id"], data.stores["name"], strict=True))

    # data: ISO na maioria, dd/mm/aaaa numa parte, com hora noutra
    n = len(orders)
    fmt = rng.choice([0, 1, 2], size=n, p=[0.86, 0.09, 0.05])
    ts = orders["order_ts"]
    orders["order_date"] = np.select(
        [fmt == 0, fmt == 1],
        [ts.dt.strftime("%Y-%m-%d"), ts.dt.strftime("%d/%m/%Y")],
        ts.dt.strftime("%Y-%m-%d %H:%M:%S"),
    )
    issues.alt_date_format = int((fmt == 1).sum())
    issues.datetime_format = int((fmt == 2).sum())

    # loja: escrita de formas diferentes
    names = orders["store_id"].map(store_names)
    variant = rng.random(n) < 0.07
    orders["store"] = [
        _store_variant(rng, nm) if v else nm for nm, v in zip(names, variant, strict=True)
    ]
    issues.store_name_variants = int((orders["store"] != names).sum())

    # cliente inexistente
    has_customer = orders["customer_id"] != ""
    bad_ref = has_customer & (rng.random(n) < 0.004)
    orders.loc[bad_ref, "customer_id"] = [
        f"C{x:05d}" for x in rng.integers(90000, 99999, bad_ref.sum())
    ]
    issues.invalid_customer_ref = int(bad_ref.sum())

    orders = orders[["order_id", "order_date", "store", "customer_id", "payment_method"]]

    # linhas: quantidades impossíveis, preços com vírgula ou em falta
    m = len(items)
    items["quantity"] = items["quantity"].astype(str)
    non_pos = rng.random(m) < 0.003
    items.loc[non_pos, "quantity"] = rng.choice(["0", "-1", "-2"], non_pos.sum())
    issues.non_positive_quantity = int(non_pos.sum())
    absurd = (~non_pos) & (rng.random(m) < 0.0005)
    items.loc[absurd, "quantity"] = rng.choice(["100", "250", "999"], absurd.sum())
    issues.absurd_quantity = int(absurd.sum())

    price_str = items["unit_price"].map(lambda v: f"{v:.2f}")
    comma = rng.random(m) < 0.04
    price_str.loc[comma] = price_str.loc[comma].str.replace(".", ",", regex=False)
    missing = (~comma) & (rng.random(m) < 0.006)
    price_str.loc[missing] = ""
    items["unit_price"] = price_str
    # só contam as linhas que sobrevivem às outras regras
    valid_qty = ~(non_pos | absurd)
    issues.comma_decimal_price = int((comma & valid_qty).sum())
    issues.missing_price = int((missing & valid_qty).sum())

    # linhas de encomendas que não existem
    orphans = items.sample(n=40, random_state=int(rng.integers(1_000_000))).copy()
    orphans["order_id"] = [f"X{i:07d}" for i in range(len(orphans))]
    items = pd.concat([items, orphans], ignore_index=True)
    issues.orphan_items = len(orphans)

    # produtos: categoria escrita sem acento
    products = data.products.copy()
    typo = products["category"] == "Eletrónica"
    typo_idx = products[typo].sample(n=3, random_state=1).index
    products.loc[typo_idx, "category"] = "Eletronica"
    issues.category_typos = 3

    # CRM: emails com maiúsculas e espaços, nomes mal escritos, duplicados, datas impossíveis
    customers = []
    for c in data.customers:
        rec = dict(c)
        if rng.random() < 0.05:
            rec["email"] = f"  {rec['email'].upper()} "
        if rng.random() < 0.05:
            rec["name"] = rec["name"].lower()
        if rng.random() < 0.15:
            rec["city"] = rec["city"].lower() + " "
        customers.append(rec)

    bad_birth = rng.choice(len(customers), size=25, replace=False)
    for idx in bad_birth:
        customers[idx]["birth_date"] = rng.choice(["1900-01-01", "2031-05-04"])
    issues.invalid_birth_dates = len(bad_birth)

    # a mesma pessoa registada duas vezes; parte das compras ficou no registo novo
    dup_idx = rng.choice(len(customers), size=150, replace=False)
    next_id = len(customers) + 1
    order_by_customer = orders.groupby("customer_id").groups
    for idx in dup_idx:
        original = customers[idx]
        new_id = f"C{next_id:05d}"
        next_id += 1
        signup = date.fromisoformat(original["signup_date"]) + timedelta(
            days=int(rng.integers(30, 300))
        )
        customers.append(
            {
                **original,
                "customer_id": new_id,
                "email": original["email"].strip().upper(),
                "signup_date": signup.isoformat(),
            }
        )
        own = order_by_customer.get(original["customer_id"])
        if own is not None and len(own) > 1:
            move = rng.choice(own, size=len(own) // 3, replace=False)
            orders.loc[move, "customer_id"] = new_id
    issues.duplicate_customers = len(dup_idx)

    # duplicados exatos (a exportação correu duas vezes numa parte dos dias)
    dup_o = orders.sample(frac=0.006, random_state=int(rng.integers(1_000_000)))
    dup_ids = set(dup_o["order_id"])
    dup_i = items[items["order_id"].isin(dup_ids)]
    orders = pd.concat([orders, dup_o], ignore_index=True)
    items = pd.concat([items, dup_i], ignore_index=True)
    issues.duplicate_orders = len(dup_o)
    issues.duplicate_items = len(dup_i)

    orders = orders.sample(frac=1, random_state=int(rng.integers(1_000_000)))
    items = items.sample(frac=1, random_state=int(rng.integers(1_000_000)))

    return RawData(data.stores, products, customers, orders, items, issues)


# --------------------------------------------------------------------------- API


def generate(start: date = START_DATE, end: date = END_DATE, seed: int = SEED) -> RawData:
    rng = np.random.default_rng(seed)
    stores = _stores_frame()
    products = _products_frame(rng)
    customers = _customers(rng, start, end)
    orders, items = _orders(rng, customers, products, start, end)

    public = customers[["customer_id", "name", "email", "city", "signup_date", "birth_date"]]
    records = [
        {
            **row,
            "signup_date": row["signup_date"].isoformat(),
            "birth_date": row["birth_date"].isoformat(),
        }
        for row in public.to_dict(orient="records")
    ]
    clean = RawData(stores, products, records, orders, items, InjectedIssues())
    return _dirty(np.random.default_rng(seed + 1), clean)


def write_raw(data: RawData, directory: Path) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    data.stores.to_csv(directory / "stores.csv", index=False)
    data.products.to_csv(directory / "products.csv", index=False)
    data.orders.to_csv(directory / "orders.csv", index=False)
    data.items.to_csv(directory / "order_items.csv", index=False)
    with open(directory / "customers.json", "w", encoding="utf-8") as fh:
        json.dump(data.customers, fh, ensure_ascii=False, indent=1)
