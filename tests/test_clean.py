import pandas as pd
import pytest

from quantum import clean
from quantum.clean import MAX_QUANTITY, DataValidationError


class TestHelpers:
    def test_normalize_key_ignores_case_accents_and_separators(self):
        assert clean.normalize_key("  Aveiro - FÓRUM ") == clean.normalize_key("aveiro forum")
        assert clean.normalize_key(None) == ""

    def test_canonicalize_picks_most_frequent_spelling(self):
        values = pd.Series(["Porto", "Porto", "porto ", "Viana do Castelo", "viana do castelo"])
        result, changed = clean.canonicalize(values)
        assert result.tolist() == [
            "Porto",
            "Porto",
            "Porto",
            "Viana do Castelo",
            "Viana do Castelo",
        ]
        assert changed == 2

    def test_parse_dates_accepts_mixed_formats(self):
        values = pd.Series(["2025-03-04", "04/03/2025", "2025-03-04 18:30:00", "lixo"])
        parsed, slash, with_time = clean.parse_dates(values)
        assert parsed.iloc[:3].dt.date.astype(str).tolist() == ["2025-03-04"] * 3
        assert pd.isna(parsed.iloc[3])
        assert (slash, with_time) == (1, 1)

    def test_parse_decimal_accepts_comma(self):
        parsed, comma = clean.parse_decimal(pd.Series(["12.90", "12,90", ""]))
        assert parsed.iloc[0] == parsed.iloc[1] == 12.9
        assert pd.isna(parsed.iloc[2])
        assert comma == 1

    def test_missing_columns_are_reported_by_name(self):
        with pytest.raises(DataValidationError, match="order_date"):
            clean.require_columns(pd.DataFrame(columns=["order_id"]), "orders")


class TestReportMatchesInjectedProblems:
    """Cada problema injetado de propósito tem de ser encontrado, nem mais nem menos."""

    @pytest.mark.parametrize(
        ("rule", "issue"),
        [
            ("Encomenda duplicada", "duplicate_orders"),
            ("Linha duplicada", "duplicate_items"),
            ("Data no formato DD/MM/AAAA", "alt_date_format"),
            ("Data com hora", "datetime_format"),
            ("Nome da loja escrito de outra forma", "store_name_variants"),
            ("Cliente inexistente", "invalid_customer_ref"),
            ("Quantidade zero ou negativa", "non_positive_quantity"),
            (f"Quantidade acima de {MAX_QUANTITY}", "absurd_quantity"),
            ("Preço com vírgula decimal", "comma_decimal_price"),
            ("Preço em falta", "missing_price"),
            ("Linha de encomenda inexistente", "orphan_items"),
            ("Cliente registado em duplicado", "duplicate_customers"),
            ("Data de nascimento impossível", "invalid_birth_dates"),
            ("Categoria escrita de outra forma", "category_typos"),
        ],
    )
    def test_rule(self, clean_data, raw_data, rule, issue):
        assert clean_data.report.rows_for(rule) == getattr(raw_data.issues, issue)


class TestCleanOutput:
    def test_no_duplicates(self, clean_data):
        assert clean_data.orders["order_id"].is_unique
        assert not clean_data.items.duplicated(["order_id", "line"]).any()
        assert clean_data.customers["email"].is_unique

    def test_referential_integrity(self, clean_data):
        assert clean_data.items["order_id"].isin(clean_data.orders["order_id"]).all()
        assert clean_data.orders["order_id"].isin(clean_data.items["order_id"]).all()
        assert clean_data.items["sku"].isin(clean_data.products["sku"]).all()
        assert clean_data.orders["store_id"].isin(clean_data.stores["store_id"]).all()
        known = clean_data.orders["customer_id"].dropna()
        assert known.isin(clean_data.customers["customer_id"]).all()

    def test_values_in_valid_range(self, clean_data):
        items = clean_data.items
        assert items["quantity"].between(1, MAX_QUANTITY).all()
        assert (items["unit_price"] > 0).all()
        assert items["unit_price"].notna().all()

    def test_categories_are_canonical(self, clean_data):
        assert "Eletronica" not in set(clean_data.products["category"])
        assert clean_data.products["category"].nunique() == 6

    def test_duplicate_customer_purchases_are_merged(self, clean_data):
        # nenhuma encomenda aponta para um registo de cliente que foi fundido
        assert (
            clean_data.orders["customer_id"]
            .dropna()
            .isin(clean_data.customers["customer_id"])
            .all()
        )
        assert clean_data.report.rows_for("Cliente em registo duplicado") > 0

    def test_report_accounts_for_every_removed_row(self, clean_data):
        counts = clean_data.report.counts_frame().set_index("table")
        removed = counts.loc["orders", "raw"] - counts.loc["orders", "clean"]
        report = clean_data.report
        assert removed == (
            report.rows_for("Encomenda duplicada")
            + report.rows_for("Mesmo número de encomenda com dados diferentes")
            + report.rows_for("Data ilegível")
            + report.rows_for("Loja desconhecida")
            + report.rows_for("Encomenda sem linhas válidas")
        )
