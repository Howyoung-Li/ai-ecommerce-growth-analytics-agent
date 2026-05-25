# 0001 - Use Multi-Category E-Commerce Behavior Data

## Status

Accepted

## Context

The existing portfolio already includes a strong credit/fraud risk modeling project. The next project should broaden the job search surface toward data science, analytics engineering, growth analytics, BI, and AI-assisted data products.

The selected dataset should support:

- user behavior analysis
- conversion funnel metrics
- anomaly detection
- predictive modeling
- dashboard publishing
- reproducible data pipelines
- a meaningful Codex-assisted workflow demonstration

## Decision

Use the Kaggle "eCommerce behavior data from multi category store" dataset as the primary source.

The project will process raw CSV.gz files locally, transform them into derived Parquet and aggregated JSON outputs, and publish only lightweight dashboard assets.

## Consequences

Benefits:

- large enough to show scalable data processing
- event-level behavior supports funnel and growth analytics
- event types support purchase intent and anomaly use cases
- stronger differentiation from the existing fraud modeling project

Tradeoffs:

- raw data is too large for GitHub
- local processing requires enough disk space and memory
- data cleaning and deduplication must be handled explicitly
- static dashboard updates require generated aggregates rather than raw data

## Alternatives Considered

- Olist Brazilian E-Commerce Dataset: easier and richer for order/logistics analysis, but smaller and more common for portfolio EDA.
- RetailRocket: good for recommender systems, but less suitable for a broad business monitoring dashboard.
- Instacart: strong for market basket analysis, but narrower than full funnel behavior analytics.
- M5/Walmart: excellent for demand forecasting, but less suitable for an AI business analytics agent.

