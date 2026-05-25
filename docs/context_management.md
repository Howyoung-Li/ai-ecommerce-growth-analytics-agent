# Context Management

## Purpose

This document defines how to give Codex enough context to work accurately without overloading the session or allowing accidental scope expansion.

## Core Context Files

Codex should usually read these first:

- `README.md` once it exists
- `docs/codex_workflow.md`
- `docs/data_contract.md`
- `docs/metric_definitions.md`
- `docs/data_profile_notes.md` once raw profiling has run
- `docs/validation_checklist.md`
- the specific source, config, or dashboard files related to the task

## Task-Specific Context

### Data Pipeline Tasks

Read:

- `configs/`
- `src/data_pipeline/`
- `src/features/`
- relevant schema or data contract files
- a small sample file or profile output, never full raw data

Expected outputs:

- reproducible scripts
- data quality report
- aggregated Parquet or JSON artifacts
- updated validation notes

### Analytics Tasks

Read:

- metric definitions
- `docs/data_contract.md`
- `docs/metric_definitions.md`
- existing aggregation scripts
- latest generated metrics under `artifacts/metrics/`
- relevant dashboard data files

Expected outputs:

- metric tables
- trend and funnel outputs
- anomaly explanations backed by computed evidence

### Modeling Tasks

Read:

- feature generation code
- train/validation split definition
- model config
- metric output

Expected outputs:

- leakage-aware evaluation
- baseline comparison
- feature importance or SHAP summary when appropriate
- clear limitation notes

### Dashboard Tasks

Read:

- `dashboard/`
- `docs/dashboard_information_architecture.md`
- dashboard data contracts
- generated JSON examples
- visual validation notes

Expected outputs:

- responsive components
- no raw data embedded in frontend assets
- screenshot or browser validation after meaningful UI changes

## Context Size Rules

- Prefer summaries, schemas, row counts, and sampled records over full files.
- Keep raw data outside conversation context.
- Use file references and validation artifacts to preserve continuity.
- When context becomes stale, re-read the source file instead of relying on memory.

## Handoff Template

Use this short template when starting a new task:

```text
Task:
Allowed files:
Inputs:
Expected outputs:
Validation:
Known constraints:
```

## Safety Notes

- Do not expose secrets, tokens, local absolute credential paths, or private account details.
- Do not ask Codex to modify files outside the project without a specific reason.
- Do not let generated reports imply real-time monitoring unless the update schedule is implemented.
