# AI E-Commerce Growth Analytics Agent

An AI-assisted analytics engineering project that turns large-scale e-commerce behavior logs into business metrics, conversion diagnostics, anomaly investigation, retention analysis, and a GitHub Pages-ready dashboard.

## Live Dashboard

Local preview:

```bash
python -m http.server 4173
```

Open:

```text
http://localhost:4173/dashboard/
```

After GitHub Pages is enabled, the dashboard can be served from:

```text
https://<username>.github.io/<repo>/dashboard/
```

## Business Problem

E-commerce teams need to know whether traffic, conversion, and GMV changes are normal movement, data quality issues, or investigation-worthy business anomalies. This project builds a reproducible workflow that:

- profiles raw event data
- converts large CSV files into Parquet
- computes funnel, retention, category, and anomaly metrics
- builds aggregate user profile, lifecycle, and propensity proxy layers
- distinguishes business anomalies from data quality anomalies
- generates evidence-bound AI business briefs
- publishes aggregate-only dashboard assets

## Dataset

Primary source:

- Kaggle: `mkechinov/ecommerce-behavior-data-from-multi-category-store`
- Downloaded files: `2019-Oct.csv`, `2019-Nov.csv`
- Full scanned rows: 109,950,743
- Raw CSV size: about 14GB
- Processed Parquet size: about 1.9GB
- Event types observed in downloaded files: `view`, `cart`, `purchase`

Raw data is not committed to Git. Place downloaded files under `data/raw/`.

## Key Outputs

Dashboard JSON assets:

- `artifacts/dashboard/overview.json`
- `artifacts/dashboard/funnel.json`
- `artifacts/dashboard/segments.json`
- `artifacts/dashboard/anomalies.json`
- `artifacts/dashboard/ai_brief.json`
- `artifacts/dashboard/retention.json`
- `artifacts/dashboard/user_profile.json`
- `artifacts/dashboard/attribution.json`
- `artifacts/dashboard/anomaly_drivers.json`

Static dashboard:

- `dashboard/index.html`
- `dashboard/styles.css`
- `dashboard/app.js`

## Key Findings

- Total events: 109,950,743
- Views: 104,335,509
- Carts: 3,955,446
- Purchases: 1,659,788
- Estimated GMV: 505,152,392.77
- View-to-cart rate: 3.79%
- View-to-purchase rate: 1.59%
- Observed Oct-to-Nov active retention: 46.38%
- Observed Oct purchaser repeat rate in Nov: 26.30%
- Observed users: 5,316,649
- Purchase users: 697,470
- High-intent unconverted users: 390,855
- Observed churn-risk pool: 1,620,532
- Repeat purchasers: 91,286 users contributing 190,697,988.23 GMV

The largest business spike appears on 2019-11-17. Decomposition shows it is driven heavily by smartphone purchases, especially Apple product IDs. Current aggregate price evidence does not support a simple broad-discount explanation; top Apple product IDs show sharp purchase, view, and cart deltas without broad average-price declines.

A separate data quality issue appears on 2019-11-15: the raw data has normal view/cart activity but zero purchase events. Purchase, GMV, and view-to-purchase anomalies on that date are flagged as `data_quality`.

## AI And Codex Workflow

The project intentionally documents how AI assistance was used safely and rigorously:

- contract-first analytics design
- explicit context management
- role-based agent workflow
- bounded file-edit scope
- no raw user/session data in dashboard assets
- AI summaries tied to computed evidence
- prompt and decision logs

Core docs:

- [Codex workflow](docs/codex_workflow.md)
- [Context management](docs/context_management.md)
- [Agent design](docs/agent_design.md)
- [Data contract](docs/data_contract.md)
- [Metric definitions](docs/metric_definitions.md)
- [Data profile notes](docs/data_profile_notes.md)
- [Dashboard information architecture](docs/dashboard_information_architecture.md)
- [Validation checklist](docs/validation_checklist.md)
- [Decision records](docs/decision_records/)
- [Prompt log](docs/prompt_log.md)

## Safety Boundaries

- Raw event files stay under `data/raw/` and are ignored by Git.
- Processed Parquet files stay under `data/processed/` and are ignored by Git.
- Credentials stay outside the repository, for example under `~/.kaggle/`.
- Dashboard assets use aggregate JSON only.
- AI-generated reports cite metric evidence and avoid unsupported causal claims.

## Local Reproduction

Check Kaggle CLI:

```bash
kaggle --version
```

Download the dataset:

```bash
bash scripts/download_dataset.sh
```

Profile local raw files in sample mode:

```bash
python scripts/profile_raw_data.py --sample-rows 250000
```

Build Parquet event files and dashboard JSON assets:

```bash
python scripts/build_event_store.py
```

Regenerate aggregates without rewriting Parquet:

```bash
python scripts/build_event_store.py --skip-parquet
```

Generate anomaly driver diagnostics:

```bash
python scripts/analyze_anomaly_drivers.py --anomaly-date 2019-11-17
```

Generate the user profile and propensity layer:

```bash
python scripts/analyze_user_profile_layer.py
```

Run a full raw profile only when intentionally needed:

```bash
python scripts/profile_raw_data.py --full-scan
```

## Tech Stack

- Python
- DuckDB
- PyArrow
- Static HTML/CSS/JavaScript
- GitHub Pages-ready aggregate JSON assets
