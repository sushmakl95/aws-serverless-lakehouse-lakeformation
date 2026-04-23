"""Thin Secrets Manager wrapper with in-memory caching for warm-start reuse."""

from __future__ import annotations

import json
import os
from functools import lru_cache

import boto3


def _client():
    endpoint = os.environ.get("AWS_ENDPOINT_URL")
    return boto3.client("secretsmanager", endpoint_url=endpoint)


@lru_cache(maxsize=32)
def get_secret(name: str) -> dict:
    resp = _client().get_secret_value(SecretId=name)
    value = resp.get("SecretString")
    if value is None:
        return {}
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        return {"value": value}


def clear_cache() -> None:
    get_secret.cache_clear()
