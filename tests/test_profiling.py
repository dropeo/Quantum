import pytest

from quantum.profiling import UploadError, profile, read_csv


def test_detects_separator_and_types():
    data = (
        "data;loja;valor;ativo\n"
        "2025-01-03;Porto;12,50;sim\n"
        "04/01/2025;Lisboa;1.234,00;não\n"
        "2025-01-05;;7;sim\n"
        "2025-01-05;;7;sim\n"
    ).encode()
    frame = read_csv(data)
    summary, cols = profile(frame)
    types = dict(zip(cols["coluna"], cols["tipo"], strict=True))
    assert types == {"data": "data", "loja": "texto", "valor": "número", "ativo": "booleano"}
    assert summary["rows"] == 4
    assert summary["duplicate_rows"] == 1
    valor = cols.set_index("coluna").loc["valor"]
    assert (valor["mínimo"], valor["máximo"]) == ("7", "1234")
    assert cols.set_index("coluna").loc["loja", "em_falta"] == 2


def test_latin1_is_accepted():
    frame = read_csv("cidade\nÉvora\n".encode("latin-1"))
    assert frame.iloc[0, 0] == "Évora"


@pytest.mark.parametrize("data", [b"", b"   \n", b"a,b\n"])
def test_rejects_empty_files(data):
    with pytest.raises(UploadError):
        read_csv(data)


def test_rejects_too_many_columns():
    header = ";".join(f"c{i}" for i in range(1001))
    with pytest.raises(UploadError, match="1000 colunas"):
        read_csv(f"{header}\n1\n".encode())


def test_accepts_the_maximum_number_of_columns():
    header = ";".join(f"c{i}" for i in range(1000))
    row = ";".join("1" for _ in range(1000))
    assert read_csv(f"{header}\n{row}\n".encode()).shape == (1, 1000)


def test_rejects_large_files():
    with pytest.raises(UploadError, match="50 MB"):
        read_csv(b"x" * (50 * 1024 * 1024 + 1))
