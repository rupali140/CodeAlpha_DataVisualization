"""Every business calculation in the dashboard lives here, in Pandas.

Definitions
-----------
Revenue          sum of Sales
Profit           sum of Profit
Orders           number of distinct Order IDs
Average order    Revenue / Orders
Profit margin    Profit / Revenue  (a ratio of sums, never a mean of row margins)
"""
from __future__ import annotations

import numpy as np
import pandas as pd

MEASURES = ["Revenue", "Profit", "Orders", "Quantity", "Profit margin"]


def kpis(df: pd.DataFrame) -> dict[str, float]:
    revenue = float(df["Sales"].sum())
    profit = float(df["Profit"].sum())
    orders = int(df["Order ID"].nunique())
    return {
        "revenue": revenue,
        "profit": profit,
        "orders": orders,
        "quantity": int(df["Quantity"].sum()),
        "customers": int(df["Customer ID"].nunique()),
        "aov": revenue / orders if orders else 0.0,
        "margin": profit / revenue if revenue else 0.0,
    }


def yoy(df: pd.DataFrame) -> dict | None:
    """Like-for-like year-over-year comparison inside the current filter.

    Takes the latest calendar year present, and compares it with the previous
    year restricted to the same months, so a part-year is never compared with
    a full year. Returns None when the filter holds no usable prior year.
    """
    if df.empty:
        return None
    cur = int(df["Year"].max())
    prev = cur - 1
    if prev not in set(df["Year"]):
        return None
    months = set(df.loc[df["Year"] == cur, "Month Number"])
    a = df[df["Year"] == cur]
    b = df[(df["Year"] == prev) & (df["Month Number"].isin(months))]
    if b.empty:
        return None
    ka, kb = kpis(a), kpis(b)

    def growth(key: str) -> float | None:
        return ka[key] / kb[key] - 1 if kb[key] > 0 else None

    return {
        "current_year": cur,
        "prior_year": prev,
        "months": len(months),
        "current": ka,
        "prior": kb,
        "revenue": growth("revenue"),
        "profit": growth("profit"),
        "orders": growth("orders"),
        "aov": growth("aov"),
        "margin_pp": ka["margin"] - kb["margin"],
    }


def monthly(df: pd.DataFrame) -> pd.DataFrame:
    """Revenue, profit and orders per calendar month, with empty months as zero."""
    if df.empty:
        return pd.DataFrame(columns=["Month", "revenue", "profit", "orders", "aov", "margin"])
    g = df.groupby("Month").agg(
        revenue=("Sales", "sum"), profit=("Profit", "sum"), orders=("Order ID", "nunique")
    )
    full = pd.date_range(g.index.min(), g.index.max(), freq="MS")
    g = g.reindex(full, fill_value=0).rename_axis("Month").reset_index()
    g["aov"] = np.where(g["orders"] > 0, g["revenue"] / g["orders"].replace(0, np.nan), 0.0)
    g["margin"] = np.where(g["revenue"] > 0, g["profit"] / g["revenue"].replace(0, np.nan), 0.0)
    return g


def yearly(df: pd.DataFrame) -> pd.DataFrame:
    """Annual totals. ``yoy`` is filled only when the year and the one before it
    cover exactly the same months inside the filter, so the comparison is fair."""
    if df.empty:
        return pd.DataFrame(columns=["Year", "revenue", "profit", "orders", "margin", "yoy"])
    g = df.groupby("Year").agg(
        revenue=("Sales", "sum"), profit=("Profit", "sum"), orders=("Order ID", "nunique")
    )
    g["margin"] = g["profit"] / g["revenue"]
    months = df.groupby("Year")["Month Number"].apply(lambda s: frozenset(s))
    g["yoy"] = np.nan
    for year in g.index:
        if year - 1 in g.index and months[year] == months[year - 1]:
            g.loc[year, "yoy"] = g.loc[year, "revenue"] / g.loc[year - 1, "revenue"] - 1
    return g.reset_index()


def by_dimension(df: pd.DataFrame, dim: str | list[str]) -> pd.DataFrame:
    """Revenue, profit, margin, orders, quantity and lines for any grouping."""
    if df.empty:
        return pd.DataFrame()
    g = df.groupby(dim, observed=True).agg(
        revenue=("Sales", "sum"),
        profit=("Profit", "sum"),
        orders=("Order ID", "nunique"),
        quantity=("Quantity", "sum"),
        lines=("Row ID", "count"),
        avg_discount=("Discount", "mean"),
    )
    g["margin"] = g["profit"] / g["revenue"]
    return g.reset_index()


def measure_by(df: pd.DataFrame, by: list[str], measure: str) -> pd.DataFrame:
    """One chosen measure for any grouping, returned in a column called ``value``."""
    g = by_dimension(df, by)
    if g.empty:
        return g.assign(value=[])
    column = {
        "Revenue": "revenue", "Profit": "profit", "Orders": "orders",
        "Quantity": "quantity", "Profit margin": "margin",
    }[measure]
    g["value"] = g[column]
    return g


def top_products(df: pd.DataFrame, n: int = 10, by: str = "revenue") -> pd.DataFrame:
    g = by_dimension(df, ["Product Name", "Category"])
    if g.empty:
        return g
    return g.sort_values(by, ascending=False).head(n).reset_index(drop=True)


def loss_makers(df: pd.DataFrame) -> pd.DataFrame:
    """Products whose total profit inside the filter is negative, worst first."""
    g = by_dimension(df, ["Product Name", "Sub-Category"])
    if g.empty:
        return g
    return g[g["profit"] < 0].sort_values("profit").reset_index(drop=True)


def discount_bands(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame()
    g = by_dimension(df, "Discount Band")
    g["loss_line_share"] = (
        df.groupby("Discount Band", observed=True)["Is Loss"].mean().reindex(g["Discount Band"]).values
    )
    return g


def discount_levels(df: pd.DataFrame) -> pd.DataFrame:
    """Average profit per order line at each exact discount level."""
    if df.empty:
        return pd.DataFrame()
    return (
        df.groupby("Discount")
        .agg(avg_profit=("Profit", "mean"), lines=("Row ID", "count"))
        .reset_index()
    )


def seasonality(df: pd.DataFrame) -> pd.DataFrame:
    """Revenue by calendar month number and year."""
    if df.empty:
        return pd.DataFrame()
    return df.pivot_table(index="Year", columns="Month Number", values="Sales", aggfunc="sum").fillna(0)


def time_series(df: pd.DataFrame, grain: str, dim: str | None, measure: str) -> pd.DataFrame:
    """A measure over Month, Quarter or Year, optionally split by one dimension."""
    key = {"Month": "Month", "Quarter": "Quarter", "Year": "Year"}[grain]
    by = [key] + ([dim] if dim else [])
    return measure_by(df, by, measure)
