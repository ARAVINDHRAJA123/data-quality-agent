---
name: data-quality-triage
description: Investigate failing dbt tests by tracing dbt manifest lineage and BigQuery column profiles to produce structured Markdown or JSON incident reports.
---
# dbt Data Quality Triage Skill

Use this playbook when a dbt test fails in CI, Airflow, or local development.

## Workflow
1. **Discover failures:** Call `list_failures` via MCP (or run `python demo_triage.py` for offline fixture replay) to list failing tests from `run_results.json`.
2. **Trace upstream lineage:** Call `investigate_failure` with the failing test name, model, and column. The agent inspects failing rows, walks upstream `manifest.json` dependencies (`fct_` -> `int_` -> `stg_` -> `raw_`), profiles nulls/distincts, and checks source freshness.
3. **Review saved report:** Call `get_report` or inspect `reports/incident_<timestamp>.md`.
4. **Stay read-only:** Never execute BigQuery DML/DDL during triage; recommend SQL fixes for human review and PR merge.
