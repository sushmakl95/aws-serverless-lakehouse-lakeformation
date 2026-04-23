resource "aws_dynamodb_table" "orders" {
  name             = "${var.project}-orders"
  billing_mode     = "PAY_PER_REQUEST"
  hash_key         = "order_id"
  stream_enabled   = true
  stream_view_type = "NEW_AND_OLD_IMAGES"

  attribute {
    name = "order_id"
    type = "S"
  }

  point_in_time_recovery {
    enabled = true
  }

  tags = var.tags
}

resource "aws_dynamodb_table" "dedup" {
  name         = "${var.project}-kinesis-dedup"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "record_hash"

  attribute {
    name = "record_hash"
    type = "S"
  }

  ttl {
    attribute_name = "ttl"
    enabled        = true
  }

  tags = var.tags
}
