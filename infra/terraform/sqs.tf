resource "aws_sqs_queue" "dlq" {
  name                       = "${var.project}-validation-dlq"
  message_retention_seconds  = 1209600
  visibility_timeout_seconds = 60
  tags                       = var.tags
}

resource "aws_sqs_queue" "validation" {
  name                       = "${var.project}-validation"
  visibility_timeout_seconds = 90
  message_retention_seconds  = 345600
  redrive_policy = jsonencode({
    deadLetterTargetArn = aws_sqs_queue.dlq.arn
    maxReceiveCount     = 5
  })
  tags = var.tags
}
