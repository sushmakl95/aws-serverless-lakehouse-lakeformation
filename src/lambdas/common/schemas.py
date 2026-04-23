"""Pydantic v2 schemas for all event payloads flowing through the platform."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field, field_validator


class OrderLine(BaseModel):
    sku: str
    qty: int = Field(gt=0)
    unit_price: Decimal = Field(gt=Decimal("0"))


class OrderEvent(BaseModel):
    order_id: str
    customer_id: str
    country: str = Field(min_length=2, max_length=2)
    currency: Literal["USD", "EUR", "INR", "GBP"]
    placed_at: datetime
    lines: list[OrderLine] = Field(min_length=1)
    source: Literal["web", "mobile", "partner", "pos"] = "web"

    @field_validator("country")
    @classmethod
    def upper_country(cls, v: str) -> str:
        return v.upper()

    def total(self) -> Decimal:
        return sum((ln.unit_price * ln.qty for ln in self.lines), Decimal("0"))


class CDCRecord(BaseModel):
    table: str
    op: Literal["INSERT", "MODIFY", "REMOVE"]
    new_image: dict | None = None
    old_image: dict | None = None
    ts: datetime


class PipelineTrigger(BaseModel):
    batch_ref: str
    record_count: int = Field(ge=0)
    bronze_prefix: str
