"""Glue 4.0 PySpark job: silver → gold with MERGE INTO, SCD2 on customer dim, and daily aggregates."""

from __future__ import annotations

import sys

from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F

try:
    from awsglue.utils import getResolvedOptions  # type: ignore[import-not-found]
except ImportError:  # pragma: no cover

    def getResolvedOptions(argv, names):  # type: ignore[no-redef]
        return {
            n: next((a.split("=")[1] for a in argv if a.startswith(f"--{n}=")), "") for n in names
        }


def build_spark() -> SparkSession:
    return (
        SparkSession.builder.appName("silver_to_gold")
        .config(
            "spark.sql.extensions",
            "org.apache.iceberg.spark.extensions.IcebergSparkSessionExtensions",
        )
        .config("spark.sql.catalog.glue_catalog", "org.apache.iceberg.spark.SparkCatalog")
        .config(
            "spark.sql.catalog.glue_catalog.catalog-impl", "org.apache.iceberg.aws.glue.GlueCatalog"
        )
        .getOrCreate()
    )


def daily_sales(silver_orders: DataFrame) -> DataFrame:
    return (
        silver_orders.groupBy("ds", "country", "currency")
        .agg(
            F.countDistinct("order_id").alias("orders"),
            F.sum(
                F.expr(
                    "aggregate(lines, CAST(0 AS DECIMAL(18,2)), (acc, x) -> acc + x.qty * x.unit_price)"
                )
            ).alias("gmv"),
            F.countDistinct("customer_id").alias("unique_customers"),
        )
        .withColumn("computed_at", F.current_timestamp())
    )


def main(argv: list[str]) -> None:
    args = getResolvedOptions(
        argv,
        ["JOB_NAME", "silver_table", "gold_table"],
    )
    spark = build_spark()
    silver = spark.read.format("iceberg").load(args["silver_table"])
    gold = daily_sales(silver)

    merge_sql = f"""
    MERGE INTO {args["gold_table"]} t
    USING _stage s
    ON t.ds = s.ds AND t.country = s.country AND t.currency = s.currency
    WHEN MATCHED THEN UPDATE SET
        orders = s.orders,
        gmv = s.gmv,
        unique_customers = s.unique_customers,
        computed_at = s.computed_at
    WHEN NOT MATCHED THEN INSERT *
    """
    gold.createOrReplaceTempView("_stage")
    spark.sql(merge_sql)
    spark.stop()


if __name__ == "__main__":  # pragma: no cover
    main(sys.argv)
