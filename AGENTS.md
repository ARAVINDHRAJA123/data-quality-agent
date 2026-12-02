# AGENTS.md — Data Quality Agent

This repository investigates dbt test failures, traces BigQuery + dbt `manifest.json` lineage to root cause, and generates Markdown or JSON incident reports via CLI (`agent.py`), Flask webhook (`server.py`), FastMCP (`mcp_server.py`), or zero-credential offline replay (`demo_triage.py`).

## Non-Negotiable Rules
1. **Strictly read-only against BigQuery.** Only `SELECT` / `WITH` investigation queries are permitted; DML/DDL statements are rejected before execution.
2. **Evidence-backed root cause.** Never guess upstream causes—cite actual failing rows, manifest lineage edges, and compiled SQL.
3. **Zero secret leakage.** Never print, commit, or log `GEMINI_API_KEY`, `ANTHROPIC_API_KEY`, or GCP credentials.

## Entry Points
- **Offline Demo (no GCP/LLM needed):** `python demo_triage.py --format markdown` (or `--format json`).
- **MCP Server:** `python mcp_server.py` (exposes `list_failures`, `investigate_failure`, `get_report`).
- **CLI Investigator:** `python agent.py --test <test_name> --model <model> --column <col>`.
- **Skill Playbook:** `.github/skills/data-quality-triage/SKILL.md`, mirrored to `.claude/skills/` (Claude Code) and `.agents/skills/` (Codex). Keep the three copies identical.

## Verification
```bash
pytest -q
```
