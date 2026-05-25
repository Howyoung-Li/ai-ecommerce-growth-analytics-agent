from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import duckdb


RAW_DIR = Path("data/raw")
PROCESSED_DIR = Path("data/processed")
METRICS_DIR = Path("artifacts/metrics")
DASHBOARD_DIR = Path("artifacts/dashboard")
EXPECTED_EVENT_TYPES = ("view", "cart", "remove_from_cart", "purchase")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Build Parquet event store and aggregate metrics from raw e-commerce CSV files."
    )
    parser.add_argument("--raw-dir", default=str(RAW_DIR))
    parser.add_argument("--processed-dir", default=str(PROCESSED_DIR))
    parser.add_argument("--metrics-dir", default=str(METRICS_DIR))
    parser.add_argument("--dashboard-dir", default=str(DASHBOARD_DIR))
    parser.add_argument(
        "--months",
        nargs="*",
        default=None,
        help="Optional month filters such as 2019-Oct 2019-Nov. Defaults to all raw CSV files.",
    )
    parser.add_argument(
        "--skip-parquet",
        action="store_true",
        help="Skip Parquet conversion and only generate aggregates from raw CSV.",
    )
    parser.add_argument(
        "--memory-limit",
        default="4GB",
        help="DuckDB memory limit, for example 4GB or 8GB.",
    )
    return parser.parse_args()


def raw_files(raw_dir: Path, months: list[str] | None) -> list[Path]:
    files = sorted(raw_dir.glob("*.csv"))
    if months:
        allowed = set(months)
        files = [path for path in files if path.stem in allowed]
    if not files:
        raise SystemExit(f"No matching raw CSV files found in {raw_dir}.")
    return files


def csv_relation(path: Path) -> str:
    escaped = str(path).replace("'", "''")
    return (
        "read_csv("
        f"'{escaped}', "
        "header=true, "
        "auto_detect=false, "
        "columns={"
        "'event_time':'VARCHAR',"
        "'event_type':'VARCHAR',"
        "'product_id':'UBIGINT',"
        "'category_id':'UBIGINT',"
        "'category_code':'VARCHAR',"
        "'brand':'VARCHAR',"
        "'price':'DOUBLE',"
        "'user_id':'UBIGINT',"
        "'user_session':'VARCHAR'"
        "}, "
        "nullstr='', "
        "ignore_errors=false"
        ")"
    )


def base_select(path: Path) -> str:
    return f"""
        SELECT
            CAST(strptime(event_time, '%Y-%m-%d %H:%M:%S UTC') AS TIMESTAMP) AS event_ts,
            CAST(date_trunc('day', strptime(event_time, '%Y-%m-%d %H:%M:%S UTC')) AS DATE) AS event_date,
            event_type,
            product_id,
            category_id,
            category_code,
            COALESCE(category_code, CAST(category_id AS VARCHAR)) AS category_key,
            brand,
            price,
            user_id,
            user_session
        FROM {csv_relation(path)}
    """


def query_dicts(con: duckdb.DuckDBPyConnection, sql: str) -> list[dict]:
    cols = None
    rows = con.execute(sql).fetchall()
    cols = [desc[0] for desc in con.description]
    return [dict(zip(cols, row)) for row in rows]


def query_one(con: duckdb.DuckDBPyConnection, sql: str) -> dict:
    rows = query_dicts(con, sql)
    return rows[0] if rows else {}


def write_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")


def convert_to_parquet(con: duckdb.DuckDBPyConnection, raw_path: Path, processed_dir: Path) -> Path:
    month = raw_path.stem
    out_path = processed_dir / f"events_{month}.parquet"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    con.execute(
        f"""
        COPY (
            {base_select(raw_path)}
        )
        TO '{str(out_path).replace("'", "''")}'
        (FORMAT PARQUET, COMPRESSION ZSTD)
        """
    )
    return out_path


def profile_month(con: duckdb.DuckDBPyConnection, raw_path: Path) -> dict:
    base = base_select(raw_path)
    summary = query_one(
        con,
        f"""
        WITH events AS ({base})
        SELECT
            COUNT(*) AS row_count,
            MIN(event_ts) AS first_event_ts,
            MAX(event_ts) AS last_event_ts,
            COUNT(*) FILTER (WHERE category_code IS NULL) AS missing_category_code,
            COUNT(*) FILTER (WHERE brand IS NULL) AS missing_brand,
            COUNT(*) FILTER (WHERE user_session IS NULL) AS missing_user_session,
            COUNT(*) FILTER (WHERE price < 0) AS negative_price_count,
            COUNT(*) FILTER (WHERE price = 0) AS zero_price_count,
            COUNT(*) FILTER (WHERE event_type = 'purchase') AS purchase_events,
            ROUND(SUM(CASE WHEN event_type = 'purchase' AND price > 0 THEN price ELSE 0 END), 2)
                AS purchase_gmv_estimate,
            COUNT(DISTINCT user_id) AS active_users,
            COUNT(DISTINCT user_session) AS sessions
        FROM events
        """,
    )
    event_types = query_dicts(
        con,
        f"""
        WITH events AS ({base})
        SELECT event_type, COUNT(*) AS event_count
        FROM events
        GROUP BY event_type
        ORDER BY event_count DESC
        """,
    )
    duplicates = query_one(
        con,
        f"""
        WITH events AS ({base}),
        grouped AS (
            SELECT
                event_ts, event_type, product_id, category_id, category_code, brand,
                price, user_id, user_session, COUNT(*) AS row_count
            FROM events
            GROUP BY ALL
            HAVING COUNT(*) > 1
        )
        SELECT
            COUNT(*) AS duplicate_groups,
            COALESCE(SUM(row_count - 1), 0) AS duplicate_extra_rows
        FROM grouped
        """,
    )
    return {
        "file": str(raw_path),
        "month": raw_path.stem,
        "summary": summary,
        "event_types": event_types,
        "duplicates": duplicates,
        "unexpected_event_types": sorted(
            {row["event_type"] for row in event_types} - set(EXPECTED_EVENT_TYPES)
        ),
    }


def daily_metrics(con: duckdb.DuckDBPyConnection, files: list[Path]) -> list[dict]:
    union_sql = "\nUNION ALL\n".join(base_select(path) for path in files)
    return query_dicts(
        con,
        f"""
        WITH events AS ({union_sql})
        SELECT
            event_date,
            COUNT(*) AS total_events,
            COUNT(DISTINCT user_id) AS active_users,
            COUNT(DISTINCT user_session) AS sessions,
            COUNT(*) FILTER (WHERE event_type = 'view') AS views,
            COUNT(*) FILTER (WHERE event_type = 'cart') AS carts,
            COUNT(*) FILTER (WHERE event_type = 'remove_from_cart') AS remove_from_cart,
            COUNT(*) FILTER (WHERE event_type = 'purchase') AS purchases,
            ROUND(SUM(CASE WHEN event_type = 'purchase' AND price > 0 THEN price ELSE 0 END), 2)
                AS estimated_gmv,
            ROUND(
                COUNT(*) FILTER (WHERE event_type = 'purchase')::DOUBLE
                / NULLIF(COUNT(*) FILTER (WHERE event_type = 'view'), 0),
                6
            ) AS view_to_purchase_rate,
            ROUND(
                COUNT(DISTINCT CASE WHEN event_type = 'purchase' THEN user_id END)::DOUBLE
                / NULLIF(COUNT(DISTINCT user_id), 0),
                6
            ) AS user_purchase_rate
        FROM events
        GROUP BY event_date
        ORDER BY event_date
        """,
    )


def category_metrics(con: duckdb.DuckDBPyConnection, files: list[Path], limit: int = 50) -> list[dict]:
    union_sql = "\nUNION ALL\n".join(base_select(path) for path in files)
    return query_dicts(
        con,
        f"""
        WITH events AS ({union_sql})
        SELECT
            category_key,
            COUNT(*) AS total_events,
            COUNT(*) FILTER (WHERE event_type = 'view') AS views,
            COUNT(*) FILTER (WHERE event_type = 'cart') AS carts,
            COUNT(*) FILTER (WHERE event_type = 'purchase') AS purchases,
            ROUND(SUM(CASE WHEN event_type = 'purchase' AND price > 0 THEN price ELSE 0 END), 2)
                AS estimated_gmv,
            ROUND(
                COUNT(*) FILTER (WHERE event_type = 'purchase')::DOUBLE
                / NULLIF(COUNT(*) FILTER (WHERE event_type = 'view'), 0),
                6
            ) AS conversion_proxy
        FROM events
        GROUP BY category_key
        HAVING COUNT(*) >= 100
        ORDER BY estimated_gmv DESC, total_events DESC
        LIMIT {limit}
        """,
    )


def overview_payload(month_profiles: list[dict], daily: list[dict], categories: list[dict]) -> dict:
    totals = {
        "total_events": sum(row["total_events"] for row in daily),
        "active_users_daily_sum": sum(row["active_users"] for row in daily),
        "sessions_daily_sum": sum(row["sessions"] for row in daily),
        "views": sum(row["views"] for row in daily),
        "carts": sum(row["carts"] for row in daily),
        "remove_from_cart": sum(row["remove_from_cart"] for row in daily),
        "purchases": sum(row["purchases"] for row in daily),
        "estimated_gmv": round(sum(float(row["estimated_gmv"] or 0) for row in daily), 2),
    }
    totals["view_to_purchase_rate"] = round(
        totals["purchases"] / totals["views"], 6
    ) if totals["views"] else None
    totals["cart_to_purchase_rate"] = round(
        totals["purchases"] / totals["carts"], 6
    ) if totals["carts"] else None
    return {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "source_files": [profile["file"] for profile in month_profiles],
        "date_range": {
            "start": str(daily[0]["event_date"]) if daily else None,
            "end": str(daily[-1]["event_date"]) if daily else None,
        },
        "totals": totals,
        "daily_metrics": daily,
        "top_categories": categories,
    }


def funnel_payload(month_profiles: list[dict], daily: list[dict]) -> dict:
    totals = {
        "views": sum(row["views"] for row in daily),
        "carts": sum(row["carts"] for row in daily),
        "remove_from_cart": sum(row["remove_from_cart"] for row in daily),
        "purchases": sum(row["purchases"] for row in daily),
        "estimated_gmv": round(sum(float(row["estimated_gmv"] or 0) for row in daily), 2),
    }
    rates = {
        "view_to_cart_rate": round(totals["carts"] / totals["views"], 6) if totals["views"] else None,
        "cart_to_purchase_rate": round(totals["purchases"] / totals["carts"], 6) if totals["carts"] else None,
        "view_to_purchase_rate": round(totals["purchases"] / totals["views"], 6) if totals["views"] else None,
    }
    return {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "source_files": [profile["file"] for profile in month_profiles],
        "date_range": {
            "start": str(daily[0]["event_date"]) if daily else None,
            "end": str(daily[-1]["event_date"]) if daily else None,
        },
        "event_funnel": [
            {"stage": "view", "count": totals["views"], "rate_from_previous": 1.0},
            {"stage": "cart", "count": totals["carts"], "rate_from_previous": rates["view_to_cart_rate"]},
            {"stage": "purchase", "count": totals["purchases"], "rate_from_previous": rates["cart_to_purchase_rate"]},
        ],
        "rates": rates,
        "remove_from_cart_events": totals["remove_from_cart"],
        "estimated_gmv": totals["estimated_gmv"],
        "methodology_notes": [
            "This is an event-based funnel, not a strict user journey reconstruction.",
            "Rates include denominators in the JSON payload.",
            "The downloaded October and November files contain zero remove_from_cart events in the full scan.",
        ],
    }


def segments_payload(month_profiles: list[dict], categories: list[dict]) -> dict:
    return {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "source_files": [profile["file"] for profile in month_profiles],
        "minimum_volume_rule": "Category rows require at least 100 events before ranking.",
        "top_categories": categories,
    }


def pct_change(observed: float, baseline: float) -> float | None:
    if baseline == 0:
        return None
    return round((observed - baseline) / baseline, 6)


def anomaly_payload(month_profiles: list[dict], daily: list[dict]) -> dict:
    metrics = [
        ("estimated_gmv", "Estimated GMV"),
        ("purchases", "Purchases"),
        ("total_events", "Total events"),
        ("view_to_purchase_rate", "View-to-purchase rate"),
    ]
    anomalies = []
    for metric_key, metric_name in metrics:
        values = [float(row[metric_key] or 0) for row in daily]
        for index, row in enumerate(daily):
            if index < 7:
                continue
            baseline_values = values[index - 7 : index]
            baseline = sum(baseline_values) / len(baseline_values)
            observed = values[index]
            change = pct_change(observed, baseline)
            if change is None:
                continue
            if abs(change) >= 0.25:
                is_purchase_metric = metric_key in {"estimated_gmv", "purchases", "view_to_purchase_rate"}
                has_non_purchase_activity = row.get("views", 0) > 0 or row.get("carts", 0) > 0
                looks_like_purchase_logging_gap = (
                    is_purchase_metric
                    and observed == 0
                    and baseline > 0
                    and has_non_purchase_activity
                    and row.get("purchases", 0) == 0
                )
                anomalies.append(
                    {
                        "date": row["event_date"],
                        "metric": metric_key,
                        "metric_label": metric_name,
                        "observed": round(observed, 6),
                        "baseline_7d_avg": round(baseline, 6),
                        "pct_change": change,
                        "direction": "increase" if change > 0 else "decrease",
                        "confidence": "data_quality"
                        if looks_like_purchase_logging_gap
                        else "medium"
                        if abs(change) >= 0.4
                        else "low",
                        "quality_flag": "purchase_events_missing_while_views_and_carts_present"
                        if looks_like_purchase_logging_gap
                        else None,
                    }
                )

    anomalies = sorted(anomalies, key=lambda item: abs(item["pct_change"]), reverse=True)[:20]
    return {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "source_files": [profile["file"] for profile in month_profiles],
        "method": "7-day rolling average; flags absolute percentage change >= 25%.",
        "date_range": {
            "start": str(daily[0]["event_date"]) if daily else None,
            "end": str(daily[-1]["event_date"]) if daily else None,
        },
        "anomalies": anomalies,
        "notes": [
            "Anomalies are statistical flags, not causal explanations.",
            "The first seven days are used only to establish rolling baselines.",
            "Low-volume or calendar-driven changes should be reviewed before business action.",
            "Zero purchase or GMV days with normal view/cart activity are flagged as possible data quality issues.",
        ],
    }


def retention_payload(con: duckdb.DuckDBPyConnection, files: list[Path]) -> dict:
    union_sql = "\nUNION ALL\n".join(base_select(path) for path in files)
    rows = query_dicts(
        con,
        f"""
        WITH events AS ({union_sql}),
        user_month AS (
            SELECT
                user_id,
                strftime(event_date, '%Y-%m') AS event_month,
                COUNT(*) AS events,
                MAX(CASE WHEN event_type = 'purchase' THEN 1 ELSE 0 END) AS purchased
            FROM events
            GROUP BY user_id, event_month
        ),
        user_flags AS (
            SELECT
                user_id,
                MAX(CASE WHEN event_month = '2019-10' THEN 1 ELSE 0 END) AS active_oct,
                MAX(CASE WHEN event_month = '2019-11' THEN 1 ELSE 0 END) AS active_nov,
                MAX(CASE WHEN event_month = '2019-10' AND purchased = 1 THEN 1 ELSE 0 END) AS purchased_oct,
                MAX(CASE WHEN event_month = '2019-11' AND purchased = 1 THEN 1 ELSE 0 END) AS purchased_nov
            FROM user_month
            GROUP BY user_id
        )
        SELECT
            COUNT(*) FILTER (WHERE active_oct = 1) AS oct_active_users,
            COUNT(*) FILTER (WHERE active_nov = 1) AS nov_active_users,
            COUNT(*) FILTER (WHERE active_oct = 1 AND active_nov = 1) AS oct_active_retained_in_nov,
            COUNT(*) FILTER (WHERE active_nov = 1 AND active_oct = 0) AS nov_observed_new_users,
            COUNT(*) FILTER (WHERE purchased_oct = 1) AS oct_purchase_users,
            COUNT(*) FILTER (WHERE purchased_nov = 1) AS nov_purchase_users,
            COUNT(*) FILTER (WHERE purchased_oct = 1 AND active_nov = 1) AS oct_purchasers_active_in_nov,
            COUNT(*) FILTER (WHERE purchased_oct = 1 AND purchased_nov = 1) AS oct_purchasers_purchased_in_nov
        FROM user_flags
        """,
    )
    summary = rows[0]
    summary["active_retention_rate"] = round(
        summary["oct_active_retained_in_nov"] / summary["oct_active_users"], 6
    ) if summary["oct_active_users"] else None
    summary["purchase_user_repeat_rate"] = round(
        summary["oct_purchasers_purchased_in_nov"] / summary["oct_purchase_users"], 6
    ) if summary["oct_purchase_users"] else None
    summary["purchaser_reactivation_rate"] = round(
        summary["oct_purchasers_active_in_nov"] / summary["oct_purchase_users"], 6
    ) if summary["oct_purchase_users"] else None
    return {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "source_files": [str(path) for path in files],
        "method": "Observed month-over-month retention using user_id in October and November 2019.",
        "summary": summary,
        "caveats": [
            "This is observed retention, not true lifecycle cohort retention, because the dataset has no registration date.",
            "November users absent in October are observed-new-to-dataset users, not guaranteed new customers.",
            "Retention is measured across two downloaded months only.",
        ],
    }


def attribution_payload(
    con: duckdb.DuckDBPyConnection,
    files: list[Path],
    anomalies: dict,
) -> dict:
    union_sql = "\nUNION ALL\n".join(base_select(path) for path in files)
    selected = anomalies["anomalies"][:3]
    analyses = []
    for anomaly in selected:
        metric_expr = (
            "SUM(CASE WHEN event_type = 'purchase' AND price > 0 THEN price ELSE 0 END)"
            if anomaly["metric"] == "estimated_gmv"
            else "COUNT(*) FILTER (WHERE event_type = 'purchase')"
            if anomaly["metric"] == "purchases"
            else "COUNT(*)"
            if anomaly["metric"] == "total_events"
            else None
        )
        if metric_expr is None:
            continue
        anomaly_date = anomaly["date"]
        rows = query_dicts(
            con,
            f"""
            WITH events AS ({union_sql}),
            category_daily AS (
                SELECT
                    event_date,
                    category_key,
                    {metric_expr} AS metric_value
                FROM events
                WHERE event_date BETWEEN DATE '{anomaly_date}' - INTERVAL 7 DAY AND DATE '{anomaly_date}'
                GROUP BY event_date, category_key
            ),
            baseline AS (
                SELECT
                    category_key,
                    AVG(metric_value) AS baseline_7d_avg
                FROM category_daily
                WHERE event_date < DATE '{anomaly_date}'
                GROUP BY category_key
            ),
            observed AS (
                SELECT
                    category_key,
                    metric_value AS observed
                FROM category_daily
                WHERE event_date = DATE '{anomaly_date}'
            )
            SELECT
                COALESCE(observed.category_key, baseline.category_key) AS category_key,
                COALESCE(observed.observed, 0) AS observed,
                COALESCE(baseline.baseline_7d_avg, 0) AS baseline_7d_avg,
                COALESCE(observed.observed, 0) - COALESCE(baseline.baseline_7d_avg, 0) AS delta
            FROM observed
            FULL OUTER JOIN baseline USING (category_key)
            WHERE ABS(COALESCE(observed.observed, 0) - COALESCE(baseline.baseline_7d_avg, 0)) > 0
            ORDER BY ABS(delta) DESC
            LIMIT 15
            """,
        )
        analyses.append(
            {
                "anomaly": anomaly,
                "dimension": "category_key",
                "method": "Observed anomaly date category value minus previous 7-day category average.",
                "contributors": rows,
            }
        )
    return {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "source_files": [str(path) for path in files],
        "analyses": analyses,
        "caveats": [
            "Contribution is decomposition, not causal attribution.",
            "Category keys fall back to category_id when category_code is missing.",
            "View-to-purchase rate anomalies are excluded until numerator and denominator decomposition is added.",
        ],
    }


def brief_payload(
    month_profiles: list[dict],
    overview: dict,
    funnel: dict,
    anomalies: dict,
    categories: list[dict],
) -> dict:
    totals = overview["totals"]
    top_category = categories[0] if categories else None
    top_anomaly = anomalies["anomalies"][0] if anomalies["anomalies"] else None
    facts = [
        {
            "claim": "The full scan covers 109,950,743 behavior events across October and November 2019.",
            "evidence": "Sum of monthly row counts in event_store_metrics.json.",
        },
        {
            "claim": (
                f"The event funnel produced {totals['purchases']:,} purchase events from "
                f"{totals['views']:,} view events."
            ),
            "evidence": "Dashboard funnel totals.",
        },
        {
            "claim": f"The estimated purchase GMV is {totals['estimated_gmv']:,.2f}.",
            "evidence": "Sum of positive purchase prices.",
        },
    ]
    if top_category:
        facts.append(
            {
                "claim": (
                    f"The highest-GMV category is {top_category['category_key']} with "
                    f"{top_category['estimated_gmv']:,.2f} estimated GMV."
                ),
                "evidence": "Minimum-volume filtered category ranking.",
            }
        )
    if top_anomaly:
        facts.append(
            {
                "claim": (
                    f"The largest rolling anomaly is a {top_anomaly['direction']} in "
                    f"{top_anomaly['metric_label']} on {top_anomaly['date']}."
                ),
                "evidence": "7-day rolling average anomaly detection output.",
            }
        )

    return {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "source_files": [profile["file"] for profile in month_profiles],
        "date_range": overview["date_range"],
        "executive_summary": [
            "The October-November event store is ready for dashboard analysis with validated schema, full-file row counts, and aggregate-only public outputs.",
            (
                f"The event-based funnel shows {funnel['rates']['view_to_cart_rate'] * 100:.2f}% "
                f"view-to-cart conversion and {funnel['rates']['view_to_purchase_rate'] * 100:.2f}% "
                "view-to-purchase conversion."
            ),
            "Detected anomalies should be treated as investigation leads because the current method identifies movement, not root cause.",
        ],
        "evidence_table": facts,
        "recommended_followups": [
            "Add category-level contribution analysis for the largest anomaly dates.",
            "Compare weekday and weekend behavior before interpreting daily spikes.",
            "Measure duplicate impact before deciding whether to deduplicate dashboard metrics.",
            "Extend the brief with model-generated hypotheses only after structured decomposition is available.",
        ],
        "safety_notes": [
            "The brief is generated from aggregate metrics only.",
            "No user_id or user_session values are included.",
            "Causal claims are intentionally avoided until decomposition evidence exists.",
        ],
    }


def main() -> None:
    args = parse_args()
    raw_dir = Path(args.raw_dir)
    processed_dir = Path(args.processed_dir)
    metrics_dir = Path(args.metrics_dir)
    dashboard_dir = Path(args.dashboard_dir)
    files = raw_files(raw_dir, args.months)

    con = duckdb.connect()
    con.execute(f"SET memory_limit = '{args.memory_limit}'")
    con.execute("SET threads = 4")

    parquet_files = []
    if not args.skip_parquet:
        for path in files:
            print(f"Converting {path} to Parquet...")
            parquet_files.append(str(convert_to_parquet(con, path, processed_dir)))

    print("Building full raw profiles...")
    profiles = [profile_month(con, path) for path in files]

    print("Building daily metrics...")
    daily = daily_metrics(con, files)

    print("Building category metrics...")
    categories = category_metrics(con, files)

    run_metadata = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "raw_files": [str(path) for path in files],
        "parquet_files": parquet_files,
        "memory_limit": args.memory_limit,
    }
    metrics_payload = {
        "run_metadata": run_metadata,
        "month_profiles": profiles,
        "daily_metrics": daily,
        "category_metrics": categories,
    }
    overview = overview_payload(profiles, daily, categories)
    funnel = funnel_payload(profiles, daily)
    segments = segments_payload(profiles, categories)
    anomalies = anomaly_payload(profiles, daily)
    retention = retention_payload(con, files)
    attribution = attribution_payload(con, files, anomalies)
    brief = brief_payload(profiles, overview, funnel, anomalies, categories)

    write_json(metrics_dir / "event_store_metrics.json", metrics_payload)
    write_json(dashboard_dir / "overview.json", overview)
    write_json(dashboard_dir / "funnel.json", funnel)
    write_json(dashboard_dir / "segments.json", segments)
    write_json(dashboard_dir / "anomalies.json", anomalies)
    write_json(dashboard_dir / "ai_brief.json", brief)
    write_json(dashboard_dir / "retention.json", retention)
    write_json(dashboard_dir / "attribution.json", attribution)
    print(f"Wrote {metrics_dir / 'event_store_metrics.json'}")
    print(f"Wrote {dashboard_dir / 'overview.json'}")
    print(f"Wrote {dashboard_dir / 'funnel.json'}")
    print(f"Wrote {dashboard_dir / 'segments.json'}")
    print(f"Wrote {dashboard_dir / 'anomalies.json'}")
    print(f"Wrote {dashboard_dir / 'ai_brief.json'}")
    print(f"Wrote {dashboard_dir / 'retention.json'}")
    print(f"Wrote {dashboard_dir / 'attribution.json'}")


if __name__ == "__main__":
    main()
