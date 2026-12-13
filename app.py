"""Meridian: a Sales Intelligence dashboard for the Sample Superstore dataset.

Run with:  streamlit run app.py
"""
from __future__ import annotations

from datetime import date

import pandas as pd
import streamlit as st

from src import charts, metrics, theme
from src.data_loader import load_clean
from src.filters import Filters, active_filter_count, apply_filters
from src.fmt import compact, money, num, pct
from src.insights import generate_insights

st.set_page_config(page_title="Meridian · Sales Intelligence", page_icon="🪐", layout="wide",
                   initial_sidebar_state="auto")
st.markdown(theme.css(), unsafe_allow_html=True)

PAGES = ["Executive Overview", "Sales Analysis", "Profitability", "Interactive Explorer",
         "Business Insights", "Data & Method"]
DIMENSIONS = ["Category", "Sub-Category", "Region", "State", "City", "Segment", "Ship Mode",
              "Product Name", "Customer Name"]
SOURCE_LINE = ('Data: "Sample - Superstore", a fictional retailer\'s sample dataset published by Tableau. '
               "Copy used from github.com/leonism/sample-superstore. See the Data & Method page for details.")


@st.cache_data(show_spinner="Loading and cleaning the dataset…")
def load_data():
    return load_clean()


def chart(fig, key: str) -> None:
    st.plotly_chart(fig, theme=None, config=charts.PLOT_CONFIG, key=key)


def panel(name: str):
    return st.container(key=f"panel_{name}")


# --------------------------------------------------------------------------- sidebar

def reset_filters(min_d: date, max_d: date) -> None:
    st.session_state["f_date"] = (min_d, max_d)
    for key in ("f_region", "f_cat", "f_sub", "f_prod"):
        st.session_state[key] = []


def keep_valid(key: str, options: list[str]) -> None:
    """Drop selections that a parent filter has made unavailable."""
    st.session_state[key] = [v for v in st.session_state.get(key, []) if v in options]


def sidebar(df: pd.DataFrame) -> tuple[str, Filters]:
    min_d, max_d = df["Order Date"].min().date(), df["Order Date"].max().date()
    st.session_state.setdefault("f_date", (min_d, max_d))
    with st.sidebar:
        st.markdown(theme.brand(), unsafe_allow_html=True)
        st.markdown(theme.side_label("Navigate"), unsafe_allow_html=True)
        page = st.radio("Section", PAGES, key="nav", label_visibility="collapsed")

        st.markdown(theme.side_label("Filters"), unsafe_allow_html=True)
        picked = st.date_input("Order date", key="f_date", min_value=min_d, max_value=max_d)
        regions = sorted(df["Region"].unique())
        categories = sorted(df["Category"].unique())
        keep_valid("f_region", regions)
        keep_valid("f_cat", categories)
        region_sel = st.multiselect("Region", regions, key="f_region", placeholder="All regions")
        cat_sel = st.multiselect("Category", categories, key="f_cat", placeholder="All categories")

        scope = df[df["Category"].isin(cat_sel)] if cat_sel else df
        subs = sorted(scope["Sub-Category"].unique())
        keep_valid("f_sub", subs)
        sub_sel = st.multiselect("Sub-category", subs, key="f_sub", placeholder="All sub-categories")

        scope = scope[scope["Sub-Category"].isin(sub_sel)] if sub_sel else scope
        products = sorted(scope["Product Name"].unique())
        keep_valid("f_prod", products)
        prod_sel = st.multiselect("Product", products, key="f_prod", placeholder=f"Search {len(products):,} products")
        st.button("Reset filters", on_click=reset_filters, args=(min_d, max_d), width="stretch")

    if isinstance(picked, (tuple, list)) and len(picked) == 2:
        start, end = picked
    elif isinstance(picked, (tuple, list)) and len(picked) == 1:
        start, end = picked[0], max_d
    else:
        start, end = min_d, max_d
    return page, Filters(start=start, end=end, regions=tuple(region_sel), categories=tuple(cat_sel),
                         sub_categories=tuple(sub_sel), products=tuple(prod_sel))


def sidebar_footer(full: pd.DataFrame, view: pd.DataFrame, n_filters: int) -> None:
    with st.sidebar:
        st.markdown(
            f'<div class="side-foot"><b>{len(view):,}</b> of {len(full):,} order lines in view<br>'
            f"<b>{n_filters}</b> filter{'s' if n_filters != 1 else ''} active<br>"
            "CodeAlpha · Data Analytics · Task 3</div>", unsafe_allow_html=True)


# ----------------------------------------------------------------------------- pages

def kpi_cards(df: pd.DataFrame) -> str:
    k, y, m, yr = metrics.kpis(df), metrics.yoy(df), metrics.monthly(df), metrics.yearly(df)

    def pill(change: float | None, unit: str = "%") -> str:
        if y is None or change is None:
            return theme.delta_pill("no prior year in view", "flat")
        direction = "flat" if abs(change) < 1e-9 else ("up" if change > 0 else "down")
        text = f"{abs(change) * 100:.1f}{'' if unit == '%' else ' pp'}{'%' if unit == '%' else ''} vs {y['prior_year']}"
        return theme.delta_pill(text, direction)

    cards = [
        ("Total revenue", compact(k["revenue"]), pill(y and y["revenue"]), m["revenue"].tolist(), money(k["revenue"], 2)),
        ("Total profit", compact(k["profit"]), pill(y and y["profit"]), m["profit"].tolist(), money(k["profit"], 2)),
        ("Total orders", num(k["orders"]), pill(y and y["orders"]), m["orders"].tolist(), f"{k['orders']:,} distinct orders"),
        ("Average order value", money(k["aov"], 2), pill(y and y["aov"]), m["aov"].tolist(), money(k["aov"], 2)),
        ("Profit margin", pct(k["margin"]), pill(y and y["margin_pp"], unit="pp"), m["margin"].tolist(),
         f"Profit / revenue = {pct(k['margin'], 2)}"),
    ]
    html = []
    palette = [theme.EARTH, theme.SUNLIT, theme.EARTH, theme.SUNLIT, theme.GAIN]
    for i, (label, value, delta, series, title) in enumerate(cards):
        html.append(theme.kpi_card(i, label, value, delta, theme.sparkline(series, palette[i], f"k{i}"), title))
    if y and y["revenue"] is not None:
        sign = "up" if y["revenue"] >= 0 else "down"
        html.append(theme.kpi_card(
            5, "Revenue growth, year over year", f"{y['revenue'] * 100:+.1f}%",
            theme.delta_pill(f"{y['current_year']} vs {y['prior_year']} · {y['months']} mo", sign),
            theme.sparkline(yr["revenue"].tolist(), theme.EARTH, "k5"),
            "Latest year against the previous year, same months only"))
    else:
        html.append(theme.kpi_card(5, "Revenue growth, year over year", "n/a",
                                   theme.delta_pill("needs two years in view", "flat"), "", "No comparable prior year"))
    return theme.kpi_grid(html)


def page_overview(df: pd.DataFrame, full: pd.DataFrame, n_filters: int) -> None:
    lo, hi = df["Order Date"].min(), df["Order Date"].max()
    st.markdown(theme.hero(
        "Superstore retail · four years of orders",
        "SALES INTELLIGENCE",
        "Revenue, profit and customer behaviour in one view. Every figure and chart recalculates from your filters.",
        [("Data window", f"{lo:%d %b %Y} → {hi:%d %b %Y}"),
         ("Order lines in view", f"{len(df):,} of {len(full):,}"),
         ("Filters active", str(n_filters))]), unsafe_allow_html=True)
    st.markdown(kpi_cards(df), unsafe_allow_html=True)

    left, right = st.columns([2, 1], gap="medium")
    with left, panel("trend"):
        chart(charts.monthly_trend(df), "ov_trend")
    with right, panel("yearly"):
        chart(charts.yearly_bars(df), "ov_yearly")

    left, right = st.columns(2, gap="medium")
    with left, panel("mix"):
        chart(charts.category_donut(df), "ov_mix")
    with right, panel("region"):
        chart(charts.region_grouped(df), "ov_region")

    insights = generate_insights(df)[:3]
    if insights:
        st.markdown(theme.section("What the data says", "first three of the findings on the Business Insights page"),
                    unsafe_allow_html=True)
        st.markdown('<div class="teaser-grid">' + "".join(
            theme.teaser_card(i, x.tag, x.headline, x.finding) for i, x in enumerate(insights)) + "</div>",
            unsafe_allow_html=True)


def page_sales(df: pd.DataFrame) -> None:
    k = metrics.kpis(df)
    st.markdown(theme.page_head(
        "Sales analysis", "Where revenue comes from over time, across the catalogue and across the country.",
        f"{compact(k['revenue'])} revenue · {k['orders']:,} orders"), unsafe_allow_html=True)

    left, right = st.columns([2, 1], gap="medium")
    with left, panel("s_trend"):
        chart(charts.monthly_trend(df), "s_trend")
    with right, panel("s_cat"):
        chart(charts.category_bar(df), "s_cat")

    left, right = st.columns([3, 2], gap="medium")
    with left, panel("s_sub"):
        chart(charts.subcategory_bar(df), "s_sub")
    with right:
        with panel("s_region"):
            chart(charts.region_bar(df), "s_region")
        with panel("s_state"):
            chart(charts.state_bar(df, "revenue", 8), "s_state")

    st.markdown(theme.section("Best sellers"), unsafe_allow_html=True)
    left, right = st.columns([3, 2], gap="medium")
    with left, panel("s_top"):
        c1, c2 = st.columns([2, 1])
        by = c1.segmented_control("Rank products by", ["revenue", "profit", "quantity"], default="revenue",
                                  key="top_by", format_func=lambda s: {"revenue": "Revenue", "profit": "Profit", "quantity": "Units"}[s])
        n = c2.slider("How many", 5, 20, 10, key="top_n")
        chart(charts.top_products_bar(df, n, by or "revenue"), "s_top")
    with right, panel("s_season"):
        chart(charts.seasonality_lines(df), "s_season")


def page_profit(df: pd.DataFrame) -> None:
    k = metrics.kpis(df)
    st.markdown(theme.page_head(
        "Profitability", "Which parts of the business earn money, which lose it, and what discounting does to the result.",
        f"{compact(k['profit'])} profit · {pct(k['margin'])} margin"), unsafe_allow_html=True)

    left, right = st.columns(2, gap="medium")
    with left, panel("p_cat"):
        chart(charts.profit_bar(df, "Category", "Profit by category"), "p_cat")
    with right, panel("p_region"):
        chart(charts.profit_bar(df, "Region", "Profit by region"), "p_region")

    left, right = st.columns([3, 2], gap="medium")
    with left, panel("p_sub"):
        chart(charts.profit_bar(df, "Sub-Category", "Profit by sub-category", horizontal=True, height=580), "p_sub")
    with right, panel("p_state"):
        states = metrics.by_dimension(df, "State")
        worst = states.sort_values("profit").head(10) if not states.empty else states
        chart(charts.profit_bar(df[df["State"].isin(worst["State"])] if not states.empty else df, "State",
                                "Ten weakest states by profit", "Lowest profit first", horizontal=True, height=580), "p_state")

    st.markdown(theme.section("Discount versus profit", "does discounting pay for itself?"), unsafe_allow_html=True)
    left, right = st.columns([3, 2], gap="medium")
    with left, panel("p_scatter"):
        chart(charts.discount_scatter(df), "p_scatter")
    with right, panel("p_bands"):
        chart(charts.discount_band_bars(df), "p_bands")

    st.markdown(theme.section("Loss-making products", "total profit below zero in the current selection"),
                unsafe_allow_html=True)
    lm = metrics.loss_makers(df)
    left, right = st.columns([2, 3], gap="medium")
    with left, panel("p_loss"):
        chart(charts.loss_makers_bar(df, 10), "p_loss")
    with right, panel("p_losstable"):
        st.markdown(f'<p class="note">{len(lm):,} of {df["Product Name"].nunique():,} products lose money. '
                    f"Combined loss {money(lm['profit'].sum()) if not lm.empty else '$0'}.</p>", unsafe_allow_html=True)
        if lm.empty:
            st.markdown(theme.empty_state("No loss-making products", "Every product in this selection is profitable."),
                        unsafe_allow_html=True)
        else:
            table = lm.rename(columns={"Product Name": "Product", "revenue": "Revenue", "profit": "Profit", "orders": "Orders",
                                       "quantity": "Units", "avg_discount": "Avg discount", "margin": "Margin"})
            table = table[["Product", "Profit", "Revenue", "Avg discount"]]
            st.dataframe(table, hide_index=True, height=420, column_config={
                "Product": st.column_config.TextColumn(width="medium"),
                "Profit": st.column_config.NumberColumn(format="dollar", width="small"),
                "Revenue": st.column_config.NumberColumn(format="dollar", width="small"),
                "Avg discount": st.column_config.NumberColumn(format="percent", width="small"),
            })
            st.download_button("Download loss-makers CSV", table.to_csv(index=False).encode("utf-8"),
                               "loss_making_products.csv", "text/csv")

    with st.expander("Statistical view: correlation between numeric fields"):
        if len(df) > 2:
            st.pyplot(charts.correlation_figure(df), width="content")
            st.markdown('<p class="note">Profit and discount move in opposite directions, which supports the discount findings above.</p>',
                        unsafe_allow_html=True)


def page_explorer(df: pd.DataFrame) -> None:
    st.markdown(theme.page_head(
        "Interactive explorer", "Build your own view. The chart and the table both follow the sidebar filters.",
        f"{len(df):,} order lines in view"), unsafe_allow_html=True)
    with panel("e_controls"):
        c1, c2, c3, c4 = st.columns([1.2, 1.2, 1.4, 1])
        dim = c1.selectbox("Group by", DIMENSIONS, key="e_dim")
        measure = c2.selectbox("Measure", metrics.MEASURES, key="e_measure")
        kind = c3.segmented_control("Chart", ["Ranking", "Trend over time", "Share"], default="Ranking", key="e_kind")
        top_n = c4.slider("Top N", 3, 15, 8, key="e_topn")
        grain = "Month"
        if kind == "Trend over time":
            grain = st.segmented_control("Time grain", ["Month", "Quarter", "Year"], default="Month", key="e_grain") or "Month"
    with panel("e_chart"):
        chart(charts.explorer_figure(df, dim, measure, kind or "Ranking", top_n, grain), "e_chart")

    st.markdown(theme.section("Rows behind the charts", "first 500 order lines, newest first"), unsafe_allow_html=True)
    cols = ["Order Date", "Order ID", "Customer Name", "Region", "State", "Category", "Sub-Category", "Product Name",
            "Sales", "Quantity", "Discount", "Profit"]
    with panel("e_table"):
        st.dataframe(df.sort_values("Order Date", ascending=False)[cols].head(500), hide_index=True, height=380,
                     column_config={"Order Date": st.column_config.DateColumn(format="DD MMM YYYY"),
                                    "Sales": st.column_config.NumberColumn(format="$%.2f"),
                                    "Profit": st.column_config.NumberColumn(format="$%.2f"),
                                    "Discount": st.column_config.NumberColumn(format="percent")})
        st.download_button(f"Download all {len(df):,} filtered rows as CSV", df[cols].to_csv(index=False).encode("utf-8"),
                           "superstore_filtered.csv", "text/csv")


def page_insights(df: pd.DataFrame) -> None:
    items = generate_insights(df)
    st.markdown(theme.page_head(
        "Business insights", "Findings and recommendations calculated from the data in view. Change a filter and they update.",
        f"{len(items)} insights"), unsafe_allow_html=True)
    if not items:
        st.markdown(theme.empty_state("Not enough data", "Widen the filters to generate insights."), unsafe_allow_html=True)
        return
    st.markdown('<div class="insight-grid">' + "".join(
        theme.insight_card(i, x.tag, x.headline, x.value, x.finding, x.recommendation, x.tone)
        for i, x in enumerate(items)) + "</div>", unsafe_allow_html=True)
    st.markdown('<p class="note" style="margin-top:18px">Each statement is built from a Pandas calculation on the filtered data. '
                "Recommendations are suggestions drawn from those numbers and should be checked against operational "
                "context before acting. This dataset describes a sample retailer.</p>", unsafe_allow_html=True)


def page_method(full: pd.DataFrame, report) -> None:
    st.markdown(theme.page_head(
        "Data and method", "Where the data comes from, how it was cleaned, and how each number is defined.",
        f"{report.final_rows:,} order lines"), unsafe_allow_html=True)

    st.markdown(theme.section("Data quality report", f"{report.raw_rows:,} raw rows → {report.final_rows:,} order lines"),
                unsafe_allow_html=True)
    with panel("m_clean"):
        st.dataframe(report.as_table(), hide_index=True, width="stretch")
        st.markdown(f'<p class="note">Raw file: {report.raw_rows:,} rows, {report.raw_columns} columns, {report.raw_missing_cells:,} '
                    f"empty cells (almost all in the {report.stray_rows_removed} rows from other worksheets). "
                    f"Clean data: {report.final_rows:,} rows with no missing values in any analysed column. "
                    f"Order dates run from {report.date_min:%d %b %Y} to {report.date_max:%d %b %Y}.</p>", unsafe_allow_html=True)

    st.markdown(theme.section("How each number is calculated"), unsafe_allow_html=True)
    with panel("m_defs"):
        st.dataframe(pd.DataFrame([
            ("Total revenue", "Sum of Sales"),
            ("Total profit", "Sum of Profit"),
            ("Total orders", "Count of distinct Order ID"),
            ("Average order value", "Total revenue ÷ total orders"),
            ("Profit margin", "Total profit ÷ total revenue (a ratio of sums, not an average of row margins)"),
            ("Year-over-year", "Latest year in view against the previous year, using only the months present in the latest year"),
            ("Loss-making product", "A product whose total profit inside the current filter is below zero"),
            ("Discount band", "Order lines grouped by discount: 0%, 1-10%, 11-20%, 21-30%, 31-50%, 51%+"),
        ], columns=["Measure", "Definition"]), hide_index=True, width="stretch")

    st.markdown(theme.section("Dataset attribution"), unsafe_allow_html=True)
    with panel("m_attr"):
        st.markdown(
            "**Sample - Superstore** is a fictional retailer's sample dataset supplied by **Tableau Software** with Tableau Desktop "
            "(orders from 2015 to 2018 across the United States). The copy in this project was downloaded from "
            "[github.com/leonism/sample-superstore](https://github.com/leonism/sample-superstore) "
            "(`data/superstore.csv`). The original workbook is available from "
            "[Tableau Public sample data](https://public.tableau.com/app/learn/sample-data). "
            "The data describes a fictional company and its orders are sample records, so the findings illustrate method, not a real business.")

    st.markdown(f'<p class="attrib">{SOURCE_LINE}</p>', unsafe_allow_html=True)


# ------------------------------------------------------------------------------ main

def main() -> None:
    full, report = load_data()
    page, filt = sidebar(full)
    view = apply_filters(full, filt)
    n_filters = active_filter_count(full, filt)
    sidebar_footer(full, view, n_filters)

    if page == "Data & Method":
        page_method(full, report)
        return
    if view.empty:
        st.markdown(theme.page_head(page, "Nothing matches the current filters.", "0 order lines"), unsafe_allow_html=True)
        st.markdown(theme.empty_state("No orders match", "Widen the date range or clear a filter in the sidebar, "
                                      "or press Reset filters."), unsafe_allow_html=True)
        return

    if page == "Executive Overview":
        page_overview(view, full, n_filters)
    elif page == "Sales Analysis":
        page_sales(view)
    elif page == "Profitability":
        page_profit(view)
    elif page == "Interactive Explorer":
        page_explorer(view)
    else:
        page_insights(view)
    st.markdown(f'<p class="attrib">{SOURCE_LINE}</p>', unsafe_allow_html=True)


main()
