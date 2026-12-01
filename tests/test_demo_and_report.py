"""Tests for offline demo replay CLI and structured JSON incident report formatting."""

from __future__ import annotations

import json

import demo_triage
from report import format_report_json


def test_offline_demo_triage_traces_full_lineage_chain() -> None:
    incidents = demo_triage.run_offline_triage()
    assert len(incidents) == 1
    inc = incidents[0]
    assert inc["test_name"] == "not_null_fct_transactions_merchant"
    assert inc["model"] == "fct_transactions"
    assert inc["column"] == "merchant"
    assert inc["failing_rows"] == 23
    assert inc["upstream_trace"] == [
        "fct_transactions",
        "int_bank_transactions",
        "stg_bank__transactions",
        "raw_bank_transactions",
    ]
    assert inc["severity"] == "high"


def test_format_report_json_emits_valid_structured_payload() -> None:
    incidents = demo_triage.run_offline_triage()
    raw = format_report_json(**incidents[0])
    parsed = json.loads(raw)
    assert parsed["severity"] == "HIGH"
    assert parsed["failing_rows"] == 23
    assert parsed["upstream_trace"][-1] == "raw_bank_transactions"
    assert "generated_at" in parsed


def test_demo_triage_cli_markdown_and_json_modes(capsys) -> None:
    assert demo_triage.main(["--format", "markdown"]) == 0
    md_out = capsys.readouterr().out
    assert "# Data Quality Incident Report" in md_out
    assert "raw_bank_transactions" in md_out

    assert demo_triage.main(["--format", "json"]) == 0
    json_out = json.loads(capsys.readouterr().out)
    assert isinstance(json_out, list) and len(json_out) == 1
    assert json_out[0]["model"] == "fct_transactions"
