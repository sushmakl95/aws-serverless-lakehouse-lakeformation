"""Lambda handler: DynamoDB Streams CDC fan-out to S3 bronze + SNS."""

from __future__ import annotations

import json
import os
from datetime import UTC, datetime
from typing import Any

import boto3

from src.lambdas.common.logger import get_logger

log = get_logger(__name__)


def _endpoint() -> str | None:
    return os.environ.get("AWS_ENDPOINT_URL")


def _s3():
    return boto3.client("s3", endpoint_url=_endpoint())


def _sns():
    return boto3.client("sns", endpoint_url=_endpoint())


_OP = {"INSERT": "INSERT", "MODIFY": "MODIFY", "REMOVE": "REMOVE"}


def _unmarshal(ddb: dict[str, Any]) -> dict[str, Any]:
    """Convert DDB AttributeValue dicts into plain Python values (shallow)."""
    out: dict[str, Any] = {}
    for k, v in (ddb or {}).items():
        if "S" in v:
            out[k] = v["S"]
        elif "N" in v:
            out[k] = float(v["N"]) if "." in v["N"] else int(v["N"])
        elif "BOOL" in v:
            out[k] = v["BOOL"]
        elif "NULL" in v:
            out[k] = None
        else:
            out[k] = v
    return out


def handler(event: dict[str, Any], context: Any = None) -> dict[str, Any]:
    bucket = os.environ["BRONZE_BUCKET"]
    topic_arn = os.environ["CDC_TOPIC_ARN"]
    table = os.environ.get("SOURCE_TABLE", "orders")
    now = datetime.now(UTC)
    lines: list[str] = []
    sns_published = 0

    for rec in event.get("Records", []):
        op = _OP.get(rec.get("eventName", ""))
        if op is None:
            continue
        new_image = _unmarshal(rec.get("dynamodb", {}).get("NewImage", {}))
        old_image = _unmarshal(rec.get("dynamodb", {}).get("OldImage", {}))
        doc = {
            "table": table,
            "op": op,
            "new_image": new_image,
            "old_image": old_image,
            "ts": now.isoformat(),
        }
        lines.append(json.dumps(doc))
        _sns().publish(
            TopicArn=topic_arn,
            Message=json.dumps(doc),
            MessageAttributes={
                "op": {"DataType": "String", "StringValue": op},
                "table": {"DataType": "String", "StringValue": table},
            },
        )
        sns_published += 1

    if lines:
        key = (
            f"bronze/cdc/table={table}/ds={now:%Y-%m-%d}/hour={now:%H}/{now.timestamp():.0f}.jsonl"
        )
        _s3().put_object(Bucket=bucket, Key=key, Body="\n".join(lines).encode())
        log.info("cdc_batch_written", extra={"key": key, "count": len(lines)})

    return {"written": len(lines), "sns_published": sns_published}
