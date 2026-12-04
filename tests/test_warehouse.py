import pytest


def scalar(con, sql):
    return con.execute(sql).fetchone()[0]


def test_all_models_created(warehouse_con):
    tables = {r[0] for r in warehouse_con.execute("SHOW TABLES").fetchall()}
    expected = {
        "dim_date",
        "dim_store",
        "dim_product",
        "dim_customer",
        "fct_sales",
        "mart_daily_sales",
        "mart_customer_rfm",
        "mart_product_performance",
        "mart_cohorts",
        "dq_checks",
        "dq_row_counts",
        "pipeline_runs",
    }
    assert expected <= tables


def test_fact_matches_clean_data(warehouse_con, clean_data):
    items = clean_data.items
    expected = (items["quantity"] * items["unit_price"]).sum()
    assert scalar(warehouse_con, "SELECT sum(net_amount) FROM fct_sales") == pytest.approx(
        expected, rel=1e-6
    )
    assert scalar(warehouse_con, "SELECT count(*) FROM fct_sales") == len(items)


def test_fact_amounts_are_consistent(warehouse_con):
    bad = scalar(
        warehouse_con,
        """
        SELECT count(*) FROM fct_sales
        WHERE abs(gross_amount - net_amount - discount_amount) > 0.02
           OR abs(net_amount - cost_amount - margin_amount) > 0.02
        """,
    )
    assert bad == 0


def test_daily_mart_reconciles_with_fact(warehouse_con):
    fact = scalar(warehouse_con, "SELECT sum(net_amount) FROM fct_sales")
    mart = scalar(warehouse_con, "SELECT sum(net_amount) FROM mart_daily_sales")
    assert mart == pytest.approx(fact, abs=1.0)


def test_dim_date_is_continuous(warehouse_con):
    days, span = warehouse_con.execute(
        "SELECT count(*), date_diff('day', min(date), max(date)) + 1 FROM dim_date"
    ).fetchone()
    assert days == span


def test_rfm_counts_every_identified_order(warehouse_con):
    orders = scalar(
        warehouse_con,
        "SELECT count(DISTINCT order_id) FROM fct_sales WHERE customer_id IS NOT NULL",
    )
    assert scalar(warehouse_con, "SELECT sum(frequency) FROM mart_customer_rfm") == orders
    assert scalar(warehouse_con, "SELECT min(recency_days) FROM mart_customer_rfm") == 0


def test_cohort_month_zero_is_full_retention(warehouse_con):
    values = warehouse_con.execute(
        "SELECT DISTINCT retention FROM mart_cohorts WHERE months_since_first = 0"
    ).fetchall()
    assert values == [(1.0,)]


def test_product_shares_sum_to_one_per_category(warehouse_con):
    rows = warehouse_con.execute(
        "SELECT category, sum(category_share) FROM mart_product_performance GROUP BY 1"
    ).fetchall()
    assert len(rows) == 6
    for _, total in rows:
        assert total == pytest.approx(1.0, abs=1e-3)


def test_no_email_in_warehouse(warehouse_con):
    columns = warehouse_con.execute(
        "SELECT column_name FROM information_schema.columns WHERE table_name = 'dim_customer'"
    ).fetchall()
    assert ("email",) not in columns
