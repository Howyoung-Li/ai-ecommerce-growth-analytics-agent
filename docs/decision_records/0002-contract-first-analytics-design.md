# 0002 - Use Contract-First Analytics Design

## Status

Accepted

## Context

The project uses a large event-level behavior dataset and will publish a public dashboard. Without early definitions for schema, metrics, and publication boundaries, the project could drift into inconsistent conversion rates, unsafe frontend outputs, or AI-generated claims that are not grounded in computed evidence.

## Decision

Define the data contract, metric definitions, dashboard information architecture, and validation rules before implementing the first data pipeline.

Implementation work should reference:

- `docs/data_contract.md`
- `docs/metric_definitions.md`
- `docs/dashboard_information_architecture.md`
- `docs/validation_checklist.md`

## Consequences

Benefits:

- consistent metric language across code, dashboard, reports, and resume materials
- clearer Codex context boundaries for future tasks
- reduced risk of exposing raw user/session-level data
- easier review of AI-generated business summaries

Tradeoffs:

- more upfront documentation before visible modeling output
- definitions may need revision after profiling real raw files

## Alternatives Considered

- Code-first prototyping: faster initial progress, but higher risk of inconsistent metrics and unsafe outputs.
- Notebook-only exploration: useful for discovery, but weaker for reproducibility and GitHub Pages deployment.

