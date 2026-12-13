"""Independent validation of the dashboard's numbers.

The KPIs are recomputed here with the standard-library ``csv`` module (no
Pandas) straight from the raw file, then compared with what ``src.metrics``
returns, for the whole dataset and for several filter combinations. Charts are
also reconciled with the KPI cards.

Run:  python -m src.validate_kpis
Exit code 0 means every check passed.
"""
from __future__ import annotations

import csv
import math
import sys
from datetime import date, datetime

from . import charts, metrics
from .data_loader import RAW_PATH, load_clean
from .filters import Filters, apply_filters

# Totals widely quoted for the original Sample - Superstore workbook.
PUBLISHED_ROWS = 9994
PUBLISHED_SALES = 2297200.86
PUBLISHED_PROFIT = 286397.02

results: list[tuple[bool, str]] = []


def check(ok: bool, label: str) -> None:
    results.append((bool(ok), label))
    print(("PASS  " if ok else "FAIL  ") + label)


def close(a: float, b: float, tol: float = 1e-6) -> bool:
    return math.isclose(a, b, rel_tol=tol, abs_tol=1e-6)


def read_rows() -> list[dict]:
    """Order lines only, parsed without Pandas."""
    rows = []
    with open(RAW_PATH, newline="", encoding="utf-8-sig") as fh:
        for r in csv.DictReader(fh):
            if not (r["Row ID"] or "").strip().isdigit() or not r["Order Date"]:
                continue
            r["_date"] = datetime.strptime(r["Order Date"], "%m/%d/%Y").date()
            r["_sales"], r["_profit"] = float(r["Sales"]), float(r["Profit"])
            rows.append(r)
    return rows


def manual_kpis(rows: list[dict]) -> dict:
    revenue = sum(r["_sales"] for r in rows)
    profit = sum(r["_profit"] for r in rows)
    orders = len({r["Order ID"] for r in rows})
    return {"revenue": revenue, "profit": profit, "orders": orders,
            "aov": revenue / orders if orders else 0.0,
            "margin": profit / revenue if revenue else 0.0}


def manual_filter(rows, start=None, end=None, regions=(), categories=(), sub_categories=(), products=()):
    out = []
    for r in rows:
        if start and r["_date"] < start:
            continue
        if end and r["_date"] > end:
            continue
        if regions and r["Region"] not in regions:
            continue
        if categories and r["Category"] not in categories:
            continue
        if sub_categories and r["Sub-Category"] not in sub_categories:
            continue
        if products and r["Product Name"] not in products:
            continue
        out.append(r)
    return out


def main() -> int:
    df, report = load_clean()
    rows = read_rows()

    print("\n-- Cleaning and source reconciliation")
    check(len(df) == len(rows) == PUBLISHED_ROWS, f"order lines = {len(df):,} (published original: {PUBLISHED_ROWS:,})")
    check(round(df["Sales"].sum(), 2) == PUBLISHED_SALES, f"total sales = {df['Sales'].sum():,.2f} (published {PUBLISHED_SALES:,.2f})")
    check(round(df["Profit"].sum(), 2) == PUBLISHED_PROFIT, f"total profit = {df['Profit'].sum():,.2f} (published {PUBLISHED_PROFIT:,.2f})")
    check(report.stray_rows_removed == 806 and report.raw_rows - report.stray_rows_removed == len(df), "806 non-order rows removed, 9,994 kept")
    check(df["Order ID"].map(df.groupby("Order ID")["Order Date"].nunique()).max() == 1, "every order has exactly one order date (monthly order counts add up)")
    check(df[["Sales", "Quantity", "Discount", "Profit", "Order Date"]].notna().all().all(), "no missing values in any analysed column")

    print("\n-- KPIs: Pandas result vs independent csv calculation")
    scenarios = {
        "all data": {},
        "West only": {"regions": ("West",)},
        "Technology only": {"categories": ("Technology",)},
        "2017 only": {"start": date(2017, 1, 1), "end": date(2017, 12, 31)},
        "Central + Furniture + 2016-2017": {"regions": ("Central",), "categories": ("Furniture",),
                                            "start": date(2016, 1, 1), "end": date(2017, 12, 31)},
        "Binders sub-category, East+South": {"sub_categories": ("Binders",), "regions": ("East", "South")},
        "single product": {"products": (df["Product Name"].iloc[100],)},
        "single day": {"start": date(2018, 11, 25), "end": date(2018, 11, 25)},
    }
    for name, kw in scenarios.items():
        sub = apply_filters(df, Filters(**kw))
        got, want = metrics.kpis(sub), manual_kpis(manual_filter(rows, **kw))
        ok = (len(sub) == len(manual_filter(rows, **kw)) and all(close(got[k], want[k]) for k in want))
        check(ok, f"{name}: revenue {got['revenue']:,.2f}, profit {got['profit']:,.2f}, orders {got['orders']:,}, "
                  f"AOV {got['aov']:,.2f}, margin {got['margin'] * 100:.2f}%")

    print("\n-- Year-over-year")
    y = metrics.yoy(df)
    r17 = sum(r["_sales"] for r in rows if r["_date"].year == 2017)
    r18 = sum(r["_sales"] for r in rows if r["_date"].year == 2018)
    check(y is not None and close(y["revenue"], r18 / r17 - 1), f"2018 vs 2017 revenue growth = {y['revenue'] * 100:.2f}% (manual {(r18 / r17 - 1) * 100:.2f}%)")
    h1 = apply_filters(df, Filters(start=date(2017, 1, 1), end=date(2018, 6, 30)))
    y2 = metrics.yoy(h1)
    m17 = sum(r["_sales"] for r in rows if r["_date"].year == 2017 and r["_date"].month <= 6)
    m18 = sum(r["_sales"] for r in rows if r["_date"].year == 2018 and r["_date"].month <= 6)
    check(y2["months"] == 6 and close(y2["revenue"], m18 / m17 - 1), f"part-year filter compares Jan-Jun with Jan-Jun ({y2['revenue'] * 100:.2f}%)")
    check(metrics.yoy(apply_filters(df, Filters(start=date(2018, 1, 1)))) is None, "no prior year in the filter -> YoY is withheld, not invented")

    print("\n-- Charts reconcile with the KPI cards under filters")
    for name, kw in scenarios.items():
        sub = apply_filters(df, Filters(**kw))
        k = metrics.kpis(sub)
        monthly = metrics.monthly(sub)
        parts = {
            "monthly revenue": monthly["revenue"].sum(),
            "yearly revenue": metrics.yearly(sub)["revenue"].sum(),
            "category revenue": metrics.by_dimension(sub, "Category")["revenue"].sum(),
            "region revenue": metrics.by_dimension(sub, "Region")["revenue"].sum(),
            "sub-category revenue": metrics.by_dimension(sub, "Sub-Category")["revenue"].sum(),
            "season table": metrics.seasonality(sub).to_numpy().sum(),
        }
        ok = all(close(v, k["revenue"]) for v in parts.values())
        ok &= close(monthly["profit"].sum(), k["profit"]) and int(monthly["orders"].sum()) == k["orders"]
        ok &= close(metrics.by_dimension(sub, "Region")["profit"].sum(), k["profit"])
        ok &= int(metrics.discount_bands(sub)["lines"].sum()) == len(sub)
        check(ok, f"{name}: every breakdown sums to the KPI totals")
        fig = charts.category_donut(sub)
        check(close(float(sum(fig.data[0].values)), k["revenue"]), f"{name}: donut chart values sum to KPI revenue")

    print("\n-- Profitability logic")
    lm = metrics.loss_makers(df)
    manual_prod: dict[str, float] = {}
    for r in rows:
        manual_prod[r["Product Name"]] = manual_prod.get(r["Product Name"], 0.0) + r["_profit"]
    manual_losers = {p: v for p, v in manual_prod.items() if v < 0}
    check(len(lm) == len(manual_losers) and close(lm["profit"].sum(), sum(manual_losers.values())),
          f"{len(lm)} loss-making products, total {lm['profit'].sum():,.2f}, matches independent calculation")
    bands = metrics.discount_bands(df)
    check(int(bands["lines"].sum()) == len(df) and close(bands["profit"].sum(), df["Profit"].sum()), "discount bands cover every line exactly once")
    t = [r for r in rows if float(r["Discount"]) > 0.20]
    check(len(t) == int((df["Discount"] > 0.20).sum()) and close(sum(r["_profit"] for r in t), df.loc[df["Discount"] > 0.20, "Profit"].sum()),
          f"lines with discount above 20%: {len(t):,}, profit {sum(r['_profit'] for r in t):,.2f}")

    failed = [label for ok, label in results if not ok]
    print(f"\n{len(results) - len(failed)} of {len(results)} checks passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
