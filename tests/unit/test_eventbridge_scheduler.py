from __future__ import annotations

import json

import boto3

from src.lambdas.eventbridge_scheduler.handler import handler


def test_scheduler_starts_backfill(monkeypatch, aws):
    sfn = boto3.client("stepfunctions", region_name="us-east-1")
    iam = boto3.client("iam")
    role = iam.create_role(
        RoleName="sfn-backfill",
        AssumeRolePolicyDocument=json.dumps(
            {
                "Version": "2012-10-17",
                "Statement": [
                    {
                        "Effect": "Allow",
                        "Principal": {"Service": "states.amazonaws.com"},
                        "Action": "sts:AssumeRole",
                    }
                ],
            }
        ),
    )["Role"]["Arn"]
    sm = sfn.create_state_machine(
        name="backfill",
        definition=json.dumps({"StartAt": "X", "States": {"X": {"Type": "Pass", "End": True}}}),
        roleArn=role,
    )
    monkeypatch.setenv("BACKFILL_STATE_MACHINE_ARN", sm["stateMachineArn"])
    monkeypatch.setenv("LOOKBACK_DAYS", "3")

    out = handler({})
    assert out["dates_covered"] == 3
    execs = sfn.list_executions(stateMachineArn=sm["stateMachineArn"])["executions"]
    assert len(execs) == 1
