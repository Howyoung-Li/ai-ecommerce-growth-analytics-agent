# Data Profile Notes

## Latest Sample Profile

Generated artifact:

- `artifacts/metrics/raw_data_profile_sample.json`

Profile mode:

- sample scan
- 250,000 rows per raw file
- files scanned:
  - `data/raw/2019-Oct.csv`
  - `data/raw/2019-Nov.csv`

The generated artifact is intentionally excluded from Git by default because it is a derived output.

## Key Findings

### Schema

Both sampled files contain the expected columns:

- `event_time`
- `event_type`
- `product_id`
- `category_id`
- `category_code`
- `brand`
- `price`
- `user_id`
- `user_session`

No missing or extra columns were detected in the sample profile.

### Event Types

Only expected event types were observed in the sample:

- `view`
- `cart`
- `purchase`

`remove_from_cart` did not appear in the first 250,000 rows of either sampled file. This should be checked again with a broader or full scan before finalizing funnel assumptions.

### Timestamp Coverage In Sample

The first 250,000 rows cover the first few hours of each month:

- October sample: `2019-10-01 00:00:00 UTC` to `2019-10-01 06:52:15 UTC`
- November sample: `2019-11-01 00:00:00 UTC` to `2019-11-01 06:06:38 UTC`

This confirms the files are time-ordered. Sample findings should not be interpreted as month-level business trends.

### Missing Values

Missingness is material for:

- `category_code`
- `brand`

Implications:

- category reporting should use `category_code` when available and fall back to `category_id`
- brand reporting should include an explicit missing brand bucket during profiling
- public dashboard rankings should apply minimum volume filters

### Price Quality

In the sample:

- no negative prices were observed
- no invalid numeric prices were observed
- some zero prices were observed

Implications:

- estimated GMV should use positive prices on purchase events
- zero-price events should be tracked as a quality metric

### Duplicate Rows

Exact duplicate rows appeared in the bounded duplicate check sample.

Implications:

- full processing should measure duplicates by month
- deduplication should be a documented transformation decision, not an implicit cleanup step

## Methodological Cautions

- The sample profile is for validation and planning, not final business analysis.
- Sample-based event distributions are biased toward the first hours of each month because the raw files are time-ordered.
- Final dashboard metrics should come from full-file aggregates or a clearly labeled sample mode.

## Follow-Up Checks

- run full monthly row counts with a streaming or DuckDB workflow
- confirm `remove_from_cart` presence in broader scans
- measure duplicate counts across each full file
- compute full null rates for `category_code`, `brand`, and `user_session`
- convert raw CSV files to Parquet before repeated analysis

## Full Aggregate Results

Generated artifacts:

- `artifacts/metrics/event_store_metrics.json`
- `artifacts/dashboard/overview.json`
- `artifacts/dashboard/funnel.json`
- `artifacts/dashboard/segments.json`
- `artifacts/dashboard/anomalies.json`
- `artifacts/dashboard/ai_brief.json`
- `artifacts/dashboard/retention.json`
- `artifacts/dashboard/user_profile.json`
- `artifacts/dashboard/attribution.json`
- `artifacts/dashboard/anomaly_drivers.json`

Processed Parquet outputs:

- `data/processed/events_2019-Oct.parquet`
- `data/processed/events_2019-Nov.parquet`

Full row counts:

| Month | Rows | First event | Last event |
|---|---:|---|---|
| 2019-Oct | 42,448,764 | 2019-10-01 00:00:00 | 2019-10-31 23:59:59 |
| 2019-Nov | 67,501,979 | 2019-11-01 00:00:00 | 2019-11-30 23:59:59 |

Full event counts:

| Month | Views | Carts | Remove from cart | Purchases |
|---|---:|---:|---:|---:|
| 2019-Oct | 40,779,399 | 926,516 | 0 | 742,849 |
| 2019-Nov | 63,556,110 | 3,028,930 | 0 | 916,939 |

Combined dashboard totals:

- total events: 109,950,743
- views: 104,335,509
- carts: 3,955,446
- remove-from-cart events: 0
- purchases: 1,659,788
- estimated GMV: 505,152,392.77
- view-to-cart rate: 0.037911
- cart-to-purchase rate: 0.419621
- view-to-purchase rate: 0.015908

Full-scan quality notes:

- no unexpected event types were found
- `remove_from_cart` is not present in the downloaded October and November files
- `category_code` and `brand` have material missingness
- exact duplicate extra rows were detected in both months
- Parquet conversion reduced 14GB raw CSV files to about 1.9GB of processed data

Anomaly and AI brief notes:

- anomaly detection currently uses a 7-day rolling average and flags absolute percentage changes of at least 25%
- the largest detected movement is a purchase and GMV spike around 2019-11-17
- the AI brief is template-generated from aggregate metrics and avoids causal explanations
- root-cause language should be added only after category, brand, weekday, and event contribution decomposition exists

Retention and attribution notes:

- observed October-to-November active retention is 46.38%
- observed October purchaser repeat purchase rate in November is 26.30%
- this is not true lifecycle retention because no registration date exists
- November users absent from October are observed-new-to-dataset users, not confirmed new customers
- anomaly attribution is currently category contribution decomposition against a previous 7-day average
- contribution decomposition should not be described as causal attribution

Anomaly driver notes for 2019-11-17:

- 113,889 users made purchases on the anomaly date
- 80.87% of anomaly-date purchase users had activity in the prior 28 days
- 19.13% had no observed activity in the prior 28 days
- 46.51% had cart activity in the prior 28 days
- 24.49% had purchase activity in the prior 28 days
- purchase events were 505.70% above the previous 7-day average
- view events were 82.21% above the previous 7-day average
- cart events were 121.60% above the previous 7-day average
- top GMV contribution categories generally show higher average or median purchase prices on the anomaly date, so current evidence does not support a simple broad-discount explanation
- plausible next checks include product mix within category, brand mix, weekday effects, and whether high-priced SKUs became more concentrated

Smartphone deep-dive notes:

- on 2019-11-17, Apple smartphone purchases generated the largest smartphone GMV among tracked brands
- Samsung had a similar purchase count to Apple on the anomaly date, but much lower average purchase price
- the top six smartphone product-level GMV deltas are Apple product IDs
- top Apple product IDs show sharp purchase, view, and cart deltas without broad average-price declines
- the current evidence is more consistent with premium SKU mix concentration and demand surge than with a single confirmed new product launch
- external product-launch explanations should be treated as hypotheses unless matched to product IDs or known SKU metadata

2019-11-15 purchase logging note:

- processed Parquet and raw CSV checks both show zero purchase events on 2019-11-15
- the same date still has 5,737,111 view events and 483,305 cart events
- neighboring dates contain normal purchase events, including 22,124 on 2019-11-14 and 68,247 on 2019-11-16
- this pattern is more consistent with a source data logging gap for purchase events than with true zero demand
- GMV, purchase, and view-to-purchase anomalies on 2019-11-15 are flagged as `data_quality`

User profile and propensity layer notes:

- the profile layer covers 5,316,649 observed users across the two downloaded months
- 697,470 users purchased at least once; 488,221 users carted but did not purchase
- 1,401,758 users were active in both October and November and are labeled retained active
- 1,620,532 users were active in October but absent from November and are labeled observed churn-risk candidates
- 2,294,359 users appeared in November but not in October; these are observed-new-to-dataset users, not confirmed new customers
- 390,855 users are high-intent unconverted users based on November cart activity without observed purchase
- 122,524 users are repeat-purchase candidates: prior October purchasers who stayed active in November but did not buy again
- 91,286 users purchased in both months and are labeled loyal buyers
- buyer value tiers are based on observed purchase GMV quintiles; the top 20% buyer tier contributes 364,222,233.81 GMV
- electronics smartphone is the largest affinity category by GMV, with 2,438,786 engaged users and a 13.21% category-level user purchase rate
- these propensity labels are rule-based proxies designed for portfolio analysis and dashboard interpretation; supervised propensity modeling would require future-window labels and validation
- the dashboard exports aggregate segment counts only and does not publish user-level features, IDs, or session paths
