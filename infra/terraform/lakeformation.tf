# Lake Formation governance resources.
# NOTE: LocalStack Community has partial LF support; for production these resources
# apply verbatim. For local runs a sync script (scripts/apply-lakeformation.sh)
# projects the same manifest to IAM + bucket policies.

resource "aws_lakeformation_resource" "bronze" {
  arn      = aws_s3_bucket.layers["bronze"].arn
  role_arn = aws_iam_role.glue_exec.arn
}

resource "aws_lakeformation_resource" "silver" {
  arn      = aws_s3_bucket.layers["silver"].arn
  role_arn = aws_iam_role.glue_exec.arn
}

resource "aws_lakeformation_resource" "gold" {
  arn      = aws_s3_bucket.layers["gold"].arn
  role_arn = aws_iam_role.glue_exec.arn
}

resource "aws_lakeformation_lf_tag" "classification" {
  key    = "Classification"
  values = ["Public", "Internal", "Confidential", "PII"]
}

resource "aws_lakeformation_lf_tag" "domain" {
  key    = "Domain"
  values = ["sales", "finance", "ops"]
}

resource "aws_lakeformation_lf_tag" "env" {
  key    = "Env"
  values = ["dev", "staging", "prod"]
}
