variable "aws_region" {
  type    = string
  default = "us-east-1"
}

variable "is_local" {
  type        = bool
  default     = true
  description = "Target LocalStack when true; real AWS when false."
}

variable "localstack_endpoint" {
  type    = string
  default = "http://localhost:4566"
}

variable "project" {
  type    = string
  default = "lakehouse"
}

variable "env" {
  type    = string
  default = "dev"
}

variable "tags" {
  type = map(string)
  default = {
    ManagedBy = "terraform"
    Repo      = "aws-serverless-lakehouse-lakeformation"
  }
}
