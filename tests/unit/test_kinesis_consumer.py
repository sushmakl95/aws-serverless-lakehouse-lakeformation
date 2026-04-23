from __future__ import annotations

import base64
import json

import boto3

from src.lambdas.kinesis_consumer.handler import handler


def _kinesis_event(payload: dict, pk: str = "pk-1") -> dict:
    return {
        "Records": [
            {
                "eventID": "e1",
                "kinesis": {
                    "partitionKey": pk,
                    "data": base64.b64encode(json.dumps(payload).encode()).decode(),
                },
            }
        ]
    }


def test_first_record_forwarded_duplicate_skipped(monkeypatch, aws, dedup_table):
    firehose = boto3.client("firehose", region_name="us-east-1")
    s3 = boto3.client("s3")
    s3.create_bucket(Bucket="fh-dest")
    firehose.create_delivery_stream(
        DeliveryStreamName="orders-stream",
        S3DestinationConfiguration={
            "RoleARN": "arn:aws:iam::123456789012:role/firehose",
            "BucketARN": "arn:aws:s3:::fh-dest",
        },
    )
    monkeypatch.setenv("DEDUP_TABLE", dedup_table)
    monkeypatch.setenv("FIREHOSE_NAME", "orders-stream")

    payload = {"order_id": "o-1", "amount": 100}
    out1 = handler(_kinesis_event(payload))
    assert out1["forwarded"] == 1
    out2 = handler(_kinesis_event(payload))
    assert out2["duplicates"] == 1 and out2["forwarded"] == 0


def test_bad_json_recorded_as_failure(monkeypatch, aws, dedup_table):
    firehose = boto3.client("firehose", region_name="us-east-1")
    s3 = boto3.client("s3")
    s3.create_bucket(Bucket="fh-dest-2")
    firehose.create_delivery_stream(
        DeliveryStreamName="orders-stream-2",
        S3DestinationConfiguration={
            "RoleARN": "arn:aws:iam::123456789012:role/firehose",
            "BucketARN": "arn:aws:s3:::fh-dest-2",
        },
    )
    monkeypatch.setenv("DEDUP_TABLE", dedup_table)
    monkeypatch.setenv("FIREHOSE_NAME", "orders-stream-2")
    event = {
        "Records": [
            {
                "eventID": "bad",
                "kinesis": {
                    "partitionKey": "pk",
                    "data": base64.b64encode(b"not-json").decode(),
                },
            }
        ]
    }
    out = handler(event)
    assert out["batchItemFailures"] == [{"itemIdentifier": "bad"}]
