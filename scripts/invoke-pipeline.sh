#!/usr/bin/env bash
set -euo pipefail

SM_ARN=$(awslocal stepfunctions list-state-machines \
  --query "stateMachines[?name=='lakehouse-ingestion-pipeline'].stateMachineArn | [0]" \
  --output text)

awslocal stepfunctions start-execution \
  --state-machine-arn "$SM_ARN" \
  --input '{"batch_ref":"manual-1","bronze_prefix":"s3://lakehouse-bronze/bronze/orders/","record_count":1,"partitions":["manual-1"],"notification_topic":"arn:aws:sns:us-east-1:000000000000:lakehouse-pipeline-notifications"}'
