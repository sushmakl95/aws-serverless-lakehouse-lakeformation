resource "aws_kinesis_stream" "orders" {
  name        = "${var.project}-orders"
  shard_count = 2

  retention_period = 48

  shard_level_metrics = [
    "IncomingBytes",
    "OutgoingBytes",
  ]

  stream_mode_details {
    stream_mode = "PROVISIONED"
  }

  tags = var.tags
}

resource "aws_kinesis_firehose_delivery_stream" "orders" {
  name        = "${var.project}-orders-firehose"
  destination = "extended_s3"

  extended_s3_configuration {
    role_arn            = aws_iam_role.glue_exec.arn
    bucket_arn          = aws_s3_bucket.layers["firehose-dest"].arn
    buffering_size      = 5
    buffering_interval  = 60
    compression_format  = "GZIP"
    prefix              = "bronze/orders/ds=!{timestamp:yyyy-MM-dd}/hour=!{timestamp:HH}/"
    error_output_prefix = "errors/!{firehose:error-output-type}/ds=!{timestamp:yyyy-MM-dd}/"
  }

  tags = var.tags
}
