#!/usr/bin/env bash
set -euo pipefail

BUCKET="lakehouse-bronze"
SAMPLE="data/samples/orders_sample.json"

awslocal s3 cp "$SAMPLE" "s3://$BUCKET/bronze/orders/ds=$(date +%F)/source=web/hour=$(date +%H)/seed.json"
echo "Seeded $SAMPLE -> s3://$BUCKET/..."
