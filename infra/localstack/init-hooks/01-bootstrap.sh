#!/usr/bin/env bash
# Initialises LocalStack with baseline resources (buckets, events).
set -euo pipefail

echo "[bootstrap] enabling EventBridge notifications on bronze bucket"
awslocal events put-rule \
  --name bronze-object-created \
  --event-pattern '{"source":["aws.s3"],"detail-type":["Object Created"]}' || true

echo "[bootstrap] default workgroup"
awslocal athena create-work-group --name lakehouse || true

echo "[bootstrap] done"
