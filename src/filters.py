"""Filter state and the single function that applies it.

An empty selection means "no restriction", so leaving every box blank shows
the whole dataset.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date

import pandas as pd


@dataclass(frozen=True)
class Filters:
    start: date | None = None
    end: date | None = None
    regions: tuple[str, ...] = ()
    categories: tuple[str, ...] = ()
    sub_categories: tuple[str, ...] = ()
    products: tuple[str, ...] = ()


def apply_filters(df: pd.DataFrame, f: Filters) -> pd.DataFrame:
    mask = pd.Series(True, index=df.index)
    if f.start is not None:
        mask &= df["Order Date"] >= pd.Timestamp(f.start)
    if f.end is not None:
        mask &= df["Order Date"] <= pd.Timestamp(f.end)
    if f.regions:
        mask &= df["Region"].isin(f.regions)
    if f.categories:
        mask &= df["Category"].isin(f.categories)
    if f.sub_categories:
        mask &= df["Sub-Category"].isin(f.sub_categories)
    if f.products:
        mask &= df["Product Name"].isin(f.products)
    return df[mask]


def active_filter_count(df: pd.DataFrame, f: Filters) -> int:
    """How many filters differ from 'everything'."""
    n = 0
    if f.start is not None and pd.Timestamp(f.start) > df["Order Date"].min():
        n += 1
    if f.end is not None and pd.Timestamp(f.end) < df["Order Date"].max():
        n += 1
    n += sum(bool(x) for x in (f.regions, f.categories, f.sub_categories, f.products))
    return n
