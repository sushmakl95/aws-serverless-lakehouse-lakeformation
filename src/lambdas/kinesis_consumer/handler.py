"""Lambda handler: Kinesis consumer with idempotency via DynamoDB conditional put.

On duplicate records (same hash seen in dedup table), the record is skipped.
Otherwise forwarded to Firehose for bronze landing.
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
from typing import Any

import boto3
from botocore.exceptions import ClientError

from src.lambdas.common.logger import get_logger

log = get_logger(__name__)


def _endpoint() -> str | None:
    return os.environ.get("AWS_ENDPOINT_URL")


def _ddb():
    return boto3.client("dynamodb", endpoint_url=_endpoint())


def _firehose():
    return boto3.client("firehose", endpoint_url=_endpoint())


def _hash(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _is_new(table: str, record_hash: str) -> bool:
    try:
        _ddb().put_item(
            TableName=table,
            Item={"record_hash": {"S": record_hash}, "ttl": {"N": "86400"}},
            ConditionExpression="attribute_not_exists(record_hash)",
        )
        return True
    except ClientError as e:
        if e.response["Error"]["Code"] == "ConditionalCheckFailedException":
            return False
        raise


def handler(event: dict[str, Any], context: Any = None) -> dict[str, Any]:
    dedup_table = os.environ["DEDUP_TABLE"]
    firehose_name = os.environ["FIREHOSE_NAME"]
    forwarded, duplicates, failed = 0, 0, []

    batch: list[dict[str, bytes]] = []
    for rec in event.get("Records", []):
        raw = base64.b64decode(rec["kinesis"]["data"])
        rh = _hash(raw)
        if not _is_new(dedup_table, rh):
            duplicates += 1
            continue
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            failed.append({"itemIdentifier": rec.get("eventID", "unknown")})
            continue
        enriched = {**parsed, "_record_hash": rh, "_partition_key": rec["kinesis"]["partitionKey"]}
        batch.append({"Data": (json.dumps(enriched) + "\n").encode()})
        forwarded += 1

    if batch:
        _firehose().put_record_batch(DeliveryStreamName=firehose_name, Records=batch)

    return {"forwarded": forwarded, "duplicates": duplicates, "batchItemFailures": failed}
