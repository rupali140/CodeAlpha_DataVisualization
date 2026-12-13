"""Number formatting shared by the dashboard, charts and insight text."""
from __future__ import annotations


def money(value: float, decimals: int = 0) -> str:
    sign = "-" if value < 0 else ""
    return f"{sign}${abs(value):,.{decimals}f}"


def compact(value: float) -> str:
    """$2.30M, $286.4K, $458."""
    sign = "-" if value < 0 else ""
    a = abs(value)
    if a >= 1_000_000:
        return f"{sign}${a / 1_000_000:.2f}M"
    if a >= 1_000:
        return f"{sign}${a / 1_000:.1f}K"
    return f"{sign}${a:,.0f}"


def pct(value: float, decimals: int = 1) -> str:
    return f"{value * 100:.{decimals}f}%"


def signed_pct(value: float, decimals: int = 1) -> str:
    return f"{value * 100:+.{decimals}f}%"


def num(value: float) -> str:
    return f"{value:,.0f}"
