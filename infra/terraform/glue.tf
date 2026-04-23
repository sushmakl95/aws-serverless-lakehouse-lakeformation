resource "aws_glue_catalog_database" "bronze" {
  name = "bronze"
  tags = var.tags
}

resource "aws_glue_catalog_database" "silver" {
  name = "silver"
  tags = var.tags
}

resource "aws_glue_catalog_database" "gold" {
  name = "gold"
  tags = var.tags
}

locals {
  glue_jobs = {
    bronze_to_silver = "src/glue_jobs/bronze_to_silver.py"
    silver_to_gold   = "src/glue_jobs/silver_to_gold.py"
    compaction       = "src/glue_jobs/compaction.py"
  }
}

resource "aws_s3_object" "glue_scripts" {
  for_each = local.glue_jobs
  bucket   = aws_s3_bucket.layers["glue-scripts"].bucket
  key      = "scripts/${each.key}.py"
  source   = "${path.module}/../../${each.value}"
  etag     = filemd5("${path.module}/../../${each.value}")
}

resource "aws_glue_job" "jobs" {
  for_each          = local.glue_jobs
  name              = each.key
  role_arn          = aws_iam_role.glue_exec.arn
  glue_version      = "4.0"
  worker_type       = "G.1X"
  number_of_workers = 2
  timeout           = 60

  command {
    name            = "glueetl"
    script_location = "s3://${aws_s3_bucket.layers["glue-scripts"].bucket}/${aws_s3_object.glue_scripts[each.key].key}"
    python_version  = "3"
  }

  default_arguments = {
    "--job-language"                     = "python"
    "--enable-metrics"                   = "true"
    "--enable-continuous-cloudwatch-log" = "true"
    "--enable-glue-datacatalog"          = "true"
    "--conf"                             = "spark.sql.extensions=org.apache.iceberg.spark.extensions.IcebergSparkSessionExtensions"
  }

  tags = var.tags
}
