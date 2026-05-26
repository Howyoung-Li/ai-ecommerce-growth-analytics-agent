from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(".")
FORBIDDEN_PATTERNS = [
    "data/raw/*.csv",
    "data/raw/*.csv.gz",
    "data/processed/*.parquet",
    ".env",
    ".env.*",
    "kaggle.json",
    "access_token",
]
REQUIRED_FILES = [
    "README.md",
    ".gitignore",
    ".nojekyll",
    "dashboard/index.html",
    "dashboard/styles.css",
    "dashboard/app.js",
    "artifacts/dashboard/overview.json",
    "artifacts/dashboard/funnel.json",
    "artifacts/dashboard/segments.json",
    "artifacts/dashboard/anomalies.json",
    "artifacts/dashboard/ai_brief.json",
    "artifacts/dashboard/retention.json",
    "artifacts/dashboard/user_profile.json",
    "artifacts/dashboard/attribution.json",
    "artifacts/dashboard/anomaly_drivers.json",
]


def main() -> None:
    missing = [path for path in REQUIRED_FILES if not (ROOT / path).exists()]
    forbidden_present = []
    for pattern in FORBIDDEN_PATTERNS:
        forbidden_present.extend(str(path) for path in ROOT.glob(pattern))

    json_errors = []
    for path in sorted((ROOT / "artifacts/dashboard").glob("*.json")):
        try:
            json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            json_errors.append(f"{path}: {exc}")

    print("Publish readiness check")
    print(f"Required files checked: {len(REQUIRED_FILES)}")
    print(f"Dashboard JSON files checked: {len(list((ROOT / 'artifacts/dashboard').glob('*.json')))}")

    if missing:
        print("Missing required files:")
        for path in missing:
            print(f"- {path}")
    if json_errors:
        print("Invalid dashboard JSON:")
        for error in json_errors:
            print(f"- {error}")

    if forbidden_present:
        print("Forbidden local files are present but should remain ignored by Git:")
        for path in forbidden_present:
            print(f"- {path}")

    if missing or json_errors:
        raise SystemExit(1)

    print("Ready for static publishing after Git ignore/tracking is verified.")


if __name__ == "__main__":
    main()
