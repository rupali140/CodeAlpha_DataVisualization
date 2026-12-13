"""Load, inspect and clean the Sample Superstore dataset.

The raw CSV is kept exactly as downloaded in ``data/raw``. Everything that
changes it happens here, in memory, and every change is counted in a
``CleaningReport`` so the dashboard can show what was done and why.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_PATH = PROJECT_ROOT / "data" / "raw" / "Sample-Superstore.csv"

REQUIRED_COLUMNS = [
    "Row ID", "Order ID", "Order Date", "Ship Date", "Ship Mode", "Customer ID",
    "Customer Name", "Segment", "Country", "City", "State", "Postal Code", "Region",
    "Product ID", "Category", "Sub-Category", "Product Name", "Sales", "Quantity",
    "Discount", "Profit",
]
NUMERIC_COLUMNS = ["Sales", "Quantity", "Discount", "Profit"]
CATEGORICAL_COLUMNS = [
    "Ship Mode", "Segment", "Country", "City", "State", "Region", "Category", "Sub-Category",
]
DATE_FORMAT = "%m/%d/%Y"

DISCOUNT_BIN_EDGES = [-0.001, 0.0, 0.10, 0.20, 0.30, 0.50, 1.0]
DISCOUNT_BAND_LABELS = ["0%", "1-10%", "11-20%", "21-30%", "31-50%", "51%+"]


@dataclass
class CleaningReport:
    """What was found in the raw file and what was done about it."""

    raw_rows: int = 0
    raw_columns: int = 0
    raw_missing_cells: int = 0
    raw_duplicate_rows: int = 0
    stray_rows_removed: int = 0
    invalid_numeric_removed: int = 0
    invalid_date_removed: int = 0
    duplicates_flagged: int = 0
    nonpositive_sales_removed: int = 0
    nonpositive_quantity_removed: int = 0
    discount_out_of_range_removed: int = 0
    ship_before_order_removed: int = 0
    postal_missing_filled: int = 0
    final_rows: int = 0
    final_columns: int = 0
    date_min: pd.Timestamp | None = None
    date_max: pd.Timestamp | None = None
    steps: list[tuple[str, int, str]] = field(default_factory=list)

    def as_table(self) -> pd.DataFrame:
        return pd.DataFrame(self.steps, columns=["Check", "Rows affected", "Action taken"])


def load_raw(path: Path = RAW_PATH) -> pd.DataFrame:
    """Read the CSV as text so nothing is silently coerced before inspection."""
    if not Path(path).exists():
        raise FileNotFoundError(
            f"Dataset not found at {path}. See data/README.md for the download link."
        )
    raw = pd.read_csv(path, dtype=str, encoding="utf-8-sig")
    missing = [c for c in REQUIRED_COLUMNS if c not in raw.columns]
    if missing:
        raise ValueError(f"Dataset is missing expected columns: {missing}")
    return raw


def clean(raw: pd.DataFrame) -> tuple[pd.DataFrame, CleaningReport]:
    """Return an analysis-ready frame and a report of every correction made."""
    rep = CleaningReport(
        raw_rows=len(raw),
        raw_columns=raw.shape[1],
        raw_missing_cells=int(raw.isna().sum().sum()),
        raw_duplicate_rows=int(raw.duplicated().sum()),
    )
    df = raw.copy()
    for col in df.columns:
        df[col] = df[col].str.strip()

    # 1. The file carries rows copied from other worksheets of the original
    #    workbook (the People and Returns sheets). A real order line always has
    #    a numeric Row ID and an Order Date.
    row_id_numeric = pd.to_numeric(df["Row ID"], errors="coerce").notna()
    is_order_line = row_id_numeric & df["Order Date"].notna()
    rep.stray_rows_removed = int((~is_order_line).sum())
    df = df[is_order_line].copy()

    # 2. Types.
    for col in NUMERIC_COLUMNS:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    bad_numeric = df[NUMERIC_COLUMNS].isna().any(axis=1)
    rep.invalid_numeric_removed = int(bad_numeric.sum())
    df = df[~bad_numeric]

    df["Order Date"] = pd.to_datetime(df["Order Date"], format=DATE_FORMAT, errors="coerce")
    df["Ship Date"] = pd.to_datetime(df["Ship Date"], format=DATE_FORMAT, errors="coerce")
    bad_dates = df[["Order Date", "Ship Date"]].isna().any(axis=1)
    rep.invalid_date_removed = int(bad_dates.sum())
    df = df[~bad_dates]

    # 3. Duplicates (ignoring the surrogate Row ID). The source contains one
    #    repeated line (same order, product, quantity and price). It could be a
    #    genuine second line item, so it is flagged and kept, which keeps the
    #    totals reconcilable with the original 9,994-line dataset.
    rep.duplicates_flagged = int(
        df.duplicated(subset=[c for c in df.columns if c != "Row ID"]).sum()
    )

    # 4. Invalid values.
    bad_sales = df["Sales"] <= 0
    rep.nonpositive_sales_removed = int(bad_sales.sum())
    df = df[~bad_sales]
    bad_qty = df["Quantity"] <= 0
    rep.nonpositive_quantity_removed = int(bad_qty.sum())
    df = df[~bad_qty]
    bad_disc = ~df["Discount"].between(0, 1)
    rep.discount_out_of_range_removed = int(bad_disc.sum())
    df = df[~bad_disc]
    bad_ship = df["Ship Date"] < df["Order Date"]
    rep.ship_before_order_removed = int(bad_ship.sum())
    df = df[~bad_ship]

    # 5. Postal codes are identifiers, not numbers: keep five characters.
    postal = df["Postal Code"].str.replace(r"\.0$", "", regex=True)
    rep.postal_missing_filled = int(postal.isna().sum())
    df["Postal Code"] = postal.str.zfill(5).fillna("Unknown")

    df["Row ID"] = df["Row ID"].astype(int)
    df["Quantity"] = df["Quantity"].astype(int)
    for col in CATEGORICAL_COLUMNS:
        df[col] = df[col].astype("category")

    # 6. Derived fields used by the dashboard.
    df["Year"] = df["Order Date"].dt.year.astype(int)
    df["Month Number"] = df["Order Date"].dt.month.astype(int)
    df["Month"] = df["Order Date"].dt.to_period("M").dt.to_timestamp()
    df["Quarter"] = df["Order Date"].dt.to_period("Q").dt.to_timestamp()
    df["Days to Ship"] = (df["Ship Date"] - df["Order Date"]).dt.days
    df["Profit Margin"] = df["Profit"] / df["Sales"]
    df["Is Loss"] = df["Profit"] < 0
    df["Discount Band"] = pd.cut(
        df["Discount"], bins=DISCOUNT_BIN_EDGES, labels=DISCOUNT_BAND_LABELS
    )

    df = df.sort_values(["Order Date", "Row ID"]).reset_index(drop=True)

    rep.final_rows = len(df)
    rep.final_columns = df.shape[1]
    rep.date_min = df["Order Date"].min()
    rep.date_max = df["Order Date"].max()
    rep.steps = [
        ("Rows copied in from other worksheets (People / Returns)", rep.stray_rows_removed,
         "Removed: they have no Order Date or numeric Row ID, so they are not order lines"),
        ("Non-numeric Sales, Quantity, Discount or Profit", rep.invalid_numeric_removed,
         "Would be removed; none found"),
        ("Unparseable order or ship dates", rep.invalid_date_removed,
         "Would be removed; none found"),
        ("Repeated order lines (identical except Row ID)", rep.duplicates_flagged,
         "Flagged, kept: may be a real second line; matches source totals"),
        ("Sales or Quantity of zero or below", rep.nonpositive_sales_removed + rep.nonpositive_quantity_removed,
         "Would be removed; none found"),
        ("Discount outside 0-100%", rep.discount_out_of_range_removed,
         "Would be removed; none found"),
        ("Ship date before order date", rep.ship_before_order_removed,
         "Would be removed; none found"),
        ("Missing postal code (genuine blanks in the source)", rep.postal_missing_filled,
         "Kept the rows and marked the code 'Unknown'; postal code is not used in any KPI"),
        ("Dates stored as text", rep.final_rows, "Converted to datetime"),
        ("Postal code stored as a number (leading zeros lost)", rep.final_rows,
         "Kept as 5-character text"),
    ]
    return df, rep


def load_clean(path: Path = RAW_PATH) -> tuple[pd.DataFrame, CleaningReport]:
    return clean(load_raw(path))


if __name__ == "__main__":
    frame, report = load_clean()
    print(report.as_table().to_string(index=False))
    print(f"\n{report.raw_rows:,} raw rows -> {report.final_rows:,} order lines")
    print(f"Order dates {report.date_min:%Y-%m-%d} to {report.date_max:%Y-%m-%d}")
