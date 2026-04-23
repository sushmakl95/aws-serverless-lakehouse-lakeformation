from __future__ import annotations

from src.iceberg.catalog import (
    GOLD_ORDERS_DAILY,
    SILVER_ORDERS,
    snapshot_rollback_sql,
    zorder_sql,
)


def test_fqn():
    assert SILVER_ORDERS.fqn == "glue_catalog.silver.orders"
    assert GOLD_ORDERS_DAILY.fqn == "glue_catalog.gold.orders_daily"


def test_rollback_sql():
    sql = snapshot_rollback_sql(SILVER_ORDERS, 12345)
    assert "ROLLBACK TO SNAPSHOT 12345" in sql
    assert SILVER_ORDERS.fqn in sql


def test_zorder_sql_contains_cols():
    sql = zorder_sql(GOLD_ORDERS_DAILY, ["country", "ds"])
    assert "zorder(country, ds)" in sql
    assert "gold.orders_daily" in sql
