"""Calendário comercial português: feriados, saldos e Black Friday."""

from __future__ import annotations

from datetime import date, timedelta
from functools import cache

import pandas as pd

FIXED_HOLIDAYS = [
    (1, 1, "Ano Novo"),
    (4, 25, "Dia da Liberdade"),
    (5, 1, "Dia do Trabalhador"),
    (6, 10, "Dia de Portugal"),
    (8, 15, "Assunção de Nossa Senhora"),
    (10, 5, "Implantação da República"),
    (11, 1, "Todos os Santos"),
    (12, 1, "Restauração da Independência"),
    (12, 8, "Imaculada Conceição"),
    (12, 25, "Natal"),
]

# Dias em que as lojas físicas estão fechadas.
STORE_CLOSED = {(1, 1), (12, 25)}


def easter(year: int) -> date:
    """Domingo de Páscoa (algoritmo de Meeus/Jones/Butcher)."""
    a = year % 19
    b, c = divmod(year, 100)
    d, e = divmod(b, 4)
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    l_ = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l_) // 451
    month, day = divmod(h + l_ - 7 * m + 114, 31)
    return date(year, month, day + 1)


@cache
def holidays(year: int) -> dict[date, str]:
    result = {date(year, m, d): name for m, d, name in FIXED_HOLIDAYS}
    easter_sunday = easter(year)
    result[easter_sunday - timedelta(days=2)] = "Sexta-feira Santa"
    result[easter_sunday] = "Páscoa"
    result[easter_sunday + timedelta(days=60)] = "Corpo de Deus"
    return result


def black_friday(year: int) -> date:
    """Dia a seguir à quarta quinta-feira de novembro (Thanksgiving)."""
    first = date(year, 11, 1)
    offset = (3 - first.weekday()) % 7
    return first + timedelta(days=offset + 21 + 1)


def is_store_closed(day: date) -> bool:
    return (day.month, day.day) in STORE_CLOSED


def is_sales_season(day: date) -> bool:
    """Saldos de inverno (2 jan a 15 fev) e de verão (1 jul a 15 ago)."""
    if day.month == 1 and day.day >= 2:
        return True
    if day.month == 2 and day.day <= 15:
        return True
    if day.month == 7:
        return True
    return day.month == 8 and day.day <= 15


def black_friday_week(day: date) -> bool:
    bf = black_friday(day.year)
    return bf - timedelta(days=3) <= day <= bf + timedelta(days=3)


def calendar_frame(start: date, end: date) -> pd.DataFrame:
    """Uma linha por dia com os atributos usados no modelo e na dimensão de datas."""
    days = pd.date_range(start, end, freq="D")
    rows = []
    for ts in days:
        d = ts.date()
        hol = holidays(d.year)
        rows.append(
            {
                "date": ts,
                "is_holiday": d in hol,
                "holiday_name": hol.get(d),
                "is_sales_season": is_sales_season(d),
                "is_black_friday_week": black_friday_week(d),
                "is_store_closed": is_store_closed(d),
                "days_to_christmas": (date(d.year, 12, 25) - d).days,
            }
        )
    return pd.DataFrame(rows)
