from __future__ import annotations

import json

import boto3

from src.lambdas.sqs_batch_processor.handler import handler


def test_starts_sfn_per_message(monkeypatch, aws):
    sfn = boto3.client("stepfunctions", region_name="us-east-1")
    iam = boto3.client("iam")
    role = iam.create_role(
        RoleName="sfn-exec",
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
        name="ingestion",
        definition=json.dumps({"StartAt": "X", "States": {"X": {"Type": "Pass", "End": True}}}),
        roleArn=role,
    )
    monkeypatch.setenv("STATE_MACHINE_ARN", sm["stateMachineArn"])

    event = {
        "Records": [
            {"messageId": "1", "body": json.dumps({"batch_ref": "a"})},
            {"messageId": "2", "body": json.dumps({"batch_ref": "b"})},
        ]
    }
    out = handler(event)
    assert out == {"batchItemFailures": []}
    execs = sfn.list_executions(stateMachineArn=sm["stateMachineArn"])["executions"]
    assert len(execs) == 2


def test_bad_body_reported_as_failure(monkeypatch, aws):
    monkeypatch.setenv("STATE_MACHINE_ARN", "arn:aws:states:us-east-1:123456789012:stateMachine:x")
    event = {"Records": [{"messageId": "bad", "body": "not-json"}]}
    out = handler(event)
    assert out["batchItemFailures"] == [{"itemIdentifier": "bad"}]
