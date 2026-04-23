"""Lambda handler: EventBridge scheduled trigger for daily backfill."""

from __future__ import annotations

import json
import os
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import boto3

from src.lambdas.common.logger import get_logger

log = get_logger(__name__)


def _endpoint() -> str | None:
    return os.environ.get("AWS_ENDPOINT_URL")


def _sfn():
    return boto3.client("stepfunctions", endpoint_url=_endpoint())


def handler(event: dict[str, Any], context: Any = None) -> dict[str, Any]:
    """
    EventBridge invokes this on a cron schedule. Kicks off a backfill SFN
    covering [now - lookback_days, now).
    """
    backfill_arn = os.environ["BACKFILL_STATE_MACHINE_ARN"]
    lookback_days = int(os.environ.get("LOOKBACK_DAYS", "1"))
    end = datetime.now(UTC).date()
    start = end - timedelta(days=lookback_days)

    dates = [(start + timedelta(days=i)).isoformat() for i in range(lookback_days)]
    exec_name = f"sched-{uuid.uuid4().hex[:10]}"
    _sfn().start_execution(
        stateMachineArn=backfill_arn,
        name=exec_name,
        input=json.dumps({"dates": dates, "triggered_by": "eventbridge"}),
    )
    log.info("scheduled_backfill_started", extra={"exec_name": exec_name, "dates": dates})
    return {"exec_name": exec_name, "dates_covered": len(dates)}
