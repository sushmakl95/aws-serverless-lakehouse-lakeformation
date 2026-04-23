"""Lambda handler: API Gateway REST ingestion.

Flow:
  1. Validate HMAC signature using a secret from Secrets Manager (cached).
  2. Validate payload against Pydantic schema.
  3. Write raw JSON to S3 bronze partitioned by ds/source/hour.
  4. Return 202 with job_id for async processing downstream.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import uuid
from datetime import UTC, datetime
from typing import Any

import boto3
from pydantic import ValidationError

from src.lambdas.common.logger import get_logger
from src.lambdas.common.schemas import OrderEvent
from src.lambdas.common.secrets import get_secret

log = get_logger(__name__)


def _endpoint() -> str | None:
    return os.environ.get("AWS_ENDPOINT_URL")


def _s3():
    return boto3.client("s3", endpoint_url=_endpoint())


def _response(status: int, body: dict[str, Any]) -> dict[str, Any]:
    return {
        "statusCode": status,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(body),
    }


def _verify_signature(body: str, signature: str, key: str) -> bool:
    computed = hmac.new(key.encode(), body.encode(), hashlib.sha256).hexdigest()
    return hmac.compare_digest(computed, signature)


def handler(event: dict[str, Any], context: Any = None) -> dict[str, Any]:
    bucket = os.environ["BRONZE_BUCKET"]
    secret_id = os.environ.get("HMAC_SECRET_ID", "api/hmac")
    raw_body = event.get("body") or "{}"
    headers = {k.lower(): v for k, v in (event.get("headers") or {}).items()}
    signature = headers.get("x-signature", "")

    secret = get_secret(secret_id)
    hmac_key = secret.get("hmac_key", "")
    if hmac_key and not _verify_signature(raw_body, signature, hmac_key):
        log.warning("hmac verification failed")
        return _response(401, {"error": "invalid_signature"})

    try:
        payload = json.loads(raw_body)
        order = OrderEvent.model_validate(payload)
    except (json.JSONDecodeError, ValidationError) as e:
        log.info("bad request", extra={"error": str(e)})
        return _response(400, {"error": "invalid_payload", "detail": str(e)})

    job_id = uuid.uuid4().hex
    now = datetime.now(UTC)
    key = f"bronze/orders/ds={now:%Y-%m-%d}/source={order.source}/" f"hour={now:%H}/{job_id}.json"
    _s3().put_object(
        Bucket=bucket,
        Key=key,
        Body=json.dumps(order.model_dump(mode="json")).encode(),
        ContentType="application/json",
    )
    log.info("ingested", extra={"job_id": job_id, "key": key, "country": order.country})
    return _response(202, {"job_id": job_id, "bronze_key": key})
