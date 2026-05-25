from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import duckdb


PROCESSED_DIR = Path("data/processed")
DASHBOARD_DIR = Path("artifacts/dashboard")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Analyze likely drivers for a selected anomaly date.")
    parser.add_argument("--processed-dir", default=str(PROCESSED_DIR))
    parser.add_argument("--dashboard-dir", default=str(DASHBOARD_DIR))
    parser.add_argument("--anomaly-date", default="2019-11-17")
    parser.add_argument("--lookback-days", type=int, default=28)
    parser.add_argument("--baseline-days", type=int, default=7)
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


def analyze_user_mix(
    con: duckdb.DuckDBPyConnection,
    relation: str,
    anomaly_date: str,
    lookback_days: int,
) -> dict:
    return query_one(
        con,
        f"""
        WITH events AS (
            SELECT * FROM {relation}
        ),
        anomaly_purchase_users AS (
            SELECT DISTINCT user_id
            FROM events
            WHERE event_date = DATE '{anomaly_date}'
              AND event_type = 'purchase'
        ),
        prior_activity AS (
            SELECT
                user_id,
                MAX(CASE WHEN event_type = 'purchase' THEN 1 ELSE 0 END) AS had_prior_purchase,
                COUNT(*) AS prior_events
            FROM events
            WHERE event_date >= DATE '{anomaly_date}' - INTERVAL {lookback_days} DAY
              AND event_date < DATE '{anomaly_date}'
            GROUP BY user_id
        ),
        classified AS (
            SELECT
                anomaly_purchase_users.user_id,
                COALESCE(prior_activity.prior_events, 0) AS prior_events,
                COALESCE(prior_activity.had_prior_purchase, 0) AS had_prior_purchase
            FROM anomaly_purchase_users
            LEFT JOIN prior_activity USING (user_id)
        )
        SELECT
            COUNT(*) AS anomaly_purchase_users,
            COUNT(*) FILTER (WHERE prior_events > 0) AS active_in_prior_28d,
            COUNT(*) FILTER (WHERE prior_events = 0) AS no_activity_in_prior_28d,
            COUNT(*) FILTER (WHERE had_prior_purchase = 1) AS had_purchase_in_prior_28d,
            ROUND(COUNT(*) FILTER (WHERE prior_events > 0)::DOUBLE / NULLIF(COUNT(*), 0), 6)
                AS active_in_prior_28d_share,
            ROUND(COUNT(*) FILTER (WHERE prior_events = 0)::DOUBLE / NULLIF(COUNT(*), 0), 6)
                AS no_activity_in_prior_28d_share,
            ROUND(COUNT(*) FILTER (WHERE had_prior_purchase = 1)::DOUBLE / NULLIF(COUNT(*), 0), 6)
                AS prior_purchase_share
        FROM classified
        """,
    )


def analyze_event_mix(
    con: duckdb.DuckDBPyConnection,
    relation: str,
    anomaly_date: str,
    baseline_days: int,
) -> list[dict]:
    return query_dicts(
        con,
        f"""
        WITH events AS (
            SELECT * FROM {relation}
        ),
        daily AS (
            SELECT
                event_date,
                event_type,
                COUNT(*) AS event_count
            FROM events
            WHERE event_date BETWEEN DATE '{anomaly_date}' - INTERVAL {baseline_days} DAY AND DATE '{anomaly_date}'
            GROUP BY event_date, event_type
        ),
        baseline AS (
            SELECT event_type, AVG(event_count) AS baseline_7d_avg
            FROM daily
            WHERE event_date < DATE '{anomaly_date}'
            GROUP BY event_type
        ),
        observed AS (
            SELECT event_type, event_count AS observed
            FROM daily
            WHERE event_date = DATE '{anomaly_date}'
        )
        SELECT
            COALESCE(observed.event_type, baseline.event_type) AS event_type,
            COALESCE(observed.observed, 0) AS observed,
            COALESCE(baseline.baseline_7d_avg, 0) AS baseline_7d_avg,
            COALESCE(observed.observed, 0) - COALESCE(baseline.baseline_7d_avg, 0) AS delta,
            ROUND(
                (COALESCE(observed.observed, 0) - COALESCE(baseline.baseline_7d_avg, 0))
                / NULLIF(COALESCE(baseline.baseline_7d_avg, 0), 0),
                6
            ) AS pct_change
        FROM observed
        FULL OUTER JOIN baseline USING (event_type)
        ORDER BY ABS(delta) DESC
        """,
    )


def analyze_category_price_and_contribution(
    con: duckdb.DuckDBPyConnection,
    relation: str,
    anomaly_date: str,
    baseline_days: int,
) -> list[dict]:
    return query_dicts(
        con,
        f"""
        WITH events AS (
            SELECT * FROM {relation}
            WHERE event_type = 'purchase'
              AND price > 0
              AND event_date BETWEEN DATE '{anomaly_date}' - INTERVAL {baseline_days} DAY AND DATE '{anomaly_date}'
        ),
        daily_category AS (
            SELECT
                event_date,
                category_key,
                COUNT(*) AS purchases,
                SUM(price) AS gmv,
                AVG(price) AS avg_purchase_price,
                MEDIAN(price) AS median_purchase_price,
                COUNT(DISTINCT user_id) AS purchase_users
            FROM events
            GROUP BY event_date, category_key
        ),
        baseline AS (
            SELECT
                category_key,
                AVG(purchases) AS baseline_purchases,
                AVG(gmv) AS baseline_gmv,
                AVG(avg_purchase_price) AS baseline_avg_purchase_price,
                AVG(median_purchase_price) AS baseline_median_purchase_price,
                AVG(purchase_users) AS baseline_purchase_users
            FROM daily_category
            WHERE event_date < DATE '{anomaly_date}'
            GROUP BY category_key
        ),
        observed AS (
            SELECT
                category_key,
                purchases AS observed_purchases,
                gmv AS observed_gmv,
                avg_purchase_price AS observed_avg_purchase_price,
                median_purchase_price AS observed_median_purchase_price,
                purchase_users AS observed_purchase_users
            FROM daily_category
            WHERE event_date = DATE '{anomaly_date}'
        )
        SELECT
            COALESCE(observed.category_key, baseline.category_key) AS category_key,
            COALESCE(observed_purchases, 0) AS observed_purchases,
            COALESCE(baseline_purchases, 0) AS baseline_purchases,
            COALESCE(observed_purchases, 0) - COALESCE(baseline_purchases, 0) AS purchase_delta,
            COALESCE(observed_gmv, 0) AS observed_gmv,
            COALESCE(baseline_gmv, 0) AS baseline_gmv,
            COALESCE(observed_gmv, 0) - COALESCE(baseline_gmv, 0) AS gmv_delta,
            observed_avg_purchase_price,
            baseline_avg_purchase_price,
            ROUND(
                (observed_avg_purchase_price - baseline_avg_purchase_price)
                / NULLIF(baseline_avg_purchase_price, 0),
                6
            ) AS avg_price_pct_change,
            observed_median_purchase_price,
            baseline_median_purchase_price,
            ROUND(
                (observed_median_purchase_price - baseline_median_purchase_price)
                / NULLIF(baseline_median_purchase_price, 0),
                6
            ) AS median_price_pct_change,
            COALESCE(observed_purchase_users, 0) AS observed_purchase_users,
            COALESCE(baseline_purchase_users, 0) AS baseline_purchase_users,
            COALESCE(observed_purchase_users, 0) - COALESCE(baseline_purchase_users, 0) AS purchase_user_delta
        FROM observed
        FULL OUTER JOIN baseline USING (category_key)
        WHERE ABS(COALESCE(observed_gmv, 0) - COALESCE(baseline_gmv, 0)) > 0
        ORDER BY ABS(gmv_delta) DESC
        LIMIT 20
        """,
    )


def analyze_prior_funnel_for_anomaly_users(
    con: duckdb.DuckDBPyConnection,
    relation: str,
    anomaly_date: str,
    lookback_days: int,
) -> dict:
    return query_one(
        con,
        f"""
        WITH events AS (
            SELECT * FROM {relation}
        ),
        anomaly_purchase_users AS (
            SELECT DISTINCT user_id
            FROM events
            WHERE event_date = DATE '{anomaly_date}'
              AND event_type = 'purchase'
        ),
        prior AS (
            SELECT
                events.user_id,
                MAX(CASE WHEN event_type = 'view' THEN 1 ELSE 0 END) AS had_prior_view,
                MAX(CASE WHEN event_type = 'cart' THEN 1 ELSE 0 END) AS had_prior_cart,
                MAX(CASE WHEN event_type = 'purchase' THEN 1 ELSE 0 END) AS had_prior_purchase
            FROM events
            INNER JOIN anomaly_purchase_users USING (user_id)
            WHERE event_date >= DATE '{anomaly_date}' - INTERVAL {lookback_days} DAY
              AND event_date < DATE '{anomaly_date}'
            GROUP BY events.user_id
        )
        SELECT
            (SELECT COUNT(*) FROM anomaly_purchase_users) AS anomaly_purchase_users,
            COUNT(*) FILTER (WHERE had_prior_view = 1) AS had_prior_view,
            COUNT(*) FILTER (WHERE had_prior_cart = 1) AS had_prior_cart,
            COUNT(*) FILTER (WHERE had_prior_purchase = 1) AS had_prior_purchase,
            ROUND(COUNT(*) FILTER (WHERE had_prior_view = 1)::DOUBLE / NULLIF((SELECT COUNT(*) FROM anomaly_purchase_users), 0), 6)
                AS prior_view_share,
            ROUND(COUNT(*) FILTER (WHERE had_prior_cart = 1)::DOUBLE / NULLIF((SELECT COUNT(*) FROM anomaly_purchase_users), 0), 6)
                AS prior_cart_share,
            ROUND(COUNT(*) FILTER (WHERE had_prior_purchase = 1)::DOUBLE / NULLIF((SELECT COUNT(*) FROM anomaly_purchase_users), 0), 6)
                AS prior_purchase_share
        FROM prior
        """,
    )


def analyze_smartphone_brand_trend(
    con: duckdb.DuckDBPyConnection,
    relation: str,
    anomaly_date: str,
    baseline_days: int,
) -> list[dict]:
    return query_dicts(
        con,
        f"""
        WITH events AS (
            SELECT *
            FROM {relation}
            WHERE category_key = 'electronics.smartphone'
              AND event_date BETWEEN DATE '{anomaly_date}' - INTERVAL {baseline_days} DAY AND DATE '{anomaly_date}'
        )
        SELECT
            event_date,
            COALESCE(brand, '__missing__') AS brand,
            COUNT(*) FILTER (WHERE event_type = 'view') AS views,
            COUNT(*) FILTER (WHERE event_type = 'cart') AS carts,
            COUNT(*) FILTER (WHERE event_type = 'purchase') AS purchases,
            ROUND(SUM(CASE WHEN event_type = 'purchase' AND price > 0 THEN price ELSE 0 END), 2) AS gmv,
            ROUND(AVG(CASE WHEN event_type = 'purchase' AND price > 0 THEN price END), 2) AS avg_purchase_price
        FROM events
        WHERE COALESCE(brand, '__missing__') IN ('apple', 'samsung', 'xiaomi', 'huawei')
        GROUP BY event_date, brand
        ORDER BY event_date, gmv DESC
        """,
    )


def analyze_smartphone_product_drivers(
    con: duckdb.DuckDBPyConnection,
    relation: str,
    anomaly_date: str,
    baseline_days: int,
) -> list[dict]:
    return query_dicts(
        con,
        f"""
        WITH events AS (
            SELECT *
            FROM {relation}
            WHERE category_key = 'electronics.smartphone'
              AND event_date BETWEEN DATE '{anomaly_date}' - INTERVAL {baseline_days} DAY AND DATE '{anomaly_date}'
        ),
        baseline AS (
            SELECT
                COALESCE(brand, '__missing__') AS brand,
                product_id,
                COUNT(*) FILTER (WHERE event_type = 'view') / {baseline_days}.0 AS baseline_views,
                COUNT(*) FILTER (WHERE event_type = 'cart') / {baseline_days}.0 AS baseline_carts,
                COUNT(*) FILTER (WHERE event_type = 'purchase') / {baseline_days}.0 AS baseline_purchases,
                SUM(CASE WHEN event_type = 'purchase' AND price > 0 THEN price ELSE 0 END) / {baseline_days}.0
                    AS baseline_gmv,
                AVG(CASE WHEN event_type = 'purchase' AND price > 0 THEN price END) AS baseline_avg_purchase_price
            FROM events
            WHERE event_date < DATE '{anomaly_date}'
            GROUP BY brand, product_id
        ),
        observed AS (
            SELECT
                COALESCE(brand, '__missing__') AS brand,
                product_id,
                COUNT(*) FILTER (WHERE event_type = 'view') AS observed_views,
                COUNT(*) FILTER (WHERE event_type = 'cart') AS observed_carts,
                COUNT(*) FILTER (WHERE event_type = 'purchase') AS observed_purchases,
                SUM(CASE WHEN event_type = 'purchase' AND price > 0 THEN price ELSE 0 END) AS observed_gmv,
                AVG(CASE WHEN event_type = 'purchase' AND price > 0 THEN price END) AS observed_avg_purchase_price
            FROM events
            WHERE event_date = DATE '{anomaly_date}'
            GROUP BY brand, product_id
        )
        SELECT
            COALESCE(observed.brand, baseline.brand) AS brand,
            COALESCE(observed.product_id, baseline.product_id) AS product_id,
            COALESCE(observed_views, 0) AS observed_views,
            COALESCE(baseline_views, 0) AS baseline_views,
            COALESCE(observed_views, 0) - COALESCE(baseline_views, 0) AS view_delta,
            COALESCE(observed_carts, 0) AS observed_carts,
            COALESCE(baseline_carts, 0) AS baseline_carts,
            COALESCE(observed_carts, 0) - COALESCE(baseline_carts, 0) AS cart_delta,
            COALESCE(observed_purchases, 0) AS observed_purchases,
            COALESCE(baseline_purchases, 0) AS baseline_purchases,
            COALESCE(observed_purchases, 0) - COALESCE(baseline_purchases, 0) AS purchase_delta,
            COALESCE(observed_gmv, 0) AS observed_gmv,
            COALESCE(baseline_gmv, 0) AS baseline_gmv,
            COALESCE(observed_gmv, 0) - COALESCE(baseline_gmv, 0) AS gmv_delta,
            observed_avg_purchase_price,
            baseline_avg_purchase_price,
            ROUND(
                (observed_avg_purchase_price - baseline_avg_purchase_price)
                / NULLIF(baseline_avg_purchase_price, 0),
                6
            ) AS avg_price_pct_change
        FROM observed
        FULL OUTER JOIN baseline USING (brand, product_id)
        ORDER BY gmv_delta DESC
        LIMIT 20
        """,
    )


def analyze_top_product_warmup(
    con: duckdb.DuckDBPyConnection,
    relation: str,
    anomaly_date: str,
    baseline_days: int,
) -> list[dict]:
    top_products = analyze_smartphone_product_drivers(con, relation, anomaly_date, baseline_days)[:8]
    if not top_products:
        return []
    product_ids = ",".join(str(row["product_id"]) for row in top_products)
    return query_dicts(
        con,
        f"""
        WITH events AS (
            SELECT *
            FROM {relation}
            WHERE category_key = 'electronics.smartphone'
              AND product_id IN ({product_ids})
              AND event_date BETWEEN DATE '{anomaly_date}' - INTERVAL {baseline_days} DAY AND DATE '{anomaly_date}'
        )
        SELECT
            event_date,
            COALESCE(brand, '__missing__') AS brand,
            product_id,
            COUNT(*) FILTER (WHERE event_type = 'view') AS views,
            COUNT(*) FILTER (WHERE event_type = 'cart') AS carts,
            COUNT(*) FILTER (WHERE event_type = 'purchase') AS purchases,
            ROUND(SUM(CASE WHEN event_type = 'purchase' AND price > 0 THEN price ELSE 0 END), 2) AS gmv
        FROM events
        GROUP BY event_date, brand, product_id
        ORDER BY product_id, event_date
        """,
    )


def main() -> None:
    args = parse_args()
    processed_dir = Path(args.processed_dir)
    dashboard_dir = Path(args.dashboard_dir)
    relation = parquet_relation(processed_dir)

    con = duckdb.connect()
    con.execute(f"SET memory_limit = '{args.memory_limit}'")
    con.execute("SET threads = 4")

    user_mix = analyze_user_mix(con, relation, args.anomaly_date, args.lookback_days)
    event_mix = analyze_event_mix(con, relation, args.anomaly_date, args.baseline_days)
    category_drivers = analyze_category_price_and_contribution(
        con,
        relation,
        args.anomaly_date,
        args.baseline_days,
    )
    prior_funnel = analyze_prior_funnel_for_anomaly_users(
        con,
        relation,
        args.anomaly_date,
        args.lookback_days,
    )
    smartphone_brand_trend = analyze_smartphone_brand_trend(
        con,
        relation,
        args.anomaly_date,
        args.baseline_days,
    )
    smartphone_product_drivers = analyze_smartphone_product_drivers(
        con,
        relation,
        args.anomaly_date,
        args.baseline_days,
    )
    top_product_warmup = analyze_top_product_warmup(
        con,
        relation,
        args.anomaly_date,
        args.baseline_days,
    )

    payload = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "anomaly_date": args.anomaly_date,
        "lookback_days": args.lookback_days,
        "baseline_days": args.baseline_days,
        "method": "Evidence-based driver diagnostics from Parquet aggregates.",
        "user_mix": user_mix,
        "prior_funnel_for_anomaly_purchase_users": prior_funnel,
        "event_mix": event_mix,
        "category_price_and_contribution": category_drivers,
        "smartphone_brand_trend": smartphone_brand_trend,
        "smartphone_product_drivers": smartphone_product_drivers,
        "top_product_warmup": top_product_warmup,
        "interpretation_rules": [
            "Price movement is evidence of association, not proof that price caused the anomaly.",
            "Users without prior 28-day activity are not guaranteed new customers because earlier history is unavailable.",
            "Category contribution explains where the metric changed, not why external demand changed.",
            "Promotion, inventory, ad spend, and competitor activity are not present in the dataset.",
        ],
    }
    write_json(dashboard_dir / "anomaly_drivers.json", payload)
    print(f"Wrote {dashboard_dir / 'anomaly_drivers.json'}")


if __name__ == "__main__":
    main()
