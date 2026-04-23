resource "aws_secretsmanager_secret" "hmac" {
  name                    = "${var.project}/api/hmac"
  description             = "HMAC signing key for API Gateway ingest"
  recovery_window_in_days = 0
  tags                    = var.tags
}

resource "aws_secretsmanager_secret_version" "hmac" {
  secret_id     = aws_secretsmanager_secret.hmac.id
  secret_string = jsonencode({ hmac_key = "replace-me-local-only" })
}

resource "aws_secretsmanager_secret" "redshift" {
  name                    = "${var.project}/redshift/credentials"
  recovery_window_in_days = 0
  tags                    = var.tags
}

resource "aws_secretsmanager_secret_version" "redshift" {
  secret_id = aws_secretsmanager_secret.redshift.id
  secret_string = jsonencode({
    username = "lakehouse_rw"
    password = "change-me-local-only"
    host     = "postgres"
    port     = 5432
    dbname   = "lakehouse"
  })
}
