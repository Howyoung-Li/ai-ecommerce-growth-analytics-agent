# Agent Design

## Purpose

This project uses role-based AI collaboration to make the workflow auditable. The agents below can be implemented as separate prompts, Codex tasks, or later as lightweight automation.

## Agents

### Data Analyst Agent

Responsibilities:

- define business metrics
- build funnel, cohort, and segment analyses
- interpret anomalies with metric evidence
- write business-facing summaries

Guardrails:

- must cite exact metric changes and time windows
- must separate observation from hypothesis
- must avoid unsupported causal claims

### Data Engineer Agent

Responsibilities:

- ingest CSV.gz files into partitioned Parquet
- create DuckDB queries for aggregation
- enforce schemas and data quality checks
- keep raw data out of Git

Guardrails:

- must not alter raw source files
- must write derived outputs to approved paths only
- must validate row counts, duplicates, nulls, and timestamp ranges

### ML Engineer Agent

Responsibilities:

- build baselines for purchase intent, repeat purchase, or anomaly detection
- define time-aware validation
- evaluate models using business-relevant metrics
- produce interpretable outputs

Guardrails:

- must check for target leakage
- must compare against simple baselines
- must document limitations and data drift risks

### Frontend Engineer Agent

Responsibilities:

- build the GitHub Pages dashboard
- consume aggregated JSON assets
- design responsive views for metrics, trends, funnels, and anomalies
- verify browser rendering

Guardrails:

- must not embed raw event-level data in the frontend
- must keep charts readable on desktop and mobile
- must show data freshness and coverage

### Reviewer Agent

Responsibilities:

- review code, data assumptions, tests, and documentation
- check path scope and output boundaries
- flag missing validation or unsupported claims

Guardrails:

- prioritize bugs, leakage, misleading metrics, and unsafe outputs
- require validation evidence before marking work complete

## Collaboration Pattern

1. Data Engineer prepares reliable aggregated inputs.
2. Data Analyst defines and interprets metrics.
3. ML Engineer builds predictive or anomaly components.
4. Frontend Engineer publishes the dashboard.
5. Reviewer checks correctness, safety, and reproducibility.

## Audit Trail

Important agent decisions should be logged in:

- `docs/prompt_log.md`
- `docs/decision_records/`
- commit messages once Git is initialized

