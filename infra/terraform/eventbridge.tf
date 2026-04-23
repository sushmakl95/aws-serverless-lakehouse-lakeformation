resource "aws_cloudwatch_event_bus" "lakehouse" {
  name = "${var.project}-bus"
  tags = var.tags
}

resource "aws_cloudwatch_event_rule" "s3_object_created" {
  name           = "${var.project}-s3-object-created"
  event_bus_name = "default"
  event_pattern = jsonencode({
    source      = ["aws.s3"]
    detail-type = ["Object Created"]
    detail = {
      bucket = {
        name = [aws_s3_bucket.layers["bronze"].bucket]
      }
    }
  })
  tags = var.tags
}

resource "aws_cloudwatch_event_target" "validate_lambda" {
  rule           = aws_cloudwatch_event_rule.s3_object_created.name
  event_bus_name = "default"
  target_id      = "validate-lambda"
  arn            = aws_lambda_function.fn["s3_event_validator"].arn
}

resource "aws_lambda_permission" "allow_eventbridge" {
  statement_id  = "AllowEventBridge"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.fn["s3_event_validator"].function_name
  principal     = "events.amazonaws.com"
  source_arn    = aws_cloudwatch_event_rule.s3_object_created.arn
}

resource "aws_cloudwatch_event_rule" "daily_backfill" {
  name                = "${var.project}-daily-backfill"
  schedule_expression = "cron(0 3 * * ? *)"
  tags                = var.tags
}

resource "aws_cloudwatch_event_target" "scheduler_lambda" {
  rule      = aws_cloudwatch_event_rule.daily_backfill.name
  target_id = "scheduler-lambda"
  arn       = aws_lambda_function.fn["eventbridge_scheduler"].arn
}

resource "aws_lambda_permission" "allow_scheduled" {
  statement_id  = "AllowScheduledEventBridge"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.fn["eventbridge_scheduler"].function_name
  principal     = "events.amazonaws.com"
  source_arn    = aws_cloudwatch_event_rule.daily_backfill.arn
}
