"""Cada página do dashboard abre sem erros sobre um warehouse real."""

import sys
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parents[1] / "app"
sys.path.insert(0, str(APP))  # as páginas importam `common`, como no `streamlit run`

PAGES = ["overview", "customers", "forecast", "anomalies", "quality", "upload"]


def page(name: str, timeout: int = 60) -> AppTest:
    return AppTest.from_file(str(APP / "views" / f"{name}.py"), default_timeout=timeout)


@pytest.fixture(autouse=True)
def data_dir(pipeline_paths, monkeypatch):
    monkeypatch.setenv("QUANTUM_DATA_DIR", str(pipeline_paths.root))


@pytest.mark.parametrize("name", PAGES)
def test_page_renders(name):
    at = page(name).run()
    assert not at.exception, at.exception
    assert at.title[0].value


def test_overview_filters_change_numbers():
    at = page("overview").run()
    total = at.metric[0].value
    at.multiselect(key="overview_stores").select("Loja Online").run()
    assert not at.exception
    assert at.metric[0].value != total


def test_missing_warehouse_shows_instructions(monkeypatch, tmp_path):
    monkeypatch.setenv("QUANTUM_DATA_DIR", str(tmp_path))
    at = page("overview", timeout=30).run()
    assert not at.exception
    assert "pipeline" in at.warning[0].value
