"""Glue 4.0 PySpark job: Iceberg maintenance — compaction, snapshot expiry, orphan cleanup."""

from __future__ import annotations

import sys

from pyspark.sql import SparkSession

try:
    from awsglue.utils import getResolvedOptions  # type: ignore[import-not-found]
except ImportError:  # pragma: no cover

    def getResolvedOptions(argv, names):  # type: ignore[no-redef]
        return {
            n: next((a.split("=")[1] for a in argv if a.startswith(f"--{n}=")), "") for n in names
        }


def build_spark() -> SparkSession:
    return (
        SparkSession.builder.appName("iceberg_compaction")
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


def maintain(spark: SparkSession, table: str, retain_snapshots: int = 7) -> None:
    spark.sql(
        f"CALL glue_catalog.system.rewrite_data_files(table => '{table}', "
        "options => map('target-file-size-bytes', '134217728', "
        "'min-input-files', '5'))"
    )
    spark.sql(
        f"CALL glue_catalog.system.expire_snapshots(table => '{table}', "
        f"retain_last => {retain_snapshots})"
    )
    spark.sql(f"CALL glue_catalog.system.remove_orphan_files(table => '{table}')")
    spark.sql(f"CALL glue_catalog.system.rewrite_manifests(table => '{table}')")


def main(argv: list[str]) -> None:
    args = getResolvedOptions(argv, ["JOB_NAME", "tables"])
    spark = build_spark()
    for t in args["tables"].split(","):
        maintain(spark, t.strip())
    spark.stop()


if __name__ == "__main__":  # pragma: no cover
    main(sys.argv)
