"""Load raw Zippto Night Owl files and print an unmodified profile."""

import json
from pathlib import Path

import pandas as pd

RAW_DIR = Path("data/raw")
CSV_FILES = {
    "orders": "orders.csv",
    "customers": "customers.csv",
    "stores": "stores.csv",
    "riders": "riders.csv",
    "experiment_assignment": "experiment_assignment.csv",
    "cost_rider_by_hour": "cost_rider_by_hour.csv",
}
COST_SHEET_FILE = "cost_sheet.json"


def load_tables(raw_dir: Path = RAW_DIR) -> tuple[dict[str, pd.DataFrame], dict]:
    """Read all raw CSV tables and cost_sheet.json without modifying data."""
    tables = {
        name: pd.read_csv(raw_dir / filename)
        for name, filename in CSV_FILES.items()
    }
    with open(raw_dir / COST_SHEET_FILE, "r", encoding="utf-8") as f:
        cost_sheet = json.load(f)
    return tables, cost_sheet


def profile_table(name: str, df: pd.DataFrame, max_distinct: int = 20) -> None:
    """Print shape, dtypes, nulls, low-cardinality values, and 5 sample rows."""
    print("=" * 80)
    print(f"TABLE: {name}")
    print(f"Shape: {df.shape[0]:,} rows x {df.shape[1]} columns")

    print("\nColumn types:")
    print(df.dtypes.to_string())

    print("\nNull counts:")
    print(df.isna().sum().to_string())

    print(f"\nLow-cardinality columns (<= {max_distinct} distinct values incl. NaN):")
    found = False
    for col in df.columns:
        nunique = df[col].nunique(dropna=False)
        if nunique <= max_distinct:
            found = True
            counts = df[col].value_counts(dropna=False).to_dict()
            print(f"  - {col} ({nunique} distinct): {counts}")
    if not found:
        print("  (none)")

    print("\nSample rows (first 5):")
    print(df.head(5).to_string(index=False))
    print()


def main() -> None:
    pd.set_option("display.max_columns", None)
    pd.set_option("display.width", 200)

    tables, cost_sheet = load_tables()
    for name, df in tables.items():
        profile_table(name, df)

    print("=" * 80)
    print(f"JSON: {COST_SHEET_FILE}")
    print(json.dumps(cost_sheet, indent=2))


if __name__ == "__main__":
    main()
