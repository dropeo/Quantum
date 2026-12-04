from datetime import date

import pytest

from quantum import clean, generate, warehouse
from quantum.config import Paths

# Janela curta, mas com mais de um ano (a previsão compara com o ano anterior)
# e a cobrir as obras de Braga e a abertura de Aveiro.
WINDOW = (date(2024, 1, 1), date(2025, 6, 30))


@pytest.fixture(scope="session")
def raw_data():
    return generate.generate(*WINDOW)


@pytest.fixture(scope="session")
def raw_dir(raw_data, tmp_path_factory):
    directory = tmp_path_factory.mktemp("raw")
    generate.write_raw(raw_data, directory)
    return directory


@pytest.fixture(scope="session")
def clean_data(raw_dir):
    return clean.clean_all(clean.read_raw(raw_dir))


@pytest.fixture(scope="session")
def warehouse_con(clean_data, tmp_path_factory):
    path = tmp_path_factory.mktemp("wh") / "test.duckdb"
    warehouse.build(clean_data, path)
    con = warehouse.connect(path, read_only=True)
    yield con
    con.close()


@pytest.fixture(scope="session")
def pipeline_paths(raw_dir, tmp_path_factory):
    """Pipeline completo sobre os dados de teste, como corre em produção."""
    from quantum import pipeline

    root = tmp_path_factory.mktemp("data")
    paths = Paths(root).ensure()
    for f in raw_dir.iterdir():
        (paths.raw / f.name).write_bytes(f.read_bytes())
    pipeline.run(paths)
    return paths
