# Data Contract

## Purpose

Define the expected source schema, quality checks, allowed transformations, and publication boundaries for the e-commerce behavior dataset.

## Source Dataset

- Dataset ref: `mkechinov/ecommerce-behavior-data-from-multi-category-store`
- Raw format: monthly CSV files, sometimes distributed as compressed files
- Raw location: `data/raw/`
- Derived locations: `data/interim/`, `data/processed/`, `artifacts/`

Raw files are treated as read-only. Processing scripts may read from `data/raw/` but must not modify or overwrite raw source files.

## Expected Columns

| Column | Expected type | Nullable | Description | Frontend publication |
|---|---|---:|---|---|
| `event_time` | timestamp | No | Event timestamp in source timezone, normalized to UTC in processed outputs. | Aggregated only |
| `event_type` | category | No | One of `view`, `cart`, `remove_from_cart`, `purchase`. | Aggregated only |
| `product_id` | integer/string | No | Hashed or numeric product identifier. | Aggregated only |
| `category_id` | integer/string | Yes | Product category identifier. | Aggregated only |
| `category_code` | string | Yes | Hierarchical category label, often missing. | Aggregated only |
| `brand` | string | Yes | Product brand label, often missing. | Aggregated only |
| `price` | decimal | Yes | Item price at event time. | Aggregated only |
| `user_id` | integer/string | No | User identifier. | Never event-level |
| `user_session` | string | Yes | Session identifier. | Never event-level |

## Expected Event Types

- `view`: product view event
- `cart`: add-to-cart event
- `remove_from_cart`: remove-from-cart event
- `purchase`: purchase event

Unexpected event types should fail validation unless explicitly approved and documented.

## Data Quality Checks

Required checks for each raw file:

- row count
- column names and missing expected columns
- event type distribution
- timestamp minimum and maximum
- null counts for expected columns
- duplicate count in a bounded sample
- negative or zero price counts
- purchase event count and purchase GMV estimate

Required checks for each derived aggregate:

- source file list
- source row count
- aggregate row count
- event count reconciliation by date and event type
- refresh timestamp
- code version or run identifier once Git is available

## Transformation Rules

- Do not alter raw files.
- Convert timestamps with explicit timezone handling.
- Create derived Parquet files partitioned by month or event date when useful.
- Use deterministic aggregation rules.
- Keep user-level and session-level data local unless heavily aggregated.
- Include data coverage metadata in every dashboard JSON output.

## Publication Rules

Allowed in GitHub Pages dashboard:

- daily total events
- daily unique users
- daily sessions
- funnel rates
- category-level aggregates
- brand-level aggregates after minimum volume filtering
- anomaly summaries with metric evidence
- AI-generated business briefs based on aggregates

Not allowed in GitHub Pages dashboard:

- raw event rows
- user-level histories
- session-level click paths
- exact user identifiers
- large row-level extracts
- credentials, local paths to secrets, or Kaggle tokens

## Minimum Volume Rules

To reduce re-identification risk and avoid noisy claims:

- category-level metrics should have at least 100 events in the analysis window
- brand-level metrics should have at least 100 events in the analysis window
- conversion rates should show denominators
- small-volume anomalies should be labeled low confidence or excluded

