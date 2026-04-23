from __future__ import annotations

import boto3

from src.lambdas.ddb_stream_router.handler import handler


def _event() -> dict:
    return {
        "Records": [
            {
                "eventName": "INSERT",
                "dynamodb": {
                    "NewImage": {
                        "order_id": {"S": "o-1"},
                        "amount": {"N": "100"},
                        "active": {"BOOL": True},
                    }
                },
            },
            {
                "eventName": "MODIFY",
                "dynamodb": {
                    "NewImage": {"order_id": {"S": "o-1"}, "amount": {"N": "120"}},
                    "OldImage": {"order_id": {"S": "o-1"}, "amount": {"N": "100"}},
                },
            },
            {
                "eventName": "REMOVE",
                "dynamodb": {"OldImage": {"order_id": {"S": "o-1"}}},
            },
            {"eventName": "UNKNOWN", "dynamodb": {}},
        ]
    }


def test_routes_all_cdc_ops(monkeypatch, bronze_bucket, cdc_topic):
    monkeypatch.setenv("BRONZE_BUCKET", bronze_bucket)
    monkeypatch.setenv("CDC_TOPIC_ARN", cdc_topic)
    monkeypatch.setenv("SOURCE_TABLE", "orders")
    out = handler(_event())
    assert out["written"] == 3
    assert out["sns_published"] == 3
    objs = boto3.client("s3").list_objects_v2(Bucket=bronze_bucket).get("Contents", [])
    assert len(objs) == 1
    body = boto3.client("s3").get_object(Bucket=bronze_bucket, Key=objs[0]["Key"])["Body"].read()
    lines = body.decode().strip().split("\n")
    assert len(lines) == 3
