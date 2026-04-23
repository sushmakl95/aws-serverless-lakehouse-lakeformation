"""Lambda handler: SQS batch -> Step Functions execution.

Uses **partial batch response** (`batchItemFailures`) so only failed records are retried.
"""

from __future__ import annotations

import json
import os
import uuid
from typing import Any

import boto3

from src.lambdas.common.logger import get_logger

log = get_logger(__name__)


def _endpoint() -> str | None:
    return os.environ.get("AWS_ENDPOINT_URL")


def _sfn():
    return boto3.client("stepfunctions", endpoint_url=_endpoint())


def handler(event: dict[str, Any], context: Any = None) -> dict[str, Any]:
    state_machine_arn = os.environ["STATE_MACHINE_ARN"]
    records = event.get("Records", [])
    failures: list[dict[str, str]] = []

    for rec in records:
        msg_id = rec.get("messageId", "unknown")
        try:
            payload = json.loads(rec["body"])
            _sfn().start_execution(
                stateMachineArn=state_machine_arn,
                name=f"exec-{uuid.uuid4().hex[:12]}",
                input=json.dumps(payload),
            )
        except Exception as e:  # noqa: BLE001 — boto errors are varied; classify downstream
            log.error("failed to start execution", extra={"msg_id": msg_id, "error": str(e)})
            failures.append({"itemIdentifier": msg_id})

    return {"batchItemFailures": failures}
