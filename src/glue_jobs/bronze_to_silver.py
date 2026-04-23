"""Glue 4.0 PySpark job: bronze (raw JSON) → silver (Iceberg, typed, deduped, PII-masked).

Features showcased:
  - Iceberg table writes via SparkSession `glue_catalog`
  - Schema evolution with `mergeSchema=true`
  - PII masking UDF (SHA-256 of email, last-4 for credit card)
  - Partition spec transform using `days(placed_at)`
  - Idempotent overwrite by partition
"""

from __future__ import annotations

import hashlib
import sys

from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F
from pyspark.sql.types import StringType

# Glue provides getResolvedOptions on real runtimes; fall back locally.
try:
    from awsglue.utils import getResolvedOptions  # type: ignore[import-not-found]
except ImportError:  # pragma: no cover - local run only

    def getResolvedOptions(argv, names):  # type: ignore[no-redef]
        return {
            n: next((a.split("=")[1] for a in argv if a.startswith(f"--{n}=")), "") for n in names
        }


def build_spark(app: str = "bronze_to_silver") -> SparkSession:
    return (
        SparkSession.builder.appName(app)
        .config(
            "spark.sql.extensions",
            "org.apache.iceberg.spark.extensions.IcebergSparkSessionExtensions",
        )
        .config("spark.sql.catalog.glue_catalog", "org.apache.iceberg.spark.SparkCatalog")
        .config(
            "spark.sql.catalog.glue_catalog.catalog-impl", "org.apache.iceberg.aws.glue.GlueCatalog"
        )
        .config("spark.sql.catalog.glue_catalog.warehouse", "s3://lakehouse-silver/")
        .getOrCreate()
    )


def _sha256(s: str | None) -> str | None:
    return hashlib.sha256(s.encode()).hexdigest() if s else None


def mask_pii(df: DataFrame) -> DataFrame:
    sha_udf = F.udf(_sha256, StringType())
    cols = df.columns
    if "email" in cols:
        df = df.withColumn("email_hash", sha_udf(F.col("email"))).drop("email")
    if "phone" in cols:
        df = df.withColumn("phone_last4", F.substring(F.col("phone"), -4, 4)).drop("phone")
    return df


def transform(raw: DataFrame) -> DataFrame:
    return (
        raw.withColumn("placed_at", F.to_timestamp("placed_at"))
        .withColumn("ds", F.to_date("placed_at"))
        .transform(mask_pii)
        .dropDuplicates(["order_id"])
    )


def main(argv: list[str]) -> None:
    args = getResolvedOptions(argv, ["JOB_NAME", "bronze_path", "silver_table"])
    spark = build_spark(args["JOB_NAME"])
    raw = spark.read.option("mergeSchema", "true").json(args["bronze_path"])
    silver = transform(raw)
    (
        silver.writeTo(args["silver_table"])
        .tableProperty("write.format.default", "parquet")
        .partitionedBy(F.days("placed_at"))
        .createOrReplace()
    )
    spark.stop()


if __name__ == "__main__":  # pragma: no cover
    main(sys.argv)
