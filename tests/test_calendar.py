from datetime import date

import pytest

from quantum import calendar as cal


@pytest.mark.parametrize(
    ("year", "expected"),
    [
        (2023, date(2023, 4, 9)),
        (2024, date(2024, 3, 31)),
        (2025, date(2025, 4, 20)),
        (2026, date(2026, 4, 5)),
    ],
)
def test_easter(year, expected):
    assert cal.easter(year) == expected


@pytest.mark.parametrize(
    ("year", "expected"),
    [(2023, date(2023, 11, 24)), (2024, date(2024, 11, 29)), (2025, date(2025, 11, 28))],
)
def test_black_friday_is_fourth_friday_of_november(year, expected):
    assert cal.black_friday(year) == expected


def test_moveable_holidays():
    hol = cal.holidays(2025)
    assert hol[date(2025, 4, 18)] == "Sexta-feira Santa"
    assert hol[date(2025, 6, 19)] == "Corpo de Deus"
    assert hol[date(2025, 12, 25)] == "Natal"
    assert len(hol) == 13


def test_sales_seasons():
    assert cal.is_sales_season(date(2025, 1, 15))
    assert not cal.is_sales_season(date(2025, 1, 1))
    assert cal.is_sales_season(date(2025, 8, 15))
    assert not cal.is_sales_season(date(2025, 8, 16))


def test_calendar_frame_has_one_row_per_day():
    frame = cal.calendar_frame(date(2024, 1, 1), date(2024, 12, 31))
    assert len(frame) == 366
    assert frame["is_store_closed"].sum() == 2
