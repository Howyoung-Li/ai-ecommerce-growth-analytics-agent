#!/usr/bin/env bash
set -euo pipefail

DATASET_REF="${DATASET_REF:-mkechinov/ecommerce-behavior-data-from-multi-category-store}"
RAW_DIR="${RAW_DIR:-data/raw}"
KAGGLE_BIN="${KAGGLE_BIN:-kaggle}"

mkdir -p "$RAW_DIR"

if ! command -v "$KAGGLE_BIN" >/dev/null 2>&1; then
  if [ -x "$HOME/.local/bin/kaggle" ]; then
    KAGGLE_BIN="$HOME/.local/bin/kaggle"
  else
    echo "Kaggle CLI was not found. Install it first or set KAGGLE_BIN." >&2
    exit 1
  fi
fi

echo "Downloading dataset: $DATASET_REF"
echo "Output directory: $RAW_DIR"
echo "Raw files are ignored by Git and must not be committed."

"$KAGGLE_BIN" datasets download -d "$DATASET_REF" -p "$RAW_DIR" --unzip

echo "Download complete. Raw files are in $RAW_DIR."

