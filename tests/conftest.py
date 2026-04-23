"""Shared pytest fixtures for unit tests with moto mocks."""

from __future__ import annotations

import os
from collections.abc import Generator

import boto3
import pytest
from moto import mock_aws


@pytest.fixture(autouse=True)
def aws_credentials() -> None:
    os.environ["AWS_ACCESS_KEY_ID"] = "testing"
    os.environ["AWS_SECRET_ACCESS_KEY"] = "testing"
    os.environ["AWS_SECURITY_TOKEN"] = "testing"
    os.environ["AWS_SESSION_TOKEN"] = "testing"
    os.environ["AWS_DEFAULT_REGION"] = "us-east-1"
    os.environ.pop("AWS_ENDPOINT_URL", None)


@pytest.fixture
def aws() -> Generator[None, None, None]:
    with mock_aws():
        yield


@pytest.fixture
def bronze_bucket(aws: None) -> str:
    name = "lakehouse-bronze"
    boto3.client("s3").create_bucket(Bucket=name)
    return name


@pytest.fixture
def validation_queue(aws: None) -> str:
    sqs = boto3.client("sqs")
    return sqs.create_queue(QueueName="validation")["QueueUrl"]


@pytest.fixture
def dlq(aws: None) -> str:
    sqs = boto3.client("sqs")
    return sqs.create_queue(QueueName="validation-dlq")["QueueUrl"]


@pytest.fixture
def cdc_topic(aws: None) -> str:
    sns = boto3.client("sns")
    return sns.create_topic(Name="cdc-events")["TopicArn"]


@pytest.fixture
def dedup_table(aws: None) -> str:
    name = "kinesis-dedup"
    ddb = boto3.client("dynamodb")
    ddb.create_table(
        TableName=name,
        AttributeDefinitions=[{"AttributeName": "record_hash", "AttributeType": "S"}],
        KeySchema=[{"AttributeName": "record_hash", "KeyType": "HASH"}],
        BillingMode="PAY_PER_REQUEST",
    )
    return name


@pytest.fixture
def hmac_secret(aws: None) -> str:
    sm = boto3.client("secretsmanager")
    sm.create_secret(Name="api/hmac", SecretString='{"hmac_key": "test-key"}')
    # Important: clear the in-module lru_cache so this fixture is visible to handlers
    from src.lambdas.common.secrets import clear_cache

    clear_cache()
    return "api/hmac"
