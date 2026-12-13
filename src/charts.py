"""Plotly figures (plus one Seaborn figure) in a single dark, cinematic style.

Every function takes the already-filtered DataFrame, so a chart can never show
data that the KPI cards do not.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from . import metrics
from .fmt import compact, pct

# Palette
VOID = "#05070c"
PANEL = "#0b0f18"
REGOLITH = "#c9ccd3"
DUST = "#8b909b"
EARTH = "#6fb6ff"
SUNLIT = "#f2e6c9"
GAIN = "#5fd3a5"
LOSS = "#ff7a7a"
VIOLET = "#b49cff"
TEAL = "#7fd1c1"
AMBER = "#f2b872"

CATEGORY_COLORS = {"Technology": EARTH, "Furniture": AMBER, "Office Supplies": TEAL}
REGION_COLORS = {"West": EARTH, "East": SUNLIT, "Central": VIOLET, "South": TEAL}
YEAR_COLORS = ["#4b5262", "#7b8aa6", "#a8cdf2", EARTH]
MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

FONT = "Manrope, -apple-system, 'Segoe UI', sans-serif"
GRID = "rgba(255,255,255,0.06)"
PLOT_CONFIG = {"displayModeBar": False, "responsive": True}


def _style(fig: go.Figure, title: str, subtitle: str = "", height: int = 380, legend: bool = False) -> go.Figure:
    fig.update_layout(
        title=dict(
            text=title, x=0, xanchor="left", y=0.97, yanchor="top",
            font=dict(size=16, color="#ffffff", family=FONT),
            subtitle=dict(text=subtitle, font=dict(size=12, color=DUST, family=FONT)),
        ),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family=FONT, color=REGOLITH, size=12),
        height=height, margin=dict(l=6, r=10, t=104 if legend else 78, b=10),
        showlegend=legend,
        legend=dict(orientation="h", y=1.0, yanchor="bottom", x=1, xanchor="right",
                    font=dict(size=11, color=REGOLITH), bgcolor="rgba(0,0,0,0)"),
        hoverlabel=dict(bgcolor=PANEL, bordercolor="rgba(111,182,255,0.55)",
                        font=dict(family=FONT, color="#ffffff", size=12)),
        bargap=0.32,
    )
    fig.update_xaxes(gridcolor=GRID, zeroline=False, linecolor="rgba(255,255,255,0.14)",
                     ticks="", automargin=True, tickfont=dict(color=DUST))
    fig.update_yaxes(gridcolor=GRID, zeroline=False, linecolor="rgba(255,255,255,0)",
                     ticks="", automargin=True, tickfont=dict(color=DUST))
    return fig


def empty_figure(title: str, message: str = "No data for the current filters") -> go.Figure:
    fig = go.Figure()
    fig.add_annotation(text=message, showarrow=False, font=dict(size=14, color=DUST), x=0.5, y=0.5,
                       xref="paper", yref="paper")
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    return _style(fig, title, height=300)


def _money_axis(fig: go.Figure, axis: str = "y") -> None:
    getattr(fig, f"update_{axis}axes")(tickformat="$~s")


def _truncate(text: str, n: int = 34) -> str:
    return text if len(text) <= n else text[: n - 1].rstrip() + "…"


# --------------------------------------------------------------------- overview

def monthly_trend(df: pd.DataFrame) -> go.Figure:
    title = "Monthly revenue and profit"
    m = metrics.monthly(df)
    if m.empty:
        return empty_figure(title)
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=m["Month"], y=m["revenue"], name="Revenue", mode="lines",
        line=dict(color=EARTH, width=2.4, shape="spline", smoothing=0.5),
        fill="tozeroy", fillcolor="rgba(111,182,255,0.10)",
        hovertemplate="<b>%{x|%b %Y}</b><br>Revenue $%{y:,.0f}<extra></extra>",
    ))
    fig.add_trace(go.Scatter(
        x=m["Month"], y=m["profit"], name="Profit", mode="lines",
        line=dict(color=SUNLIT, width=2, shape="spline", smoothing=0.5),
        hovertemplate="<b>%{x|%b %Y}</b><br>Profit $%{y:,.0f}<extra></extra>",
    ))
    peak = m.loc[m["revenue"].idxmax()]
    fig.add_annotation(x=peak["Month"], y=peak["revenue"], text=f"Peak {compact(peak['revenue'])}",
                       showarrow=True, arrowhead=0, arrowcolor=DUST, ax=0, ay=-34,
                       font=dict(size=11, color="#ffffff"), bgcolor=PANEL, bordercolor="rgba(111,182,255,0.4)")
    _style(fig, title, "Order-date months in the current selection", legend=True)
    _money_axis(fig)
    fig.update_xaxes(tickformat="%b %Y")
    fig.update_yaxes(range=[min(0, m["profit"].min() * 1.2), m["revenue"].max() * 1.22])
    fig.update_layout(hovermode="x unified")
    return fig


def yearly_bars(df: pd.DataFrame) -> go.Figure:
    title = "Revenue and profit by year"
    y = metrics.yearly(df)
    if y.empty:
        return empty_figure(title)
    years = y["Year"].astype(str)
    labels = [
        compact(r) + (f"<br>{g * 100:+.1f}% YoY" if pd.notna(g) else "")
        for r, g in zip(y["revenue"], y["yoy"])
    ]
    fig = go.Figure()
    fig.add_trace(go.Bar(x=years, y=y["revenue"], name="Revenue", marker_color=EARTH, text=labels,
                         textposition="outside", textfont=dict(size=11, color=REGOLITH), cliponaxis=False,
                         constraintext="none",
                         hovertemplate="<b>%{x}</b><br>Revenue $%{y:,.0f}<extra></extra>"))
    fig.add_trace(go.Bar(x=years, y=y["profit"], name="Profit", marker_color=SUNLIT,
                         hovertemplate="<b>%{x}</b><br>Profit $%{y:,.0f}<extra></extra>"))
    _style(fig, title, "YoY shown where both years cover the same months", legend=True)
    fig.update_layout(barmode="group", bargap=0.28, bargroupgap=0.06)
    _money_axis(fig)
    fig.update_yaxes(range=[0, max(y["revenue"].max() * 1.22, 1)])
    return fig


def category_donut(df: pd.DataFrame) -> go.Figure:
    title = "Revenue share by category"
    g = metrics.by_dimension(df, "Category")
    if g.empty:
        return empty_figure(title)
    g = g.sort_values("revenue", ascending=False)
    fig = go.Figure(go.Pie(
        labels=g["Category"], values=g["revenue"], hole=0.62, sort=False, direction="clockwise",
        marker=dict(colors=[CATEGORY_COLORS.get(c, DUST) for c in g["Category"]],
                    line=dict(color=VOID, width=3)),
        textinfo="percent", textposition="inside", insidetextfont=dict(size=13, color=VOID, family=FONT),
        hovertemplate="<b>%{label}</b><br>Revenue $%{value:,.0f}<br>%{percent}<extra></extra>",
    ))
    fig.add_annotation(text=f"<b>{compact(g['revenue'].sum())}</b><br><span style='font-size:11px;color:{DUST}'>revenue</span>",
                       showarrow=False, font=dict(size=20, color="#ffffff"), x=0.5, y=0.5)
    return _style(fig, title, "Share of total sales in the selection", legend=True, height=380)


def region_grouped(df: pd.DataFrame) -> go.Figure:
    title = "Revenue and profit by region"
    g = metrics.by_dimension(df, "Region")
    if g.empty:
        return empty_figure(title)
    g = g.sort_values("revenue", ascending=False)
    fig = go.Figure()
    fig.add_trace(go.Bar(x=g["Region"], y=g["revenue"], name="Revenue", marker_color=EARTH,
                         text=[compact(v) for v in g["revenue"]], textposition="outside", cliponaxis=False,
                         textfont=dict(size=11, color=REGOLITH), constraintext="none",
                         hovertemplate="<b>%{x}</b><br>Revenue $%{y:,.0f}<extra></extra>"))
    fig.add_trace(go.Bar(x=g["Region"], y=g["profit"], name="Profit", marker_color=SUNLIT,
                         text=[compact(v) for v in g["profit"]], textposition="outside", cliponaxis=False,
                         textfont=dict(size=11, color=REGOLITH), constraintext="none",
                         hovertemplate="<b>%{x}</b><br>Profit $%{y:,.0f}<extra></extra>"))
    _style(fig, title, "Sorted by revenue", legend=True, height=360)
    fig.update_layout(barmode="group", bargroupgap=0.06)
    _money_axis(fig)
    fig.update_yaxes(range=[min(0, g["profit"].min() * 1.3), g["revenue"].max() * 1.2])
    return fig


# ------------------------------------------------------------------ sales analysis

def seasonality_lines(df: pd.DataFrame) -> go.Figure:
    title = "Seasonality: revenue by month of year"
    p = metrics.seasonality(df)
    if p.empty:
        return empty_figure(title)
    n = len(p.index)
    year_colors = YEAR_COLORS[-n:] if n <= len(YEAR_COLORS) else [YEAR_COLORS[i % len(YEAR_COLORS)] for i in range(n)]
    fig = go.Figure()
    for i, year in enumerate(p.index):
        fig.add_trace(go.Scatter(
            x=[MONTH_NAMES[m - 1] for m in p.columns], y=p.loc[year].values, name=str(year), mode="lines+markers",
            line=dict(color=year_colors[i], width=2.2),
            marker=dict(size=5),
            hovertemplate=f"<b>%{{x}} {year}</b><br>Revenue $%{{y:,.0f}}<extra></extra>",
        ))
    _style(fig, title, "Each line is one calendar year", legend=True)
    _money_axis(fig)
    fig.update_layout(hovermode="x unified")
    return fig


def category_bar(df: pd.DataFrame) -> go.Figure:
    title = "Sales by category"
    g = metrics.by_dimension(df, "Category")
    if g.empty:
        return empty_figure(title)
    g = g.sort_values("revenue")
    fig = go.Figure(go.Bar(
        y=g["Category"], x=g["revenue"], orientation="h",
        marker_color=[CATEGORY_COLORS.get(c, DUST) for c in g["Category"]],
        text=[compact(v) for v in g["revenue"]], textposition="outside", cliponaxis=False,
        textfont=dict(size=11, color=REGOLITH),
        hovertemplate="<b>%{y}</b><br>Revenue $%{x:,.0f}<extra></extra>",
    ))
    _style(fig, title, "Total revenue", height=360)
    _money_axis(fig, "x")
    fig.update_xaxes(range=[0, g["revenue"].max() * 1.2])
    return fig


def subcategory_bar(df: pd.DataFrame) -> go.Figure:
    title = "Sales by sub-category"
    g = metrics.by_dimension(df, ["Sub-Category", "Category"])
    if g.empty:
        return empty_figure(title)
    g = g.sort_values("revenue")
    order = g["Sub-Category"].astype(str).tolist()
    fig = go.Figure()
    for cat in ["Technology", "Furniture", "Office Supplies"]:
        part = g[g["Category"] == cat]
        if part.empty:
            continue
        fig.add_trace(go.Bar(
            y=part["Sub-Category"].astype(str), x=part["revenue"], orientation="h", name=cat,
            marker_color=CATEGORY_COLORS[cat],
            text=[compact(v) for v in part["revenue"]], textposition="outside", cliponaxis=False,
            textfont=dict(size=11, color=REGOLITH),
            hovertemplate="<b>%{y}</b><br>Revenue $%{x:,.0f}<extra></extra>",
        ))
    _style(fig, title, "Colour shows the parent category", legend=True, height=560)
    fig.update_layout(bargap=0.22)
    fig.update_yaxes(categoryorder="array", categoryarray=order)
    _money_axis(fig, "x")
    fig.update_xaxes(range=[0, g["revenue"].max() * 1.16])
    return fig


def region_bar(df: pd.DataFrame) -> go.Figure:
    title = "Sales by region"
    g = metrics.by_dimension(df, "Region")
    if g.empty:
        return empty_figure(title)
    g = g.sort_values("revenue")
    fig = go.Figure(go.Bar(
        y=g["Region"], x=g["revenue"], orientation="h",
        marker_color=[REGION_COLORS.get(r, DUST) for r in g["Region"]],
        text=[compact(v) for v in g["revenue"]], textposition="outside", cliponaxis=False,
        textfont=dict(size=11, color=REGOLITH),
        hovertemplate="<b>%{y}</b><br>Revenue $%{x:,.0f}<extra></extra>",
    ))
    _style(fig, title, "Total revenue", height=260)
    _money_axis(fig, "x")
    fig.update_xaxes(range=[0, g["revenue"].max() * 1.2])
    return fig


def top_products_bar(df: pd.DataFrame, n: int = 10, by: str = "revenue") -> go.Figure:
    label = {"revenue": "revenue", "profit": "profit", "quantity": "units sold"}[by]
    title = f"Top {n} products by {label}"
    g = metrics.top_products(df, n, by)
    if g.empty:
        return empty_figure(title)
    g = g.sort_values(by)
    is_money = by != "quantity"
    fig = go.Figure(go.Bar(
        y=[_truncate(p) for p in g["Product Name"]], x=g[by], orientation="h",
        marker_color=[CATEGORY_COLORS.get(c, DUST) for c in g["Category"]],
        customdata=np.stack([g["Product Name"], g["Category"]], axis=-1),
        text=[compact(v) if is_money else f"{v:,.0f}" for v in g[by]], textposition="outside", cliponaxis=False,
        textfont=dict(size=11, color=REGOLITH),
        hovertemplate="<b>%{customdata[0]}</b><br>%{customdata[1]}<br>"
                      + ("$%{x:,.0f}" if is_money else "%{x:,.0f} units") + "<extra></extra>",
    ))
    _style(fig, title, "Colour shows the parent category", height=max(300, 34 * len(g) + 110))
    if is_money:
        _money_axis(fig, "x")
    fig.update_xaxes(range=[min(0, g[by].min() * 1.3), g[by].max() * 1.2])
    return fig


def state_bar(df: pd.DataFrame, by: str = "revenue", n: int = 10) -> go.Figure:
    title = f"Top {n} states by {'revenue' if by == 'revenue' else 'profit'}"
    g = metrics.by_dimension(df, "State")
    if g.empty:
        return empty_figure(title)
    g = g.sort_values(by, ascending=False).head(n).sort_values(by)
    colors = [EARTH if v >= 0 else LOSS for v in g[by]]
    fig = go.Figure(go.Bar(
        y=g["State"].astype(str), x=g[by], orientation="h", marker_color=colors,
        text=[compact(v) for v in g[by]], textposition="outside", cliponaxis=False,
        textfont=dict(size=11, color=REGOLITH),
        hovertemplate="<b>%{y}</b><br>$%{x:,.0f}<extra></extra>",
    ))
    _style(fig, title, "Highest first", height=max(300, 32 * len(g) + 110))
    _money_axis(fig, "x")
    fig.update_xaxes(range=[min(0, g[by].min() * 1.6), g[by].max() * 1.2])
    return fig


# ------------------------------------------------------------------- profitability

def profit_bar(df: pd.DataFrame, dim: str, title: str, subtitle: str = "Bar label shows profit and margin",
               horizontal: bool = False, height: int = 360) -> go.Figure:
    g = metrics.by_dimension(df, dim)
    if g.empty:
        return empty_figure(title)
    g = g.sort_values("profit", ascending=horizontal)
    colors = [GAIN if v >= 0 else LOSS for v in g["profit"]]
    text = [f"{compact(p)} · {pct(m)}" for p, m in zip(g["profit"], g["margin"])]
    cd = np.stack([g["revenue"], g["margin"] * 100], axis=-1)
    hover = ("<b>%{y}</b>" if horizontal else "<b>%{x}</b>") + \
            "<br>Profit $%{" + ("x" if horizontal else "y") + ":,.0f}<br>Revenue $%{customdata[0]:,.0f}" \
            "<br>Margin %{customdata[1]:.1f}%<extra></extra>"
    fig = go.Figure(go.Bar(
        x=g["profit"] if horizontal else g[dim].astype(str),
        y=g[dim].astype(str) if horizontal else g["profit"],
        orientation="h" if horizontal else "v",
        marker_color=colors, text=text, textposition="outside", cliponaxis=False,
        textfont=dict(size=11, color=REGOLITH), customdata=cd, hovertemplate=hover,
    ))
    _style(fig, title, subtitle, height=height)
    lo, hi = min(0, g["profit"].min()), max(g["profit"].max(), 1)
    span = hi - lo
    if horizontal:
        _money_axis(fig, "x")
        fig.update_xaxes(range=[lo - span * 0.55 if lo < 0 else 0, hi + span * 0.3])
        fig.add_vline(x=0, line_color="rgba(255,255,255,0.25)", line_width=1)
    else:
        _money_axis(fig, "y")
        fig.update_yaxes(range=[lo - span * 0.18 if lo < 0 else 0, hi + span * 0.22])
        fig.add_hline(y=0, line_color="rgba(255,255,255,0.25)", line_width=1)
    return fig


def discount_scatter(df: pd.DataFrame) -> go.Figure:
    title = "Discount versus profit, order line by order line"
    if df.empty:
        return empty_figure(title)
    rng = np.random.default_rng(7)
    jitter = rng.uniform(-0.011, 0.011, len(df))  # discounts are a few fixed values; spread them so dots stay visible
    x = (df["Discount"].to_numpy() + jitter) * 100
    gain = (df["Profit"] >= 0).to_numpy()
    cd = np.stack([df["Product Name"].map(_truncate).to_numpy(), (df["Discount"] * 100).to_numpy()], axis=-1)
    fig = go.Figure()
    for mask, name, color in ((gain, "Profitable line", GAIN), (~gain, "Loss-making line", LOSS)):
        fig.add_trace(go.Scattergl(
            x=x[mask], y=df["Profit"].to_numpy()[mask], mode="markers", name=name,
            marker=dict(size=4.5, color=color, opacity=0.42), customdata=cd[mask],
            hovertemplate="%{customdata[0]}<br>Discount %{customdata[1]:.0f}%<br>Profit $%{y:,.0f}<extra></extra>",
        ))
    lv = metrics.discount_levels(df)
    fig.add_trace(go.Scatter(
        x=lv["Discount"] * 100, y=lv["avg_profit"], mode="lines+markers", name="Average profit per line",
        line=dict(color=SUNLIT, width=2.4), marker=dict(size=8, color=SUNLIT, line=dict(color=VOID, width=1.5)),
        hovertemplate="Discount %{x:.0f}%<br>Average profit $%{y:,.1f} per line<extra></extra>",
    ))
    lo_q, hi_q = np.percentile(df["Profit"], [1, 99])
    pad = (hi_q - lo_q) * 0.12
    outside = int(((df["Profit"] < lo_q - pad) | (df["Profit"] > hi_q + pad)).sum())
    note = f" · {outside:,} extreme lines off-screen" if outside else ""
    _style(fig, title, "Gold line = average per discount level" + note, legend=True, height=440)
    fig.update_xaxes(title="Discount (%)", ticksuffix="%")
    fig.update_yaxes(title="Profit per order line ($)", tickformat="$,.0f", range=[lo_q - pad, hi_q + pad])
    fig.add_hline(y=0, line_color="rgba(255,255,255,0.25)", line_width=1)
    return fig


def discount_band_bars(df: pd.DataFrame) -> go.Figure:
    title = "Profit margin by discount band"
    g = metrics.discount_bands(df)
    if g.empty:
        return empty_figure(title)
    colors = [GAIN if v >= 0 else LOSS for v in g["margin"]]
    cd = np.stack([g["lines"], g["revenue"], g["profit"], g["loss_line_share"] * 100], axis=-1)
    fig = go.Figure(go.Bar(
        x=g["Discount Band"].astype(str), y=g["margin"] * 100, marker_color=colors,
        text=[pct(v) for v in g["margin"]], textposition="outside", cliponaxis=False,
        textfont=dict(size=11, color=REGOLITH), customdata=cd,
        hovertemplate="<b>Discount %{x}</b><br>Margin %{y:.1f}%<br>%{customdata[0]:,.0f} lines"
                      "<br>Revenue $%{customdata[1]:,.0f}<br>Profit $%{customdata[2]:,.0f}"
                      "<br>%{customdata[3]:.0f}% of lines lose money<extra></extra>",
    ))
    _style(fig, title, "Profit divided by revenue within each band", height=440)
    fig.update_yaxes(ticksuffix="%", range=[min(0, g["margin"].min() * 100 * 1.2), max(g["margin"].max() * 100 * 1.25, 5)])
    fig.update_xaxes(title="Discount applied")
    fig.add_hline(y=0, line_color="rgba(255,255,255,0.25)", line_width=1)
    return fig


def loss_makers_bar(df: pd.DataFrame, n: int = 10) -> go.Figure:
    title = f"{n} biggest loss-making products"
    lm = metrics.loss_makers(df).head(n)
    if lm.empty:
        return empty_figure(title, "No loss-making products in the current selection")
    lm = lm.sort_values("profit", ascending=False)
    fig = go.Figure(go.Bar(
        y=[_truncate(p, 36) for p in lm["Product Name"]], x=lm["profit"], orientation="h", marker_color=LOSS,
        customdata=np.stack([lm["Product Name"], lm["revenue"], lm["avg_discount"] * 100], axis=-1),
        text=[compact(v) for v in lm["profit"]], textposition="outside", cliponaxis=False,
        textfont=dict(size=11, color=REGOLITH),
        hovertemplate="<b>%{customdata[0]}</b><br>Profit $%{x:,.0f}<br>Revenue $%{customdata[1]:,.0f}"
                      "<br>Average discount %{customdata[2]:.0f}%<extra></extra>",
    ))
    _style(fig, title, "Total profit across all orders of the product", height=max(300, 34 * len(lm) + 110))
    _money_axis(fig, "x")
    fig.update_xaxes(range=[lm["profit"].min() * 1.6, 0])
    return fig


def correlation_figure(df: pd.DataFrame):
    """Seaborn heatmap of the numeric fields, drawn to match the dark theme."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import seaborn as sns
    from matplotlib.colors import LinearSegmentedColormap

    cols = ["Sales", "Quantity", "Discount", "Profit", "Profit Margin"]
    corr = df[cols].corr()
    cmap = LinearSegmentedColormap.from_list("meridian", [LOSS, PANEL, EARTH])
    fig, ax = plt.subplots(figsize=(6.4, 4.4))
    fig.patch.set_facecolor(PANEL)
    ax.set_facecolor(PANEL)
    sns.heatmap(corr, annot=True, fmt=".2f", cmap=cmap, vmin=-1, vmax=1, linewidths=1.5, linecolor=PANEL,
                cbar_kws={"shrink": 0.8}, annot_kws={"color": "#ffffff", "fontsize": 10}, ax=ax)
    ax.tick_params(colors=REGOLITH, labelsize=9)
    ax.set_title("Correlation of numeric fields (Pearson)", color="#ffffff", loc="left", fontsize=11, pad=12)
    ax.collections[0].colorbar.ax.tick_params(colors=DUST, labelsize=8)
    plt.setp(ax.get_xticklabels(), rotation=30, ha="right")
    fig.tight_layout()
    return fig


# --------------------------------------------------------------------------- explorer

def explorer_figure(df: pd.DataFrame, dim: str, measure: str, kind: str, top_n: int, grain: str) -> go.Figure:
    title = f"{measure} by {dim}" if kind != "Trend over time" else f"{measure} over time by {dim}"
    if df.empty:
        return empty_figure(title)
    is_money = measure in ("Revenue", "Profit")
    fmt_val = (lambda v: compact(v)) if is_money else (lambda v: pct(v) if measure == "Profit margin" else f"{v:,.0f}")

    if kind == "Ranking":
        g = metrics.measure_by(df, [dim], measure).sort_values("value", ascending=False).head(top_n)
        g = g.sort_values("value")
        fig = go.Figure(go.Bar(
            y=g[dim].astype(str).map(lambda s: _truncate(s, 40)), x=g["value"], orientation="h",
            marker_color=[GAIN if (measure in ("Profit", "Profit margin") and v >= 0) else
                          LOSS if (measure in ("Profit", "Profit margin") and v < 0) else EARTH for v in g["value"]],
            text=[fmt_val(v) for v in g["value"]], textposition="outside", cliponaxis=False,
            textfont=dict(size=11, color=REGOLITH), hovertemplate="<b>%{y}</b><br>%{text}<extra></extra>",
        ))
        _style(fig, title, f"Top {top_n} by {measure.lower()}", height=max(340, 30 * len(g) + 120))
        if is_money:
            _money_axis(fig, "x")
        elif measure == "Profit margin":
            fig.update_xaxes(tickformat=".0%")
        fig.update_xaxes(range=[min(0, g["value"].min() * 1.3), g["value"].max() * 1.2 if g["value"].max() > 0 else 1])
        return fig

    if kind == "Share":
        if measure == "Profit margin":
            return empty_figure(title, "Share does not apply to a ratio. Pick Ranking or Trend over time.")
        g = metrics.measure_by(df, [dim], measure).sort_values("value", ascending=False)
        g = g[g["value"] > 0]
        if g.empty:
            return empty_figure(title, "No positive values to show as shares")
        head, tail = g.head(top_n), g.iloc[top_n:]
        labels = head[dim].astype(str).map(lambda s: _truncate(s, 24)).tolist()
        values = head["value"].tolist()
        if not tail.empty:
            labels.append("All others")
            values.append(float(tail["value"].sum()))
        palette = [EARTH, SUNLIT, VIOLET, TEAL, AMBER, "#a8cdf2", "#c7b8ff", "#9fe8d8", "#ffd9a8", "#7b8aa6", "#4b5262"]
        fig = go.Figure(go.Pie(labels=labels, values=values, hole=0.6, sort=False,
                               marker=dict(colors=palette[: len(labels)], line=dict(color=VOID, width=3)),
                               textinfo="percent", textfont=dict(size=11, color=VOID),
                               hovertemplate="<b>%{label}</b><br>%{value:,.0f}<br>%{percent}<extra></extra>"))
        _style(fig, title, f"Top {top_n} plus all others", legend=True, height=420)
        fig.update_layout(legend=dict(orientation="v", x=1.0, y=0.5, xanchor="left", yanchor="middle"))
        return fig

    # Trend over time
    top = metrics.measure_by(df, [dim], measure if measure != "Profit margin" else "Revenue")
    names = top.sort_values("value", ascending=False).head(min(top_n, 6))[dim].tolist()
    ts = metrics.time_series(df[df[dim].isin(names)], grain, dim, measure)
    if ts.empty:
        return empty_figure(title)
    xkey = grain
    palette = [EARTH, SUNLIT, VIOLET, TEAL, AMBER, "#a8cdf2"]
    fig = go.Figure()
    for i, name in enumerate(names):
        part = ts[ts[dim] == name].sort_values(xkey)
        fig.add_trace(go.Scatter(
            x=part[xkey], y=part["value"], name=_truncate(str(name), 28), mode="lines+markers",
            line=dict(color=palette[i % len(palette)], width=2.2), marker=dict(size=5),
            hovertemplate=f"<b>{_truncate(str(name), 28)}</b><br>%{{x}}<br>%{{y:,.2f}}<extra></extra>",
        ))
    _style(fig, title, f"Top {len(names)} by {'revenue' if measure == 'Profit margin' else measure.lower()}, grouped by {grain.lower()}",
           legend=True, height=420)
    if is_money:
        _money_axis(fig)
    elif measure == "Profit margin":
        fig.update_yaxes(tickformat=".0%")
    if grain == "Year":
        fig.update_xaxes(dtick=1, tickformat="d")
    else:
        fig.update_xaxes(tickformat="%b %Y")
    fig.update_layout(hovermode="x unified")
    return fig
