# Dashboard Information Architecture

## Purpose

Define the first GitHub Pages dashboard before frontend implementation. The dashboard should feel like a working analytics product, not a static project poster.

## Audience

Primary:

- data science recruiters
- analytics hiring managers
- risk, growth, and business analytics interviewers

Secondary:

- technical reviewers who want to inspect reproducibility, validation, and AI workflow discipline

## Product Positioning

Name:

AI E-Commerce Growth Analytics Agent

One-line description:

An AI-assisted analytics system that converts large-scale e-commerce behavior logs into funnel diagnostics, anomaly explanations, and business briefs.

## Navigation

Top-level tabs:

- Overview
- Funnel
- Segments
- Anomalies
- AI Brief
- Methodology

## Page 1: Overview

Goal:

Give a fast read of business health and data freshness.

Components:

- date range selector or static coverage label
- refresh timestamp
- KPI strip:
  - total events
  - active users
  - sessions
  - purchases
  - estimated GMV
  - user purchase rate
- daily trend chart:
  - events
  - purchases
  - estimated GMV
- top category table with volume, GMV, and conversion proxy

Data source:

- `artifacts/dashboard/overview.json`

Safety:

- no raw rows
- no user or session identifiers

## Page 2: Funnel

Goal:

Show where conversion is gained or lost.

Components:

- event-based funnel:
  - view
  - cart
  - purchase
- user-based funnel:
  - active users
  - users with cart
  - users with purchase
- session-based funnel when session quality is sufficient
- category funnel comparison
- denominator callouts for every rate

Data source:

- `artifacts/dashboard/funnel.json`

Safety:

- only aggregate counts and rates
- exclude small denominator segments

## Page 3: Segments

Goal:

Identify which product categories and brands drive activity, GMV, and conversion.

Components:

- category performance table
- brand performance table with minimum volume filtering
- price distribution summaries
- contribution waterfall or bar chart for GMV movement

Data source:

- `artifacts/dashboard/segments.json`

Safety:

- brand/category rows must pass minimum volume thresholds
- no user-level segment export

## Page 4: Anomalies

Goal:

Surface metric movements that deserve investigation.

Components:

- anomaly cards:
  - metric
  - date
  - observed value
  - baseline
  - percent change
  - confidence
- trend chart with anomaly markers
- segment contribution table
- suggested follow-up checks

Data source:

- `artifacts/dashboard/anomalies.json`

Safety:

- explanations must separate facts from hypotheses
- small-volume anomalies should be hidden or labeled low confidence

## Page 5: AI Brief

Goal:

Show how computed metrics become a business-readable weekly or monthly brief.

Components:

- executive summary
- metric highlights
- anomaly explanation
- recommended follow-up analyses
- evidence table linking claims to metrics

Data source:

- `artifacts/dashboard/ai_brief.json`

Safety:

- AI brief must be generated from structured metrics
- no unsupported causal claims
- include data coverage and generation timestamp

## Page 6: Methodology

Goal:

Make the Codex-assisted engineering workflow visible to recruiters and technical reviewers.

Components:

- project architecture diagram
- data pipeline steps
- Codex context management summary
- role-based agent workflow
- validation checklist highlights
- GitHub repository link

Data source:

- static documentation summaries
- selected validation metadata

Safety:

- no secrets, tokens, or local credential paths
- no raw data samples unless intentionally anonymized and below the sample limit

## Responsive Design Requirements

- KPI strip should wrap cleanly on mobile.
- Tables should support horizontal scrolling or compact ranking views.
- Charts should have fixed-height containers.
- Dashboard should show a clear empty state before data is available.
- Data freshness should remain visible on all primary pages.

## MVP Release Criteria

- Dashboard builds locally.
- Overview and Funnel pages render from static JSON.
- Data freshness and date range are visible.
- No raw event-level data is included in frontend assets.
- Desktop and mobile screenshots are verified.
- README links to the live GitHub Pages deployment once available.

