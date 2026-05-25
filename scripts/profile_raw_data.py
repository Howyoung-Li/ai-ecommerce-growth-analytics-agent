from __future__ import annotations

import csv
import gzip
import json
import argparse
from datetime import datetime, timezone
from collections import Counter
from pathlib import Path


RAW_DIR = Path("data/raw")
OUT_DIR = Path("artifacts/metrics")
EXPECTED_COLUMNS = [
    "event_time",
    "event_type",
    "product_id",
    "category_id",
    "category_code",
    "brand",
    "price",
    "user_id",
    "user_session",
]
EXPECTED_EVENT_TYPES = {"view", "cart", "remove_from_cart", "purchase"}


def open_text(path: Path):
    if path.suffix == ".gz":
        return gzip.open(path, "rt", newline="", encoding="utf-8")
    return path.open("r", newline="", encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Profile raw e-commerce behavior CSV files.")
    parser.add_argument("--raw-dir", default=str(RAW_DIR), help="Directory containing raw CSV or CSV.GZ files.")
    parser.add_argument("--out-dir", default=str(OUT_DIR), help="Directory for profile JSON output.")
    parser.add_argument(
        "--sample-rows",
        type=int,
        default=250_000,
        help="Rows to scan per file in default sample mode.",
    )
    parser.add_argument(
        "--full-scan",
        action="store_true",
        help="Scan complete files. Use intentionally because raw files can be very large.",
    )
    parser.add_argument(
        "--duplicate-check-rows",
        type=int,
        default=100_000,
        help="Maximum rows per file used for exact duplicate checks.",
    )
    parser.add_argument(
        "--output-name",
        default=None,
        help="Optional output JSON filename. Defaults depend on scan mode.",
    )
    return parser.parse_args()


def to_float(value: str | None) -> float | None:
    if value in (None, ""):
        return None
    try:
        return float(value)
    except ValueError:
        return None


def profile_file(path: Path, row_limit: int | None, max_duplicate_check_rows: int) -> dict:
    row_count = 0
    event_types: Counter[str] = Counter()
    null_counts: Counter[str] = Counter()
    first_timestamp = None
    last_timestamp = None
    duplicate_sample_count = 0
    negative_price_count = 0
    zero_price_count = 0
    invalid_price_count = 0
    purchase_events = 0
    purchase_gmv_estimate = 0.0
    top_categories: Counter[str] = Counter()
    top_brands: Counter[str] = Counter()
    seen_rows: set[tuple[str, ...]] = set()

    with open_text(path) as handle:
        reader = csv.DictReader(handle)
        columns = reader.fieldnames or []
        missing_columns = [col for col in EXPECTED_COLUMNS if col not in columns]
        extra_columns = [col for col in columns if col not in EXPECTED_COLUMNS]

        for row in reader:
            row_count += 1
            event_type = row.get("event_type", "")
            event_types[event_type] += 1

            event_time = row.get("event_time") or None
            if event_time:
                first_timestamp = event_time if first_timestamp is None else min(first_timestamp, event_time)
                last_timestamp = event_time if last_timestamp is None else max(last_timestamp, event_time)

            for col in EXPECTED_COLUMNS:
                if not row.get(col):
                    null_counts[col] += 1

            price = to_float(row.get("price"))
            if price is None:
                invalid_price_count += 1
            elif price < 0:
                negative_price_count += 1
            elif price == 0:
                zero_price_count += 1

            if event_type == "purchase":
                purchase_events += 1
                if price is not None and price > 0:
                    purchase_gmv_estimate += price

            category = row.get("category_code") or row.get("category_id") or "__missing__"
            brand = row.get("brand") or "__missing__"
            top_categories[category] += 1
            top_brands[brand] += 1

            if row_count <= max_duplicate_check_rows:
                row_tuple = tuple(row.get(col, "") for col in columns)
                if row_tuple in seen_rows:
                    duplicate_sample_count += 1
                else:
                    seen_rows.add(row_tuple)

            if row_limit is not None and row_count >= row_limit:
                break

    unexpected_event_types = sorted(set(event_types) - EXPECTED_EVENT_TYPES)

    return {
        "file": str(path),
        "rows_scanned": row_count,
        "scan_complete": row_limit is None,
        "row_limit": row_limit,
        "columns": columns,
        "missing_columns": missing_columns,
        "extra_columns": extra_columns,
        "event_types": dict(event_types),
        "unexpected_event_types": unexpected_event_types,
        "first_timestamp": first_timestamp,
        "last_timestamp": last_timestamp,
        "null_counts": dict(null_counts),
        "negative_price_count": negative_price_count,
        "zero_price_count": zero_price_count,
        "invalid_price_count": invalid_price_count,
        "purchase_events": purchase_events,
        "purchase_gmv_estimate": round(purchase_gmv_estimate, 2),
        "duplicate_count_in_first_rows": duplicate_sample_count,
        "duplicate_check_row_limit": max_duplicate_check_rows,
        "top_categories": dict(top_categories.most_common(20)),
        "top_brands": dict(top_brands.most_common(20)),
    }


def main() -> None:
    args = parse_args()
    raw_dir = Path(args.raw_dir)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    raw_files = sorted([*raw_dir.glob("*.csv"), *raw_dir.glob("*.csv.gz")])

    if not raw_files:
        raise SystemExit(
            f"No raw CSV or CSV.GZ files found under {raw_dir}. "
            "Run scripts/download_dataset.sh first."
        )

    row_limit = None if args.full_scan else args.sample_rows
    profiles = [
        profile_file(
            path=path,
            row_limit=row_limit,
            max_duplicate_check_rows=args.duplicate_check_rows,
        )
        for path in raw_files
    ]
    output_name = args.output_name
    if output_name is None:
        output_name = "raw_data_profile_full.json" if args.full_scan else "raw_data_profile_sample.json"

    output = {
        "raw_data_dir": str(raw_dir),
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "mode": "full" if args.full_scan else "sample",
        "sample_rows_per_file": None if args.full_scan else args.sample_rows,
        "file_count": len(raw_files),
        "profiles": profiles,
    }

    out_path = out_dir / output_name
    out_path.write_text(json.dumps(output, indent=2), encoding="utf-8")
    print(f"Wrote {out_path}")


if __name__ == "__main__":
    main()
