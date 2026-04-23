"""Lambda handler: validate S3 bronze objects via EventBridge S3:ObjectCreated events.

Flow:
  1. Parse EventBridge detail for bucket + key.
  2. Fetch object, validate JSON against Pydantic schema.
  3. On success: send SQS message to validation queue (starts SFN via sqs_batch_processor).
  4. On failure: send to DLQ with `reason` attribute for forensic analysis.
"""

from __future__ import annotations

import json
import os
from typing import Any

import boto3
from pydantic import ValidationError

from src.lambdas.common.logger import get_logger
from src.lambdas.common.schemas import OrderEvent

log = get_logger(__name__)


def _endpoint() -> str | None:
    return os.environ.get("AWS_ENDPOINT_URL")


def _sqs():
    return boto3.client("sqs", endpoint_url=_endpoint())


def _s3():
    return boto3.client("s3", endpoint_url=_endpoint())


def handler(event: dict[str, Any], context: Any = None) -> dict[str, Any]:
    detail = event.get("detail") or event
    bucket = detail.get("bucket", {}).get("name") or detail.get("bucket")
    key = detail.get("object", {}).get("key") or detail.get("key")
    if not bucket or not key:
        log.error("missing bucket/key in event", extra={"event": event})
        return {"status": "rejected", "reason": "missing_bucket_or_key"}

    queue_url = os.environ["VALIDATION_QUEUE_URL"]
    dlq_url = os.environ["DLQ_URL"]

    try:
        body = _s3().get_object(Bucket=bucket, Key=key)["Body"].read()
        payload = json.loads(body)
        order = OrderEvent.model_validate(payload)
    except (ValidationError, json.JSONDecodeError, KeyError) as e:
        log.warning("validation failed", extra={"key": key, "error": str(e)})
        _sqs().send_message(
            QueueUrl=dlq_url,
            MessageBody=json.dumps({"bucket": bucket, "key": key, "reason": type(e).__name__}),
            MessageAttributes={
                "reason": {"DataType": "String", "StringValue": type(e).__name__},
            },
        )
        return {"status": "invalid", "reason": type(e).__name__}

    msg = {
        "batch_ref": key,
        "bucket": bucket,
        "record_count": 1,
        "bronze_prefix": key.rsplit("/", 1)[0],
        "total": str(order.total()),
        "country": order.country,
    }
    _sqs().send_message(QueueUrl=queue_url, MessageBody=json.dumps(msg))
    log.info("validated and enqueued", extra={"key": key, "country": order.country})
    return {"status": "valid", "batch_ref": key}
