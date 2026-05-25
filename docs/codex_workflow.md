# Codex Workflow

## Project Goal

Build an AI-assisted e-commerce growth analytics system using the Multi-Category Store behavior dataset. The project should demonstrate rigorous data analysis, scalable processing, anomaly detection, conversion diagnostics, dashboard publishing, and disciplined use of Codex as an engineering collaborator.

## Working Principles

- Keep every task scoped to an explicit objective, input, output, and allowed file range.
- Prefer small, reviewable changes over broad rewrites.
- Separate raw data, derived data, dashboard assets, and documentation.
- Treat Codex outputs as draft work that must pass validation before being accepted.
- Record important design decisions in `docs/decision_records/`.
- Do not commit raw Kaggle data, credentials, API keys, local cache files, or generated files that are too large for GitHub.

## Safe Change Boundaries

Codex is allowed to edit:

- `docs/`
- `src/`
- `dashboard/`
- `configs/`
- `scripts/`
- `.github/workflows/`
- small sample files under `sample_data/`
- generated lightweight assets under `artifacts/`

Codex should not edit without explicit approval:

- raw data under `data/raw/`
- local credentials such as `.env`, Kaggle tokens, API keys, and cloud credentials
- large binary files
- unrelated repositories or parent directories
- files outside this project directory

## Standard Task Loop

1. Define the task in one or two sentences.
2. Identify the minimum context needed.
3. Read existing files before editing.
4. Make a small implementation change.
5. Run targeted validation.
6. Summarize what changed, what was checked, and any remaining risk.
7. Update relevant documentation if behavior or project structure changed.

## Planned Codex Usage

### Context Management

Use `docs/context_management.md` to define what Codex should read for each task type. Avoid dumping the entire repository into context when a focused set of files is enough.

### Skills

Project-specific skills may be added later for repeated tasks such as:

- data quality profiling
- DuckDB/Parquet pipeline generation
- model evaluation
- dashboard component creation
- AI business report generation

### Parallel Work

Parallelize independent reads, inspections, and validation tasks when possible. Keep writes sequential and scoped.

### Multi-Agent Review

Use role-based review prompts or agents for:

- Data Analyst: metrics, business logic, funnel definitions
- Data Engineer: data contracts, partitioning, reproducibility
- ML Engineer: leakage checks, evaluation, model monitoring
- Frontend Engineer: dashboard usability and responsive rendering
- Reviewer: safety, tests, documentation, and scope control

## Output Rules

AI-generated outputs must be bounded:

- Reports should cite the data period and refresh timestamp.
- Charts should be generated from aggregated data, not raw event dumps.
- Any customer/user identifiers must remain hashed or aggregated.
- Dashboard JSON should contain only the fields required for display.
- LLM summaries should be based on computed metrics and should not invent causes not supported by data.

