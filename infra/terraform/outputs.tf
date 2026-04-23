output "bronze_bucket" {
  value = aws_s3_bucket.layers["bronze"].bucket
}

output "ingestion_state_machine_arn" {
  value = aws_sfn_state_machine.ingestion.arn
}

output "backfill_state_machine_arn" {
  value = aws_sfn_state_machine.backfill.arn
}

output "kinesis_stream_name" {
  value = aws_kinesis_stream.orders.name
}

output "cdc_topic_arn" {
  value = aws_sns_topic.cdc.arn
}
