# Validation Checklist

## Scope Control

- [ ] Changes are limited to the agreed task scope.
- [ ] No files outside the project directory were modified.
- [ ] Raw data, credentials, and large local artifacts are excluded from Git.
- [ ] Generated outputs are written only to approved paths.

## Data Validation

- [ ] Raw files exist in `data/raw/` and are read-only during processing.
- [ ] Row counts are recorded before and after processing.
- [ ] Duplicate rows are measured and handled intentionally.
- [ ] Timestamp ranges are checked.
- [ ] Event types are validated against the expected set.
- [ ] Null rates are profiled for key fields.
- [ ] Aggregations are reconciled against source counts.

## Analytics Validation

- [ ] Metric definitions are documented.
- [ ] Funnel denominators are explicit.
- [ ] Date ranges and refresh timestamps are shown.
- [ ] Anomaly thresholds are documented.
- [ ] Business explanations are backed by computed evidence.
- [ ] User profile and propensity segments are labeled as rule-based proxies unless validated as supervised models.
- [ ] Value and LTV language states whether it uses observed GMV, margin, or predicted future value.

## Modeling Validation

- [ ] Train/validation/test split follows time order when applicable.
- [ ] Leakage checks are documented.
- [ ] Baseline model is included.
- [ ] Evaluation metrics match the business objective.
- [ ] Model limitations are documented.
- [ ] Explainability artifacts are generated when useful.

## Dashboard Validation

- [ ] Dashboard reads aggregated data only.
- [ ] No raw user-level event exports are published.
- [ ] Charts render on desktop and mobile.
- [ ] Text does not overlap or overflow.
- [ ] Data freshness is visible.
- [ ] GitHub Pages build succeeds.

## AI Output Validation

- [ ] LLM summaries cite metric evidence.
- [ ] Unsupported causal claims are removed or labeled as hypotheses.
- [ ] Output avoids sensitive identifiers.
- [ ] Prompt and output boundaries are recorded when important.
