# Metric Definitions

## Purpose

Define business metrics before implementation so analysis, modeling, dashboard views, and AI summaries use consistent language.

## Core Entities

- Event: one row in the raw behavior log.
- User: unique `user_id`.
- Session: unique `user_session`.
- Product: unique `product_id`.
- Category: `category_code` when present, otherwise `category_id`.
- Brand: `brand` when present.

## Time Grain

Default reporting grain:

- daily for operational monitoring
- weekly for trend summaries
- monthly for portfolio-level context

All outputs must state the covered date range and refresh timestamp.

## Executive Metrics

| Metric | Definition | Notes |
|---|---|---|
| Total events | Count of all events. | Used as activity volume. |
| Active users | Count of distinct `user_id`. | User IDs remain aggregated. |
| Sessions | Count of distinct `user_session`. | Null sessions excluded from session counts. |
| Product views | Count of `event_type = 'view'`. | Funnel denominator candidate. |
| Add-to-cart events | Count of `event_type = 'cart'`. | Can exceed unique users. |
| Purchases | Count of `event_type = 'purchase'`. | Event-level purchase count. |
| Estimated GMV | Sum of `price` for purchase events. | Treat as estimated because quantity is not explicit. |
| Average purchase price | Estimated GMV / purchase events. | Not identical to order AOV. |

## Funnel Metrics

| Metric | Definition | Caveat |
|---|---|---|
| View-to-cart rate | Cart events / view events. | Event-based, not user journey exact. |
| Cart-to-purchase rate | Purchase events / cart events. | Event-based, not cart identity exact. |
| View-to-purchase rate | Purchase events / view events. | High-level conversion proxy. |
| User purchase rate | Users with purchase / active users. | Better user-level conversion proxy. |
| Session purchase rate | Sessions with purchase / sessions. | Requires non-null sessions. |

Funnel metrics must show denominator counts. For user/session funnel analysis, use distinct users or sessions by stage within the same time window.

## Product And Category Metrics

| Metric | Definition |
|---|---|
| Category event share | Category events / total events. |
| Category GMV share | Category purchase GMV / total purchase GMV. |
| Category conversion proxy | Category purchase events / category view events. |
| Brand conversion proxy | Brand purchase events / brand view events. |
| Median viewed price | Median `price` for view events. |
| Median purchased price | Median `price` for purchase events. |

Category and brand metrics should apply minimum volume filtering before ranking.

## Anomaly Metrics

Initial anomaly detection should focus on:

- daily estimated GMV
- daily purchases
- daily active users
- daily view-to-purchase rate
- category-level purchase count
- category-level conversion proxy

Baseline methods:

- rolling 7-day mean and standard deviation
- rolling median absolute deviation
- day-over-day percentage change
- week-over-week percentage change when enough history exists

Each anomaly should include:

- metric name
- observed value
- baseline value
- absolute and percentage change
- affected date or period
- affected segment when applicable
- confidence level
- supporting drilldowns

## AI Business Brief Rules

AI-generated summaries must:

- use only computed metrics and approved aggregates
- state time windows
- separate facts from hypotheses
- include denominator-aware conversion claims
- avoid causal language unless the evidence supports it

Recommended wording:

- "The data shows..."
- "The largest contribution came from..."
- "A plausible hypothesis is..."
- "This should be checked against..."

Avoid wording:

- "This happened because..." without supporting decomposition
- "Customers prefer..." without behavioral evidence
- "Real-time" unless the automation is implemented

