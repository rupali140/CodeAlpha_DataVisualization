"""Business insights generated from the data currently in view.

Every sentence is assembled from a calculation, so the text always matches
the filters. Run ``python -m src.insights`` to print the insights for the
whole dataset.
"""
from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from . import metrics
from .fmt import compact, num, pct, signed_pct


@dataclass
class Insight:
    tag: str
    headline: str
    value: str
    finding: str
    recommendation: str
    tone: str  # "positive", "warning" or "neutral"


def _growth(df: pd.DataFrame) -> Insight | None:
    y = metrics.yoy(df)
    if not y or y["revenue"] is None:
        return None
    cur, prev = y["current_year"], y["prior_year"]
    pp = y["margin_pp"] * 100
    profit_txt = (
        f"profit changed {signed_pct(y['profit'])}" if y["profit"] is not None else "profit has no comparable base"
    )
    finding = (
        f"Revenue in {cur} is {signed_pct(y['revenue'])} against {prev} on the same {y['months']} months, "
        f"{profit_txt}, and the profit margin moved {pp:+.1f} points to {pct(y['current']['margin'])}."
    )
    if y["profit"] is not None and y["profit"] < y["revenue"]:
        rec = ("Profit is growing more slowly than revenue, so some of the growth is being bought with margin. "
               "Review pricing and discount approval before pushing volume further.")
    else:
        rec = ("Profit is keeping pace with revenue. Keep the current pricing discipline and "
               "put growth budget behind the categories with the strongest margins.")
    return Insight("Growth", f"Revenue {signed_pct(y['revenue'])} vs {prev}", signed_pct(y["revenue"]),
                   finding, rec, "positive" if y["revenue"] >= 0 else "warning")


def _discounts(df: pd.DataFrame) -> Insight | None:
    hi, lo = df[df["Discount"] > 0.20], df[df["Discount"] <= 0.20]
    if hi.empty or lo.empty:
        return None
    k_hi, k_lo = metrics.kpis(hi), metrics.kpis(lo)
    share = len(hi) / len(df)
    finding = (
        f"{pct(share)} of order lines carry a discount above 20%. Together they made {compact(k_hi['profit'])} "
        f"of profit ({pct(k_hi['margin'])} margin) on {compact(k_hi['revenue'])} of sales, while lines at 20% or "
        f"less made {compact(k_lo['profit'])} ({pct(k_lo['margin'])} margin)."
    )
    if k_hi["profit"] < 0:
        rec = ("Deep discounts destroy value. Require manager approval for any discount above 20% "
               "and test a hard cap on the products where these lines concentrate.")
        tone = "warning"
    else:
        rec = "Discounts above 20% are still profitable here, but their margin is well below the rest. Track them monthly."
        tone = "neutral"
    return Insight("Discounting", "Discounts above 20%", compact(k_hi["profit"]), finding, rec, tone)


def _categories(df: pd.DataFrame) -> Insight | None:
    g = metrics.by_dimension(df, "Category")
    if len(g) < 2:
        return None
    best, worst = g.loc[g["margin"].idxmax()], g.loc[g["margin"].idxmin()]
    rev_total, profit_total = g["revenue"].sum(), g["profit"].sum()
    finding = (
        f"{best['Category']} earns the highest margin at {pct(best['margin'])}, giving it "
        f"{pct(best['profit'] / profit_total) if profit_total > 0 else 'n/a'} of profit from "
        f"{pct(best['revenue'] / rev_total)} of revenue. {worst['Category']} is lowest at {pct(worst['margin'])}."
    )
    rec = (f"Shift marketing and inventory investment toward {best['Category']}, and fix pricing and "
           f"discounting in {worst['Category']} before growing it.")
    return Insight("Category mix", f"{best['Category']} leads on margin", pct(best["margin"]), finding, rec, "positive")


def _sub_category_losses(df: pd.DataFrame) -> Insight | None:
    g = metrics.by_dimension(df, "Sub-Category")
    if g.empty:
        return None
    neg = g[g["profit"] < 0].sort_values("profit")
    if neg.empty:
        return None
    names = ", ".join(f"{r['Sub-Category']} ({compact(r['profit'])})" for _, r in neg.head(3).iterrows())
    finding = (
        f"{len(neg)} of {len(g)} sub-categories lose money overall: {names}. "
        f"Together the loss-making sub-categories lose {compact(-neg['profit'].sum())}."
    )
    rec = ("Audit supplier cost and selling price for these sub-categories, and stop discounting them "
           "until each one earns a positive margin.")
    return Insight("Profitability", f"{len(neg)} sub-categories lose money", compact(neg["profit"].sum()),
                   finding, rec, "warning")


def _regions(df: pd.DataFrame) -> Insight | None:
    g = metrics.by_dimension(df, "Region")
    if len(g) < 2:
        return None
    best, worst = g.loc[g["margin"].idxmax()], g.loc[g["margin"].idxmin()]
    states = metrics.by_dimension(df[df["Region"] == worst["Region"]], "State").sort_values("profit")
    extra = ""
    if not states.empty and states.iloc[0]["profit"] < 0:
        extra = f" {states.iloc[0]['State']} alone lost {compact(-states.iloc[0]['profit'])}."
    finding = (
        f"{best['Region']} earns a {pct(best['margin'])} margin and {worst['Region']} only {pct(worst['margin'])}, "
        f"a gap of {(best['margin'] - worst['margin']) * 100:.1f} points.{extra}"
    )
    rec = (f"Run a pricing and discount review for {worst['Region']}, starting with its weakest states, "
           f"and copy the {best['Region']} playbook where it applies.")
    return Insight("Regions", f"{worst['Region']} trails on margin", pct(worst["margin"]), finding, rec, "warning")


def _seasonality(df: pd.DataFrame) -> Insight | None:
    full_years = [y for y, m in df.groupby("Year")["Month Number"].nunique().items() if m == 12]
    if not full_years:
        return None
    d = df[df["Year"].isin(full_years)]
    q4 = d[d["Month Number"] >= 10]["Sales"].sum() / d["Sales"].sum()
    m = d.groupby("Month Number")["Sales"].sum()
    top2 = m.sort_values(ascending=False).head(2).index.tolist()
    names = [pd.Timestamp(2000, int(i), 1).strftime("%B") for i in top2]
    finding = (
        f"October to December delivers {pct(q4)} of annual revenue against an even-split baseline of 25%. "
        f"{names[0]} and {names[1]} are the two strongest months."
    )
    rec = ("Build stock and staffing for the autumn peak ahead of September, and schedule promotions "
           "in the quiet early-year months to even out demand.")
    return Insight("Seasonality", "Sales peak late in the year", pct(q4), finding, rec, "neutral")


def _loss_products(df: pd.DataFrame) -> Insight | None:
    lm = metrics.loss_makers(df)
    n_products = df["Product Name"].nunique()
    if lm.empty or n_products == 0:
        return None
    worst = lm.iloc[0]
    finding = (
        f"{num(len(lm))} of {num(n_products)} products ({pct(len(lm) / n_products)}) lose money in total, "
        f"costing {compact(-lm['profit'].sum())}. The biggest drain is {worst['Product Name']} "
        f"at {compact(worst['profit'])}."
    )
    rec = ("Reprice or delist the worst 20 products, and check whether their losses come from "
           "discounting or from high unit cost.")
    return Insight("Products", f"{num(len(lm))} products are loss-making", compact(lm["profit"].sum()),
                   finding, rec, "warning")


def _customers(df: pd.DataFrame) -> Insight | None:
    c = df.groupby("Customer ID")["Sales"].sum().sort_values(ascending=False)
    if len(c) < 10:
        return None
    top_n = max(1, round(len(c) * 0.2))
    share = c.head(top_n).sum() / c.sum()
    finding = f"The top 20% of customers ({num(top_n)} of {num(len(c))}) generate {pct(share)} of revenue."
    rec = ("Protect this group with a loyalty or account-management programme, and use their buying "
           "patterns to target look-alike customers.")
    return Insight("Customers", "Revenue is concentrated", pct(share), finding, rec, "neutral")


_BUILDERS = [_growth, _discounts, _sub_category_losses, _categories, _regions,
             _loss_products, _seasonality, _customers]


def generate_insights(df: pd.DataFrame) -> list[Insight]:
    if df.empty:
        return []
    return [i for i in (b(df) for b in _BUILDERS) if i is not None]


if __name__ == "__main__":
    from .data_loader import load_clean

    frame, _ = load_clean()
    for i, item in enumerate(generate_insights(frame), 1):
        print(f"{i}. [{item.tag}] {item.headline}\n   {item.finding}\n   -> {item.recommendation}\n")
