locals {
  lambdas = {
    api_gateway_ingest = {
      handler = "src.lambdas.api_gateway_ingest.handler.handler"
      memory  = 512
      timeout = 10
    }
    s3_event_validator = {
      handler = "src.lambdas.s3_event_validator.handler.handler"
      memory  = 512
      timeout = 30
    }
    sqs_batch_processor = {
      handler = "src.lambdas.sqs_batch_processor.handler.handler"
      memory  = 256
      timeout = 60
    }
    ddb_stream_router = {
      handler = "src.lambdas.ddb_stream_router.handler.handler"
      memory  = 512
      timeout = 30
    }
    kinesis_consumer = {
      handler = "src.lambdas.kinesis_consumer.handler.handler"
      memory  = 512
      timeout = 60
    }
    eventbridge_scheduler = {
      handler = "src.lambdas.eventbridge_scheduler.handler.handler"
      memory  = 256
      timeout = 30
    }
  }
}

data "archive_file" "lambda_zip" {
  for_each    = local.lambdas
  type        = "zip"
  source_dir  = "${path.module}/../../src"
  output_path = "${path.module}/build/${each.key}.zip"
}

resource "aws_lambda_function" "fn" {
  for_each         = local.lambdas
  function_name    = "${var.project}-${each.key}"
  role             = aws_iam_role.lambda_exec.arn
  handler          = each.value.handler
  runtime          = "python3.11"
  memory_size      = each.value.memory
  timeout          = each.value.timeout
  filename         = data.archive_file.lambda_zip[each.key].output_path
  source_code_hash = data.archive_file.lambda_zip[each.key].output_base64sha256

  environment {
    variables = {
      LOG_LEVEL                  = "INFO"
      BRONZE_BUCKET              = aws_s3_bucket.layers["bronze"].bucket
      VALIDATION_QUEUE_URL       = aws_sqs_queue.validation.url
      DLQ_URL                    = aws_sqs_queue.dlq.url
      STATE_MACHINE_ARN          = aws_sfn_state_machine.ingestion.arn
      BACKFILL_STATE_MACHINE_ARN = aws_sfn_state_machine.backfill.arn
      CDC_TOPIC_ARN              = aws_sns_topic.cdc.arn
      DEDUP_TABLE                = aws_dynamodb_table.dedup.name
      FIREHOSE_NAME              = aws_kinesis_firehose_delivery_stream.orders.name
      HMAC_SECRET_ID             = aws_secretsmanager_secret.hmac.name
    }
  }
  tags = var.tags
}

resource "aws_lambda_event_source_mapping" "sqs_to_sfn" {
  event_source_arn                   = aws_sqs_queue.validation.arn
  function_name                      = aws_lambda_function.fn["sqs_batch_processor"].arn
  batch_size                         = 10
  maximum_batching_window_in_seconds = 5
  function_response_types            = ["ReportBatchItemFailures"]
}

resource "aws_lambda_event_source_mapping" "ddb_stream" {
  event_source_arn               = aws_dynamodb_table.orders.stream_arn
  function_name                  = aws_lambda_function.fn["ddb_stream_router"].arn
  starting_position              = "LATEST"
  batch_size                     = 100
  bisect_batch_on_function_error = true
}

resource "aws_lambda_event_source_mapping" "kinesis" {
  event_source_arn              = aws_kinesis_stream.orders.arn
  function_name                 = aws_lambda_function.fn["kinesis_consumer"].arn
  starting_position             = "LATEST"
  batch_size                    = 100
  parallelization_factor        = 2
  maximum_record_age_in_seconds = 3600
}
