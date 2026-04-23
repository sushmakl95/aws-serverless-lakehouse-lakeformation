locals {
  buckets = [
    "bronze",
    "silver",
    "gold",
    "athena-results",
    "firehose-dest",
    "glue-scripts",
  ]
}

resource "aws_s3_bucket" "layers" {
  for_each = toset(local.buckets)
  bucket   = "${var.project}-${each.key}"
  tags     = var.tags
}

resource "aws_s3_bucket_versioning" "layers" {
  for_each = aws_s3_bucket.layers
  bucket   = each.value.id
  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_lifecycle_configuration" "bronze" {
  bucket = aws_s3_bucket.layers["bronze"].id
  rule {
    id     = "expire-old-objects"
    status = "Enabled"
    filter {
      prefix = "bronze/"
    }
    expiration {
      days = 90
    }
    noncurrent_version_expiration {
      noncurrent_days = 30
    }
  }
}

resource "aws_s3_bucket_server_side_encryption_configuration" "layers" {
  for_each = aws_s3_bucket.layers
  bucket   = each.value.id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}
