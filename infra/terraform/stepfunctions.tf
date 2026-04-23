resource "aws_sfn_state_machine" "ingestion" {
  name       = "${var.project}-ingestion-pipeline"
  role_arn   = aws_iam_role.sfn_exec.arn
  type       = "STANDARD"
  definition = file("${path.module}/../../src/stepfunctions/ingestion_pipeline.asl.json")
  tags       = var.tags
}

resource "aws_sfn_state_machine" "backfill" {
  name       = "${var.project}-backfill-pipeline"
  role_arn   = aws_iam_role.sfn_exec.arn
  type       = "STANDARD"
  definition = file("${path.module}/../../src/stepfunctions/backfill_pipeline.asl.json")
  tags       = var.tags
}

resource "aws_sfn_state_machine" "compaction" {
  name       = "${var.project}-compaction-pipeline"
  role_arn   = aws_iam_role.sfn_exec.arn
  type       = "STANDARD"
  definition = file("${path.module}/../../src/stepfunctions/compaction_pipeline.asl.json")
  tags       = var.tags
}
