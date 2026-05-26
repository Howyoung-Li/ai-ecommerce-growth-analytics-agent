# Prompt Log

## Purpose

Record important AI collaboration prompts and outcomes so the project shows not only the final product, but also the disciplined process used to build it.

## Logging Format

```text
Date:
Task:
Agent/role:
Prompt summary:
Allowed files:
Inputs used:
Output produced:
Validation:
Follow-up:
```

## Entries

### 2026-05-25 - Project Management Setup

Task: Create the initial Codex project management documentation.

Agent/role: Codex as project architect.

Prompt summary: Build documentation for workflow, context management, agent design, prompt logging, validation, and decision records before implementation.

Allowed files: `docs/`

Inputs used: User project goal and selected dataset direction.

Output produced: Initial documentation structure.

Validation: Manual review of file scope and safety boundaries.

Follow-up: User should download or configure required dataset access before implementation starts.

### 2026-05-25 - Safe Project Skeleton

Task: Create the repository skeleton for data ingestion, validation, artifacts, and dashboard work.

Agent/role: Codex as project engineer.

Prompt summary: Add a safe project structure with Git ignore rules, configuration, a Kaggle download script, and a raw data profiling script.

Allowed files: `README.md`, `.gitignore`, `configs/`, `scripts/`, `src/`, `data/`, `sample_data/`, `artifacts/`

Inputs used: Existing documentation and selected Kaggle dataset reference.

Output produced: Project directories, `configs/project.yaml`, `scripts/download_dataset.sh`, `scripts/profile_raw_data.py`, placeholders, and README.

Validation: Python syntax check passed; shell syntax check passed; Kaggle CLI search found the selected dataset; profiling script correctly stops when no raw data exists.

Follow-up: Download the raw dataset into `data/raw/` and run the profiling script.

### 2026-05-25 - Contract-First Analytics Design

Task: Define business metrics, data contract, and dashboard information architecture while system Command Line Tools install runs.

Agent/role: Codex as data product architect.

Prompt summary: Continue non-network project work by documenting schema expectations, metric definitions, dashboard pages, and publication boundaries.

Allowed files: `README.md`, `docs/`

Inputs used: Existing workflow docs, selected dataset structure, and project objective.

Output produced: `docs/data_contract.md`, `docs/metric_definitions.md`, `docs/dashboard_information_architecture.md`, and decision record `0002`.

Validation: Documentation cross-links added to README and context management docs.

Follow-up: Revise field nullability and metric caveats after raw data profiling.

### 2026-05-25 - Kaggle Dataset Download

Task: Download the primary Kaggle e-commerce behavior dataset into the raw data directory.

Agent/role: Codex as data engineer.

Prompt summary: Attempt the Kaggle download while Command Line Tools installation continues, then verify raw file presence without exposing credentials or publishing raw data.

Allowed files: `data/raw/`, `docs/prompt_log.md`

Inputs used: `scripts/download_dataset.sh` and Kaggle dataset ref `mkechinov/ecommerce-behavior-data-from-multi-category-store`.

Output produced: Raw CSV files under `data/raw/`: `2019-Oct.csv` and `2019-Nov.csv`.

Validation: Kaggle download completed; raw directory size is about 14GB; headers match the expected data contract columns.

Follow-up: Create a sample-aware profiling workflow before scanning full raw files.

### 2026-05-25 - Sample-Aware Raw Profiling

Task: Make raw data profiling safe for large CSV files and run an initial sample profile.

Agent/role: Codex as data engineer and reviewer.

Prompt summary: Update profiling so it defaults to bounded sample scans, requires `--full-scan` for complete file scans, and records sample findings without exposing user/session-level rows.

Allowed files: `scripts/profile_raw_data.py`, `README.md`, `docs/`, `artifacts/metrics/`

Inputs used: Downloaded October and November 2019 raw CSV files.

Output produced: `artifacts/metrics/raw_data_profile_sample.json` and `docs/data_profile_notes.md`.

Validation: Sample scan completed for 250,000 rows per file; schema matched the data contract; no unexpected event types were found in the sample; no raw user/session identifiers were published in documentation.

Follow-up: Build a DuckDB or streaming full-file aggregation workflow for row counts, event distributions, and Parquet conversion.

### 2026-05-25 - DuckDB Event Store And Dashboard Assets

Task: Build the full-file data processing layer and first dashboard JSON assets.

Agent/role: Codex as data engineer.

Prompt summary: Install local processing dependencies, add a DuckDB pipeline, convert raw CSV files to Parquet, compute full monthly profiles, and generate dashboard-ready JSON.

Allowed files: `scripts/`, `data/processed/`, `artifacts/`, `README.md`, `docs/`

Inputs used: `data/raw/2019-Oct.csv`, `data/raw/2019-Nov.csv`, data contract, and metric definitions.

Output produced: `scripts/build_event_store.py`, Parquet event files, `artifacts/metrics/event_store_metrics.json`, `artifacts/dashboard/overview.json`, `artifacts/dashboard/funnel.json`, and `artifacts/dashboard/segments.json`.

Validation: Full scans covered 109,950,743 rows across October and November 2019; no unexpected event types were found; generated JSON assets contain aggregates only and no user/session identifiers.

Follow-up: Build the React/Vite dashboard against the generated JSON assets.

### 2026-05-25 - Static Dashboard MVP

Task: Build the first GitHub Pages-ready dashboard UI.

Agent/role: Codex as frontend engineer and reviewer.

Prompt summary: Create a zero-dependency static dashboard because npm is not available locally, bind it to aggregate JSON assets, and verify local rendering in the in-app browser.

Allowed files: `dashboard/`, `.gitignore`, `README.md`, `docs/prompt_log.md`

Inputs used: `artifacts/dashboard/overview.json`, `artifacts/dashboard/funnel.json`, `artifacts/dashboard/segments.json`, dashboard information architecture, and safety boundaries.

Output produced: `dashboard/index.html`, `dashboard/styles.css`, `dashboard/app.js`, README preview instructions, and Git ignore rules that allow lightweight dashboard JSON while keeping raw and processed data ignored.

Validation: Local server loaded the dashboard at `http://localhost:4173/dashboard/`; KPI data loaded; coverage displayed as 2019-10-01 to 2019-11-30; tab switching worked for Overview, Funnel, Segments, and Methodology; Segments rendered 50 aggregate rows.

Follow-up: Add anomaly and AI brief JSON assets, then extend the dashboard tabs.

### 2026-05-25 - Anomaly Radar And AI Brief

Task: Add anomaly detection and an evidence-bound AI business brief to the dashboard.

Agent/role: Codex as analytics engineer and frontend engineer.

Prompt summary: Extend the DuckDB pipeline with rolling anomaly flags and a structured business brief, then add Anomalies and AI Brief tabs to the static dashboard.

Allowed files: `scripts/build_event_store.py`, `artifacts/dashboard/`, `dashboard/`, `README.md`, `docs/`

Inputs used: Full daily aggregates, funnel totals, category rankings, dashboard information architecture, and AI output safety rules.

Output produced: `artifacts/dashboard/anomalies.json`, `artifacts/dashboard/ai_brief.json`, Anomalies tab, and AI Brief tab.

Validation: Local dashboard loaded both new JSON assets; Anomalies rendered 12 cards; AI Brief rendered 3 summary cards and 5 evidence cards; the brief avoids unsupported causal claims.

Follow-up: Add root-cause decomposition for top anomaly dates before generating richer recommendations.

### 2026-05-25 - Retention And Attribution Feasibility

Task: Evaluate and implement retention change and anomaly attribution only where supported by the dataset.

Agent/role: Codex as analytics reviewer and product engineer.

Prompt summary: Determine whether retention and attribution are meaningful with available fields, then add observed month-over-month retention and category-level anomaly contribution decomposition with explicit caveats.

Allowed files: `scripts/build_event_store.py`, `artifacts/dashboard/`, `dashboard/`, `README.md`, `docs/`

Inputs used: `user_id`, monthly event files, daily aggregates, anomaly outputs, and category keys.

Output produced: `artifacts/dashboard/retention.json`, `artifacts/dashboard/attribution.json`, Retention tab, and category contribution section in Anomalies.

Validation: Local dashboard rendered 4 retention KPI cards and 10 category contribution cards; caveats distinguish observed retention from lifecycle retention and contribution decomposition from causal attribution.

Follow-up: Add weekday and brand decomposition if the anomaly investigation needs more depth.

### 2026-05-25 - Anomaly Driver Diagnostics

Task: Add deeper thinking around why the largest anomaly happened, while avoiding unsupported causal claims.

Agent/role: Codex as analytics investigator.

Prompt summary: Analyze whether the anomaly could be related to price changes, returning versus newly observed users, prior 28-day user activity, and event mix.

Allowed files: `scripts/`, `artifacts/dashboard/`, `dashboard/`, `README.md`, `docs/`

Inputs used: Processed Parquet event store, anomaly date 2019-11-17, user IDs, event types, category keys, purchase prices, and 28-day lookback windows.

Output produced: `scripts/analyze_anomaly_drivers.py`, `artifacts/dashboard/anomaly_drivers.json`, Driver Evidence cards, and Price And Mix Diagnostics table in the Anomalies tab.

Validation: Local dashboard rendered 4 driver evidence cards and 12 price/mix diagnostic rows; the analysis distinguishes association from causation and notes that broad discounting is not supported by current aggregate price evidence.

Follow-up: Add brand-level and SKU-level mix decomposition for the top contributing categories.

### 2026-05-25 - Smartphone SKU Deep Dive

Task: Test whether the largest smartphone anomaly looks like a product launch, broad discount, or SKU mix concentration.

Agent/role: Codex as analytics investigator.

Prompt summary: Add smartphone brand trend, product-level contribution, and top-SKU warmup diagnostics for the 2019-11-17 anomaly.

Allowed files: `scripts/analyze_anomaly_drivers.py`, `artifacts/dashboard/anomaly_drivers.json`, `dashboard/`, `docs/`

Inputs used: Processed Parquet event store, smartphone category events, brand, product ID, event type, purchase price, and 7-day baseline window.

Output produced: Extended `anomaly_drivers.json`, Smartphone Brand Trend chart, and Smartphone SKU Drivers table.

Validation: Local dashboard rendered the brand trend SVG and 12 SKU driver rows; top product-level GMV deltas were mostly Apple product IDs and did not show broad average-price declines.

Follow-up: Add SKU metadata mapping only if a reliable external source can map anonymized product IDs to named products.

### 2026-05-25 - Purchase Logging Gap Investigation

Task: Investigate why 2019-11-15 shows zero purchases and zero GMV.

Agent/role: Codex as data quality reviewer.

Prompt summary: Cross-check processed Parquet and raw CSV data for 2019-11-15 event distributions, then update anomaly confidence labels when purchase logging appears missing despite normal view/cart activity.

Allowed files: `scripts/build_event_store.py`, `artifacts/dashboard/`, `docs/`

Inputs used: `data/processed/events_2019-Nov.parquet`, `data/raw/2019-Nov.csv`, anomaly outputs, and daily event distributions.

Output produced: Updated anomaly quality flags and documentation note for the 2019-11-15 purchase logging gap.

Validation: Raw and processed checks both show 0 purchase events on 2019-11-15, while view and cart events are present; GMV, purchase, and view-to-purchase anomalies now show `data_quality`.

Follow-up: Exclude or annotate data-quality dates in future model training and business summaries.

### 2026-05-26 - User Profile And Propensity Layer

Task: Add user profile, lifecycle, value tier, category affinity, and propensity proxy analysis for user-operation data science roles.

Agent/role: Codex as user growth analytics engineer.

Prompt summary: Extend the project with a user-level aggregate profile layer that supports user understanding, segmentation, value identification, behavior prediction proxies, and strategy recommendations without exporting raw user data.

Allowed files: `scripts/`, `artifacts/dashboard/`, `dashboard/`, `README.md`, `docs/`

Inputs used: Processed Parquet event store, `user_id`, event types, category keys, purchase prices, October and November activity windows.

Output produced: `scripts/analyze_user_profile_layer.py`, `artifacts/dashboard/user_profile.json`, Profiles dashboard tab, README output list, validation checklist coverage, and data profile notes.

Validation: Generated aggregate-only user profile JSON; dashboard loads user profile metrics, action segments, lifecycle segments, value tiers, category affinity, and modeling caveats.

Follow-up: Convert rule-based propensity proxies into supervised models only after defining future-window labels, leakage-safe train/test splits, and lift evaluation.
