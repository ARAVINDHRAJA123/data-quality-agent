#!/usr/bin/env python3
"""Offline dbt lineage triage & demo replay CLI (zero GCP credentials or LLM keys required).

Reads a dbt `manifest.json` and `run_results.json` (defaults to bundled `fixtures/`),
discovers failing tests, walks the full upstream lineage chain to the raw source,
inspects compiled SQL, and emits a structured Markdown or JSON incident report.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

from report import format_report, format_report_json
from tools.dbt_tools import get_failing_tests, get_model_lineage, get_model_sql, get_source_info, load_manifest

REPO_ROOT = Path(__file__).resolve().parent
DEFAULT_MANIFEST = REPO_ROOT / "fixtures" / "demo_manifest.json"
DEFAULT_RUN_RESULTS = REPO_ROOT / "fixtures" / "demo_run_results.json"


def trace_upstream_chain(manifest: Dict[str, Any], start_model: str) -> List[str]:
    """Walk upstream parents from `start_model` to root sources (cycle-safe)."""
    chain: List[str] = []
    visited = set()
    current = start_model
    while current and current not in visited:
        visited.add(current)
        chain.append(current)
        info = get_model_lineage(manifest, current)
        if "error" in info:
            break
        parents = info.get("parents") or []
        if not parents:
            break
        current = parents[0]
    return chain


def run_offline_triage(
    manifest_path: str | Path = DEFAULT_MANIFEST,
    run_results_path: str | Path = DEFAULT_RUN_RESULTS,
) -> List[Dict[str, Any]]:
    manifest = load_manifest(str(manifest_path))
    failures = get_failing_tests(manifest, str(run_results_path))
    incidents: List[Dict[str, Any]] = []

    for f in failures:
        if "error" in f:
            incidents.append({"error": f["error"]})
            continue
        model = f.get("model") or "unknown"
        column = f.get("column") or "unknown"
        failing_rows = int(f.get("failures") or 0)
        chain = trace_upstream_chain(manifest, model)
        root_node = chain[-1] if chain else model
        source_info = get_source_info(manifest, root_node)
        steps = [
            f"Discovered failing dbt test `{f['test_name']}` ({failing_rows} failing rows) from run_results.json.",
            f"Traced upstream manifest lineage: {' -> '.join(chain)}.",
        ]
        for node in chain:
            sql_info = get_model_sql(manifest, node)
            if "compiled_sql" in sql_info and sql_info["compiled_sql"]:
                steps.append(f"Inspected compiled SQL for `{node}` ({sql_info.get('path', '')}).")
        if "error" not in source_info:
            steps.append(
                f"Reached raw source `{source_info['database']}.{source_info['schema']}.{source_info['source']}` "
                f"(loaded_at_field: `{source_info.get('loaded_at_field') or 'unset'}`)."
            )

        severity = "high" if failing_rows >= 10 else "medium"
        root_cause = (
            f"Offline lineage trace links `{f['test_name']}` on `{model}.{column}` ({failing_rows} failing rows) "
            f"back to upstream node `{root_node}`. Run with live BigQuery credentials (`agent.py`) to inspect live failing rows."
        )
        recommended_fix = (
            f"Validate upstream null/transform handling for `{column}` in `{chain[-2] if len(chain) >= 2 else model}` "
            f"(e.g., guard with COALESCE/fallback and add an upstream source test on `{root_node}`)."
        )
        incidents.append(
            {
                "test_name": f["test_name"],
                "model": model,
                "column": column,
                "failing_rows": failing_rows,
                "root_cause": root_cause,
                "upstream_trace": chain,
                "investigation_steps": steps,
                "recommended_fix": recommended_fix,
                "severity": severity,
            }
        )
    return incidents


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Offline dbt failure lineage triage & demo replay.")
    parser.add_argument("--manifest", default=str(DEFAULT_MANIFEST), help="Path to dbt manifest.json")
    parser.add_argument("--run-results", default=str(DEFAULT_RUN_RESULTS), help="Path to dbt run_results.json")
    parser.add_argument("--format", choices=("markdown", "json"), default="markdown", help="Output format")
    args = parser.parse_args(argv)

    incidents = run_offline_triage(args.manifest, args.run_results)
    if args.format == "json":
        payload = [
            inc if "error" in inc else json.loads(format_report_json(**inc))
            for inc in incidents
        ]
        print(json.dumps(payload, indent=2))
    else:
        for inc in incidents:
            if "error" in inc:
                print(f"Error: {inc['error']}", file=sys.stderr)
                return 1
            print(format_report(**inc))
    return 0


if __name__ == "__main__":
    sys.exit(main())
