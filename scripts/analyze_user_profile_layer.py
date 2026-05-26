from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import duckdb


PROCESSED_DIR = Path("data/processed")
DASHBOARD_DIR = Path("artifacts/dashboard")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build aggregate user profile and propensity diagnostics.")
    parser.add_argument("--processed-dir", default=str(PROCESSED_DIR))
    parser.add_argument("--dashboard-dir", default=str(DASHBOARD_DIR))
    parser.add_argument("--memory-limit", default="4GB")
    return parser.parse_args()


def query_dicts(con: duckdb.DuckDBPyConnection, sql: str) -> list[dict]:
    rows = con.execute(sql).fetchall()
    cols = [desc[0] for desc in con.description]
    return [dict(zip(cols, row)) for row in rows]


def query_one(con: duckdb.DuckDBPyConnection, sql: str) -> dict:
    rows = query_dicts(con, sql)
    return rows[0] if rows else {}


def write_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")


def parquet_relation(processed_dir: Path) -> str:
    pattern = str(processed_dir / "events_*.parquet").replace("'", "''")
    return f"read_parquet('{pattern}')"


def build_user_features_sql(relation: str) -> str:
    return f"""
        WITH events AS (
            SELECT * FROM {relation}
        ),
        user_features AS (
            SELECT
                user_id,
                MIN(event_date) AS first_event_date,
                MAX(event_date) AS last_event_date,
                COUNT(DISTINCT event_date) AS active_days,
                COUNT(*) AS total_events,
                COUNT(*) FILTER (WHERE event_type = 'view') AS views,
                COUNT(*) FILTER (WHERE event_type = 'cart') AS carts,
                COUNT(*) FILTER (WHERE event_type = 'purchase') AS purchases,
                ROUND(SUM(CASE WHEN event_type = 'purchase' AND price > 0 THEN price ELSE 0 END), 2) AS gmv,
                COUNT(DISTINCT strftime(event_date, '%Y-%m')) AS active_months,
                COUNT(DISTINCT CASE WHEN event_type = 'purchase' THEN strftime(event_date, '%Y-%m') END)
                    AS purchase_months,
                MAX(CASE WHEN strftime(event_date, '%Y-%m') = '2019-10' THEN 1 ELSE 0 END) AS active_oct,
                MAX(CASE WHEN strftime(event_date, '%Y-%m') = '2019-11' THEN 1 ELSE 0 END) AS active_nov,
                MAX(CASE WHEN strftime(event_date, '%Y-%m') = '2019-10' AND event_type = 'purchase' THEN 1 ELSE 0 END)
                    AS purchased_oct,
                MAX(CASE WHEN strftime(event_date, '%Y-%m') = '2019-11' AND event_type = 'purchase' THEN 1 ELSE 0 END)
                    AS purchased_nov,
                MAX(CASE WHEN strftime(event_date, '%Y-%m') = '2019-11' AND event_type = 'cart' THEN 1 ELSE 0 END)
                    AS carted_nov
            FROM events
            GROUP BY user_id
        ),
        enriched AS (
            SELECT
                *,
                DATE_DIFF('day', last_event_date, DATE '2019-11-30') AS recency_days,
                CASE
                    WHEN purchases > 0 THEN 'buyer'
                    WHEN carts > 0 THEN 'cart_no_purchase'
                    ELSE 'browser_only'
                END AS conversion_stage,
                CASE
                    WHEN active_oct = 1 AND active_nov = 1 THEN 'retained_active'
                    WHEN active_oct = 1 AND active_nov = 0 THEN 'churn_risk_observed'
                    WHEN active_oct = 0 AND active_nov = 1 THEN 'observed_new_in_nov'
                    ELSE 'other'
                END AS lifecycle_segment,
                CASE
                    WHEN purchased_oct = 1 AND purchased_nov = 1 THEN 'repeat_purchaser'
                    WHEN purchased_oct = 1 AND active_nov = 1 AND purchased_nov = 0 THEN 'reactivated_non_repeat'
                    WHEN purchased_oct = 1 AND active_nov = 0 THEN 'purchaser_churn_risk'
                    WHEN purchased_oct = 0 AND purchased_nov = 1 THEN 'new_purchase_in_nov'
                    ELSE 'non_purchase_user'
                END AS purchase_segment,
                CASE
                    WHEN purchases = 0 AND carted_nov = 1 THEN 'high_intent_unconverted'
                    WHEN purchased_oct = 1 AND active_nov = 1 AND purchased_nov = 0 THEN 'repeat_purchase_candidate'
                    WHEN active_oct = 1 AND active_nov = 0 THEN 'winback_candidate'
                    WHEN purchased_nov = 1 AND purchase_months = 1 THEN 'new_buyer_nurture'
                    WHEN purchase_months = 2 THEN 'loyal_buyer'
                    ELSE 'monitor'
                END AS action_segment
            FROM user_features
        )
        SELECT * FROM enriched
    """


def segment_counts(con: duckdb.DuckDBPyConnection, features_sql: str, column: str) -> list[dict]:
    return query_dicts(
        con,
        f"""
        WITH users AS ({features_sql})
        SELECT
            {column} AS segment,
            COUNT(*) AS users,
            ROUND(AVG(active_days), 2) AS avg_active_days,
            ROUND(AVG(total_events), 2) AS avg_events,
            SUM(purchases) AS purchases,
            ROUND(SUM(gmv), 2) AS gmv
        FROM users
        GROUP BY {column}
        ORDER BY users DESC
        """,
    )


def value_tiers(con: duckdb.DuckDBPyConnection, features_sql: str) -> list[dict]:
    return query_dicts(
        con,
        f"""
        WITH users AS ({features_sql}),
        buyers AS (
            SELECT
                *,
                NTILE(5) OVER (ORDER BY gmv) AS value_ntile
            FROM users
            WHERE purchases > 0 AND gmv > 0
        )
        SELECT
            CASE value_ntile
                WHEN 5 THEN 'top_20_value'
                WHEN 4 THEN 'high_value'
                WHEN 3 THEN 'mid_value'
                WHEN 2 THEN 'low_value'
                ELSE 'bottom_20_value'
            END AS value_tier,
            COUNT(*) AS users,
            SUM(purchases) AS purchases,
            ROUND(SUM(gmv), 2) AS gmv,
            ROUND(AVG(gmv), 2) AS avg_user_gmv,
            ROUND(AVG(active_days), 2) AS avg_active_days
        FROM buyers
        GROUP BY value_ntile
        ORDER BY value_ntile DESC
        """,
    )


def category_affinity(con: duckdb.DuckDBPyConnection, relation: str) -> list[dict]:
    return query_dicts(
        con,
        f"""
        WITH events AS (
            SELECT * FROM {relation}
        ),
        category_user AS (
            SELECT
                category_key,
                user_id,
                COUNT(*) FILTER (WHERE event_type = 'view') AS views,
                COUNT(*) FILTER (WHERE event_type = 'cart') AS carts,
                COUNT(*) FILTER (WHERE event_type = 'purchase') AS purchases,
                SUM(CASE WHEN event_type = 'purchase' AND price > 0 THEN price ELSE 0 END) AS gmv
            FROM events
            GROUP BY category_key, user_id
        )
        SELECT
            category_key,
            COUNT(*) AS engaged_users,
            COUNT(*) FILTER (WHERE purchases > 0) AS purchase_users,
            ROUND(COUNT(*) FILTER (WHERE purchases > 0)::DOUBLE / NULLIF(COUNT(*), 0), 6)
                AS category_user_purchase_rate,
            SUM(views) AS views,
            SUM(carts) AS carts,
            SUM(purchases) AS purchases,
            ROUND(SUM(gmv), 2) AS gmv
        FROM category_user
        GROUP BY category_key
        HAVING COUNT(*) >= 1000
        ORDER BY gmv DESC
        LIMIT 30
        """,
    )


def action_recommendations(action_segments: list[dict]) -> list[dict]:
    recommendation_map = {
        "high_intent_unconverted": "Prioritize cart recovery, price assurance, and personalized product reminders.",
        "repeat_purchase_candidate": "Use replenishment, cross-sell, or membership benefits to convert active prior buyers.",
        "winback_candidate": "Use lightweight reactivation campaigns; validate channel cost before scaling.",
        "new_buyer_nurture": "Guide first-time buyers toward second purchase with category affinity and service messaging.",
        "loyal_buyer": "Protect experience and use premium category recommendations rather than broad discounts.",
        "monitor": "Keep as baseline population for trend monitoring and future segmentation refinement.",
    }
    return [
        {
            "segment": row["segment"],
            "users": row["users"],
            "recommended_action": recommendation_map.get(row["segment"], "Monitor segment behavior."),
            "evidence": f"{row['users']:,} users; {row['purchases']:,} purchase events; GMV {row['gmv']:,.2f}.",
        }
        for row in action_segments
    ]


def main() -> None:
    args = parse_args()
    processed_dir = Path(args.processed_dir)
    dashboard_dir = Path(args.dashboard_dir)

    con = duckdb.connect()
    con.execute(f"SET memory_limit = '{args.memory_limit}'")
    con.execute("SET threads = 4")

    relation = parquet_relation(processed_dir)
    features_sql = build_user_features_sql(relation)

    lifecycle = segment_counts(con, features_sql, "lifecycle_segment")
    conversion = segment_counts(con, features_sql, "conversion_stage")
    purchase = segment_counts(con, features_sql, "purchase_segment")
    actions = segment_counts(con, features_sql, "action_segment")
    tiers = value_tiers(con, features_sql)
    affinity = category_affinity(con, relation)

    summary = query_one(
        con,
        f"""
        WITH users AS ({features_sql})
        SELECT
            COUNT(*) AS total_users,
            COUNT(*) FILTER (WHERE purchases > 0) AS purchase_users,
            COUNT(*) FILTER (WHERE carts > 0 AND purchases = 0) AS cart_no_purchase_users,
            COUNT(*) FILTER (WHERE active_oct = 1 AND active_nov = 1) AS retained_active_users,
            COUNT(*) FILTER (WHERE active_oct = 1 AND active_nov = 0) AS churn_risk_observed_users,
            COUNT(*) FILTER (WHERE active_oct = 0 AND active_nov = 1) AS observed_new_nov_users,
            ROUND(AVG(active_days), 2) AS avg_active_days,
            ROUND(AVG(total_events), 2) AS avg_events_per_user,
            ROUND(SUM(gmv), 2) AS total_gmv
        FROM users
        """,
    )

    payload = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "method": "Aggregate user profile and propensity layer from user-level behavior features.",
        "summary": summary,
        "segments": {
            "lifecycle": lifecycle,
            "conversion_stage": conversion,
            "purchase": purchase,
            "action": actions,
            "value_tiers": tiers,
            "category_affinity": affinity,
        },
        "recommended_actions": action_recommendations(actions),
        "caveats": [
            "This layer publishes aggregate segment metrics only; user-level features are not exported.",
            "Observed-new users are new to the downloaded two-month window, not guaranteed new customers.",
            "Propensity segments are rule-based proxies; supervised propensity models require labels and future validation windows.",
            "LTV is approximated by observed purchase GMV because margin, cost, and longer purchase history are unavailable.",
        ],
    }
    write_json(dashboard_dir / "user_profile.json", payload)
    print(f"Wrote {dashboard_dir / 'user_profile.json'}")


if __name__ == "__main__":
    main()

