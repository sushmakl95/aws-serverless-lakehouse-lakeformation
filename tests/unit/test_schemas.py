"""Pydantic schema contract tests."""

from __future__ import annotations

from decimal import Decimal

import pytest
from pydantic import ValidationError

from src.lambdas.common.schemas import OrderEvent


def _valid_payload() -> dict:
    return {
        "order_id": "o-1",
        "customer_id": "c-1",
        "country": "in",
        "currency": "INR",
        "placed_at": "2026-04-23T10:00:00Z",
        "lines": [{"sku": "sku-1", "qty": 2, "unit_price": "9.99"}],
        "source": "web",
    }


def test_order_event_accepts_valid_payload():
    order = OrderEvent.model_validate(_valid_payload())
    assert order.country == "IN"  # upper-cased
    assert order.total() == Decimal("19.98")


def test_order_event_rejects_bad_currency():
    bad = _valid_payload() | {"currency": "XYZ"}
    with pytest.raises(ValidationError):
        OrderEvent.model_validate(bad)


def test_order_event_rejects_empty_lines():
    bad = _valid_payload() | {"lines": []}
    with pytest.raises(ValidationError):
        OrderEvent.model_validate(bad)


def test_order_event_rejects_bad_country():
    bad = _valid_payload() | {"country": "IND"}
    with pytest.raises(ValidationError):
        OrderEvent.model_validate(bad)


def test_order_event_rejects_zero_qty():
    bad = _valid_payload() | {"lines": [{"sku": "s", "qty": 0, "unit_price": "1"}]}
    with pytest.raises(ValidationError):
        OrderEvent.model_validate(bad)
