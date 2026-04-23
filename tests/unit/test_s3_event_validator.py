from __future__ import annotations

import json

import boto3

from src.lambdas.s3_event_validator.handler import handler


def _put(bucket: str, key: str, body: dict) -> None:
    boto3.client("s3").put_object(Bucket=bucket, Key=key, Body=json.dumps(body).encode())


def _valid() -> dict:
    return {
        "order_id": "o-100",
        "customer_id": "c-1",
        "country": "US",
        "currency": "USD",
        "placed_at": "2026-04-23T10:00:00Z",
        "lines": [{"sku": "a", "qty": 2, "unit_price": "10.50"}],
    }


def test_valid_object_routes_to_validation_queue(monkeypatch, bronze_bucket, validation_queue, dlq):
    key = "bronze/orders/ds=2026-04-23/source=web/hour=10/abc.json"
    _put(bronze_bucket, key, _valid())
    monkeypatch.setenv("VALIDATION_QUEUE_URL", validation_queue)
    monkeypatch.setenv("DLQ_URL", dlq)
    event = {"detail": {"bucket": {"name": bronze_bucket}, "object": {"key": key}}}
    out = handler(event)
    assert out["status"] == "valid"
    msgs = boto3.client("sqs").receive_message(QueueUrl=validation_queue, MaxNumberOfMessages=1)
    assert "Messages" in msgs
    body = json.loads(msgs["Messages"][0]["Body"])
    assert body["batch_ref"] == key
    assert body["country"] == "US"


def test_invalid_json_goes_to_dlq(monkeypatch, bronze_bucket, validation_queue, dlq):
    key = "bronze/orders/bad.json"
    boto3.client("s3").put_object(Bucket=bronze_bucket, Key=key, Body=b"not-json")
    monkeypatch.setenv("VALIDATION_QUEUE_URL", validation_queue)
    monkeypatch.setenv("DLQ_URL", dlq)
    event = {"detail": {"bucket": {"name": bronze_bucket}, "object": {"key": key}}}
    out = handler(event)
    assert out["status"] == "invalid"
    dlq_msgs = boto3.client("sqs").receive_message(QueueUrl=dlq, MaxNumberOfMessages=1)
    assert "Messages" in dlq_msgs


def test_schema_violation_goes_to_dlq(monkeypatch, bronze_bucket, validation_queue, dlq):
    key = "bronze/orders/bad-schema.json"
    _put(bronze_bucket, key, {"order_id": "x"})  # missing required fields
    monkeypatch.setenv("VALIDATION_QUEUE_URL", validation_queue)
    monkeypatch.setenv("DLQ_URL", dlq)
    event = {"detail": {"bucket": {"name": bronze_bucket}, "object": {"key": key}}}
    out = handler(event)
    assert out["status"] == "invalid"


def test_missing_bucket_rejected(monkeypatch, validation_queue, dlq):
    monkeypatch.setenv("VALIDATION_QUEUE_URL", validation_queue)
    monkeypatch.setenv("DLQ_URL", dlq)
    out = handler({"detail": {}})
    assert out["status"] == "rejected"
