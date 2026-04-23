"""Smoke validation that all ASL state machines are well-formed JSON with required top-level keys."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

ASL_DIR = Path(__file__).resolve().parents[2] / "src" / "stepfunctions"


@pytest.mark.parametrize("path", list(ASL_DIR.glob("*.asl.json")))
def test_asl_is_valid_json_with_required_keys(path):
    with path.open() as f:
        doc = json.load(f)
    assert "StartAt" in doc
    assert "States" in doc
    assert doc["StartAt"] in doc["States"], f"StartAt '{doc['StartAt']}' not in States"


def test_expected_state_machines_exist():
    names = {p.name for p in ASL_DIR.glob("*.asl.json")}
    assert names == {
        "ingestion_pipeline.asl.json",
        "backfill_pipeline.asl.json",
        "compaction_pipeline.asl.json",
    }
