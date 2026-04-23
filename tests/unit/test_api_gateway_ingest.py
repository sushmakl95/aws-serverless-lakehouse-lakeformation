from __future__ import annotations

import hashlib
import hmac
import json

import boto3

from src.lambdas.api_gateway_ingest.handler import handler


def _body() -> str:
    return json.dumps(
        {
            "order_id": "o-42",
            "customer_id": "c-7",
            "country": "GB",
            "currency": "GBP",
            "placed_at": "2026-04-23T12:00:00Z",
            "lines": [{"sku": "s", "qty": 1, "unit_price": "1.00"}],
        }
    )


def _sig(body: str, key: str) -> str:
    return hmac.new(key.encode(), body.encode(), hashlib.sha256).hexdigest()


def test_valid_request_writes_to_bronze(monkeypatch, bronze_bucket, hmac_secret):
    monkeypatch.setenv("BRONZE_BUCKET", bronze_bucket)
    monkeypatch.setenv("HMAC_SECRET_ID", hmac_secret)
    body = _body()
    event = {"body": body, "headers": {"X-Signature": _sig(body, "test-key")}}
    resp = handler(event)
    assert resp["statusCode"] == 202
    payload = json.loads(resp["body"])
    assert payload["bronze_key"].startswith("bronze/orders/")
    objs = boto3.client("s3").list_objects_v2(Bucket=bronze_bucket)["Contents"]
    assert len(objs) == 1


def test_invalid_signature_returns_401(monkeypatch, bronze_bucket, hmac_secret):
    monkeypatch.setenv("BRONZE_BUCKET", bronze_bucket)
    monkeypatch.setenv("HMAC_SECRET_ID", hmac_secret)
    body = _body()
    event = {"body": body, "headers": {"X-Signature": "bogus"}}
    resp = handler(event)
    assert resp["statusCode"] == 401


def test_invalid_payload_returns_400(monkeypatch, bronze_bucket, hmac_secret):
    monkeypatch.setenv("BRONZE_BUCKET", bronze_bucket)
    monkeypatch.setenv("HMAC_SECRET_ID", hmac_secret)
    body = "{not valid"
    event = {"body": body, "headers": {"X-Signature": _sig(body, "test-key")}}
    resp = handler(event)
    assert resp["statusCode"] == 400
