resource "aws_sns_topic" "cdc" {
  name = "${var.project}-cdc-events"
  tags = var.tags
}

resource "aws_sns_topic" "pipeline" {
  name = "${var.project}-pipeline-notifications"
  tags = var.tags
}
