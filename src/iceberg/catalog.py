"""Iceberg catalog helpers used by both Glue jobs and Lambdas (small footprint operations)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class TableRef:
    database: str
    name: str

    @property
    def fqn(self) -> str:
        return f"glue_catalog.{self.database}.{self.name}"


SILVER_ORDERS = TableRef(database="silver", name="orders")
GOLD_ORDERS_DAILY = TableRef(database="gold", name="orders_daily")
GOLD_CUSTOMERS_SCD2 = TableRef(database="gold", name="customers_scd2")


def snapshot_rollback_sql(table: TableRef, snapshot_id: int) -> str:
    return f"ALTER TABLE {table.fqn} ROLLBACK TO SNAPSHOT {snapshot_id}"


def zorder_sql(table: TableRef, cols: list[str]) -> str:
    col_list = ", ".join(cols)
    return (
        f"CALL glue_catalog.system.rewrite_data_files("
        f"table => '{table.database}.{table.name}', "
        f"strategy => 'sort', "
        f"sort_order => 'zorder({col_list})')"
    )
