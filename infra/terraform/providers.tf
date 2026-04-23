terraform {
  required_version = ">= 1.7"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.50"
    }
    archive = {
      source  = "hashicorp/archive"
      version = "~> 2.4"
    }
  }
}

provider "aws" {
  region                      = var.aws_region
  access_key                  = var.is_local ? "test" : null
  secret_key                  = var.is_local ? "test" : null
  s3_use_path_style           = var.is_local
  skip_credentials_validation = var.is_local
  skip_metadata_api_check     = var.is_local
  skip_requesting_account_id  = var.is_local

  dynamic "endpoints" {
    for_each = var.is_local ? [1] : []
    content {
      s3             = var.localstack_endpoint
      lambda         = var.localstack_endpoint
      iam            = var.localstack_endpoint
      sts            = var.localstack_endpoint
      sqs            = var.localstack_endpoint
      sns            = var.localstack_endpoint
      dynamodb       = var.localstack_endpoint
      stepfunctions  = var.localstack_endpoint
      glue           = var.localstack_endpoint
      athena         = var.localstack_endpoint
      kinesis        = var.localstack_endpoint
      firehose       = var.localstack_endpoint
      secretsmanager = var.localstack_endpoint
      events         = var.localstack_endpoint
      scheduler      = var.localstack_endpoint
      apigateway     = var.localstack_endpoint
      logs           = var.localstack_endpoint
    }
  }
}
