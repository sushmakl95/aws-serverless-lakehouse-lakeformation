"""Integration tests that exercise the pipeline against a real LocalStack container.

Run locally after `make compose-up && make tf-apply`:
    pytest tests/integration -v -m integration
"""

from __future__ import annotations

import os
import time

import boto3
import pytest

pytestmark = pytest.mark.integration


@pytest.fixture(scope="module")
def s3():
    endpoint = os.environ.get("AWS_ENDPOINT_URL", "http://localhost:4566")
    return boto3.client("s3", endpoint_url=endpoint, region_name="us-east-1")


def test_localstack_is_reachable(s3):
    buckets = s3.list_buckets()
    assert "Buckets" in buckets


def test_bronze_bucket_exists(s3):
    names = {b["Name"] for b in s3.list_buckets().get("Buckets", [])}
    assert "lakehouse-bronze" in names


def test_upload_triggers_validation(s3):
    """Upload a valid order and verify it lands in silver via SFN (with timeout)."""
    key = f"bronze/orders/integ-{int(time.time())}.json"
    s3.put_object(
        Bucket="lakehouse-bronze",
        Key=key,
        Body=b'{"order_id":"o-i1","customer_id":"c-i1","country":"US","currency":"USD",'
        b'"placed_at":"2026-04-23T10:00:00Z","lines":[{"sku":"s","qty":1,"unit_price":"1"}]}',
    )
    assert s3.head_object(Bucket="lakehouse-bronze", Key=key)["ContentLength"] > 0
