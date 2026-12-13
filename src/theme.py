"""Visual identity: CSS, bundled fonts and the small HTML components.

The look follows a night-sky, orbital mood: a near-black ground, a pale
earth-blue accent, a warm "sunlit" highlight, wide display type, monospaced
labels and glass panels. Fonts are bundled in ``assets/fonts`` so the
dashboard looks the same offline.
"""
from __future__ import annotations

import base64
import html
import random
from functools import lru_cache
from pathlib import Path

ASSETS = Path(__file__).resolve().parents[1] / "assets"

EARTH, SUNLIT, GAIN, LOSS, DUST = "#6fb6ff", "#f2e6c9", "#5fd3a5", "#ff7a7a", "#8b909b"


@lru_cache(maxsize=1)
def _font_css() -> str:
    faces = [
        ("Michroma", "Michroma-400.woff2", "400"),
        ("Manrope", "Manrope-Variable.woff2", "200 800"),
        ("IBM Plex Mono", "IBMPlexMono-400.woff2", "400"),
        ("IBM Plex Mono", "IBMPlexMono-500.woff2", "500"),
    ]
    css = []
    for family, file, weight in faces:
        data = base64.b64encode((ASSETS / "fonts" / file).read_bytes()).decode()
        css.append(
            f"@font-face{{font-family:'{family}';font-weight:{weight};font-style:normal;font-display:swap;"
            f"src:url(data:font/woff2;base64,{data}) format('woff2');}}"
        )
    return "\n".join(css)


@lru_cache(maxsize=1)
def _stars() -> str:
    rnd = random.Random(11)
    shadows = []
    for _ in range(90):
        x, y = rnd.uniform(0, 100), rnd.uniform(0, 100)
        a = rnd.choice([0.25, 0.35, 0.5, 0.65])
        blur = rnd.choice([0, 0, 1])
        shadows.append(f"{x:.1f}vw {y:.1f}vh {blur}px rgba(220,234,255,{a})")
    return ",".join(shadows)


@lru_cache(maxsize=1)
def logo_svg() -> str:
    return (ASSETS / "logo.svg").read_text(encoding="utf-8").replace("<svg ", '<svg class="brand-mark" ', 1)


_CSS = """
:root{
  --void:#05070c; --void2:#0b0f18; --regolith:#c9ccd3; --dust:#8b909b; --earth:#6fb6ff; --sunlit:#f2e6c9;
  --gain:#5fd3a5; --loss:#ff7a7a; --glass:rgba(255,255,255,.035); --glass-b:rgba(255,255,255,.09);
  --f-display:'Michroma','Eurostile','Arial Black',sans-serif;
  --f-text:'Manrope',-apple-system,'Segoe UI',sans-serif;
  --f-mono:'IBM Plex Mono',ui-monospace,Menlo,monospace;
  --ease:cubic-bezier(.2,.7,.1,1);
}
html{scroll-behavior:smooth}
html,body,.stApp{color:var(--regolith);font-family:var(--f-text)}
.stApp{
  isolation:isolate;
  background:
    radial-gradient(1100px 560px at 82% -8%,rgba(111,182,255,.11),transparent 62%),
    radial-gradient(800px 460px at 4% 108%,rgba(242,230,201,.05),transparent 60%),
    var(--void)!important;
}
.stApp::before{content:"";position:fixed;top:0;left:0;width:1px;height:1px;z-index:-1;pointer-events:none;
  box-shadow:%%STARS%%;animation:twinkle 7s ease-in-out infinite alternate}
@keyframes twinkle{from{opacity:.55}to{opacity:1}}
@keyframes rise{from{opacity:0;transform:translateY(14px)}to{opacity:1;transform:none}}
@keyframes resolve{from{opacity:0;letter-spacing:.7em;filter:blur(10px)}to{opacity:1;letter-spacing:.2em;filter:blur(0)}}
@keyframes spin{to{transform:rotate(360deg)}}
@keyframes draw{from{stroke-dashoffset:1}to{stroke-dashoffset:0}}
@keyframes fadein{from{opacity:0}to{opacity:1}}

[data-testid="stHeader"]{background:transparent}
[data-testid="stToolbar"],[data-testid="stDecoration"],footer,#MainMenu{display:none!important}
.block-container{max-width:1320px;padding:2rem 2rem 4rem}
[data-testid="stMain"] .block-container{animation:fadein .7s var(--ease)}
h1,h2,h3,h4{font-family:var(--f-display)!important;color:#fff;font-weight:400!important}
a{color:var(--earth)}
::selection{background:rgba(111,182,255,.35);color:#fff}
::-webkit-scrollbar{width:10px;height:10px}::-webkit-scrollbar-thumb{background:rgba(255,255,255,.12);border-radius:6px}

/* ---------- sidebar ---------- */
[data-testid="stSidebar"]{background:linear-gradient(180deg,rgba(11,15,24,.94),rgba(5,7,12,.97));
  border-right:1px solid var(--glass-b);backdrop-filter:blur(18px)}
[data-testid="stSidebar"] [data-testid="stSidebarUserContent"]{padding-top:1.2rem}
.brand{display:flex;align-items:center;gap:12px;margin:2px 0 22px}
.brand .brand-mark{width:34px;height:34px;flex:none}
.brand b{display:block;font:400 .95rem/1 var(--f-display);letter-spacing:.2em;color:#fff}
.brand span{display:block;margin-top:6px;font:500 .6rem/1 var(--f-mono);letter-spacing:.2em;color:var(--dust);text-transform:uppercase}
.side-label{font:500 .62rem/1 var(--f-mono);letter-spacing:.2em;text-transform:uppercase;color:var(--dust);margin:22px 0 10px;
  display:flex;align-items:center;gap:10px}
.side-label::after{content:"";flex:1;height:1px;background:var(--glass-b)}
.side-foot{margin-top:26px;padding-top:16px;border-top:1px solid var(--glass-b);font:400 .66rem/1.7 var(--f-mono);color:var(--dust);letter-spacing:.04em}
.side-foot b{color:var(--regolith);font-weight:500}

[data-testid="stSidebar"] [role="radiogroup"]{gap:3px}
[data-testid="stSidebar"] [role="radiogroup"] label{margin:0;padding:.62rem .85rem;border-radius:8px;border:1px solid transparent;
  cursor:pointer;transition:background .3s var(--ease),border-color .3s var(--ease),transform .3s var(--ease);width:100%}
[data-testid="stSidebar"] label[data-testid="stRadioOption"]::before,[data-testid="stSidebar"] label[data-testid="stRadioOption"]::after,[data-testid="stSidebar"] label[data-testid="stRadioOption"]>div::before{display:none!important;content:none!important}
[data-testid="stSidebar"] label[data-testid="stRadioOption"]>div>div:not([data-testid="stMarkdownContainer"]){display:none!important}
[data-testid="stSidebar"] [role="radiogroup"] label p{font:500 .74rem/1.2 var(--f-mono)!important;letter-spacing:.14em;text-transform:uppercase;color:var(--dust)}
[data-testid="stSidebar"] [role="radiogroup"] label:hover{background:rgba(255,255,255,.05);transform:translateX(3px)}
[data-testid="stSidebar"] [role="radiogroup"] label:hover p{color:var(--regolith)}
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked){background:rgba(111,182,255,.10);border-color:rgba(111,182,255,.38);
  box-shadow:inset 3px 0 0 var(--earth)}
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) p{color:#fff}

[data-testid="stWidgetLabel"] p{font:500 .64rem/1.2 var(--f-mono)!important;letter-spacing:.16em;text-transform:uppercase;color:var(--dust)!important}
[data-baseweb="select"]>div,[data-baseweb="input"],[data-testid="stDateInput"] [data-baseweb="input"]{
  background:rgba(255,255,255,.04)!important;border-color:rgba(255,255,255,.12)!important;border-radius:8px!important;transition:border-color .3s}
[data-baseweb="select"]>div:hover,[data-baseweb="input"]:hover{border-color:rgba(111,182,255,.45)!important}
[data-baseweb="tag"]{background:rgba(111,182,255,.16)!important;color:#dbeaff!important;border-radius:5px!important}
[data-baseweb="popover"] ul{background:#0b0f18!important}
.stButton>button,.stDownloadButton>button{background:transparent;color:var(--regolith);border:1px solid rgba(255,255,255,.2);border-radius:6px;
  font:500 .66rem/1 var(--f-mono);letter-spacing:.16em;text-transform:uppercase;padding:.7rem 1rem;transition:all .3s var(--ease)}
.stButton>button:hover,.stDownloadButton>button:hover{background:var(--earth);color:var(--void);border-color:var(--earth);transform:translateY(-1px)}
[data-testid="stSlider"] [role="slider"]{background:var(--earth)!important}

/* ---------- hero ---------- */
.hero{position:relative;overflow:hidden;border-radius:16px;border:1px solid var(--glass-b);margin:0 0 22px;min-height:300px;
  background:linear-gradient(180deg,rgba(5,7,12,.2),rgba(5,7,12,.75)),radial-gradient(900px 340px at 75% 120%,rgba(111,182,255,.18),transparent 70%),#070a11;
  animation:rise .9s var(--ease) both}
.hero::after{content:"";position:absolute;right:-6%;bottom:-135%;width:78%;aspect-ratio:1;border-radius:50%;pointer-events:none;
  background:radial-gradient(circle at 50% 22%,rgba(111,182,255,.34),rgba(18,44,86,.55) 38%,#050912 62%);
  box-shadow:0 -2px 60px rgba(111,182,255,.38),inset 0 4px 28px rgba(160,210,255,.4)}
.hero-orbits{position:absolute;right:3%;top:-6%;width:46%;max-width:560px;opacity:.9;pointer-events:none}
.hero-orbits .ring{transform-origin:260px 150px;animation:spin 140s linear infinite}
.hero-orbits .ring.b{animation-duration:210s;animation-direction:reverse}
.hero-copy{position:relative;z-index:2;padding:34px 36px 0;max-width:62%}
.eyebrow{font:500 .68rem/1.4 var(--f-mono);letter-spacing:.22em;text-transform:uppercase;color:var(--earth);margin:0 0 14px}
.hero-title{font:400 clamp(1.5rem,3.1vw,2.7rem)/1.18 var(--f-display);color:#fff;margin:0;animation:resolve 1.6s var(--ease) both;letter-spacing:.2em}
.hero-sub{margin:16px 0 0;max-width:46ch;font:400 .95rem/1.7 var(--f-text);color:var(--regolith)}
.hud{position:relative;z-index:2;display:flex;flex-wrap:wrap;gap:10px 34px;padding:26px 36px 28px}
.hud div{font:500 .6rem/1.5 var(--f-mono);letter-spacing:.18em;text-transform:uppercase;color:var(--dust)}
.hud b{display:block;font:500 .82rem/1.5 var(--f-mono);letter-spacing:.08em;color:var(--sunlit);text-transform:none}

.pagehead{display:flex;align-items:flex-end;justify-content:space-between;gap:20px;flex-wrap:wrap;margin:0 0 22px;padding-bottom:18px;
  border-bottom:1px solid var(--glass-b);animation:rise .7s var(--ease) both}
.pagehead h1{font:400 clamp(1.25rem,2.3vw,1.9rem)/1.2 var(--f-display)!important;letter-spacing:.14em;margin:0}
.pagehead p{margin:10px 0 0;max-width:62ch;color:var(--dust);font-size:.92rem;line-height:1.65}
.chip{font:500 .64rem/1 var(--f-mono);letter-spacing:.16em;text-transform:uppercase;color:var(--sunlit);padding:8px 12px;border:1px solid var(--glass-b);
  border-radius:999px;background:var(--glass);white-space:nowrap}

.section{display:flex;align-items:baseline;gap:14px;margin:30px 0 14px}
.section h2{font:400 .95rem/1 var(--f-display)!important;letter-spacing:.18em;margin:0;text-transform:uppercase}
.section span{font:400 .72rem/1 var(--f-mono);color:var(--dust);letter-spacing:.06em}
.note{font-size:.8rem;line-height:1.6;color:var(--dust);margin:2px 2px 10px}

/* ---------- KPI cards ---------- */
.kpi-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px;margin:4px 0 20px}
@media (min-width:1900px){.kpi-grid{grid-template-columns:repeat(6,minmax(0,1fr))}}
@media (max-width:760px){.kpi-grid{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media (max-width:480px){.kpi-grid{grid-template-columns:minmax(0,1fr)}}
.kpi{position:relative;overflow:hidden;padding:16px 18px 12px;border-radius:14px;background:var(--glass);border:1px solid var(--glass-b);
  backdrop-filter:blur(14px);animation:rise .9s var(--ease) both;animation-delay:calc(var(--i)*80ms);
  transition:transform .4s var(--ease),border-color .4s,box-shadow .4s}
.kpi::before{content:"";position:absolute;inset:0 0 auto 0;height:1px;background:linear-gradient(90deg,transparent,rgba(111,182,255,.6),transparent);opacity:.6}
.kpi:hover{transform:translateY(-4px);border-color:rgba(111,182,255,.42);box-shadow:0 26px 60px -30px rgba(111,182,255,.5)}
.kpi .lbl{font:500 .62rem/1.3 var(--f-mono);letter-spacing:.18em;text-transform:uppercase;color:var(--dust)}
.kpi .val{margin-top:12px;font:400 clamp(1.15rem,1.6vw,1.5rem)/1.1 var(--f-display);color:#fff;letter-spacing:.02em;white-space:nowrap}
.kpi .delta{display:inline-flex;align-items:center;gap:6px;margin-top:10px;padding:4px 9px;border-radius:999px;font:500 .64rem/1.3 var(--f-mono);letter-spacing:.04em}
.kpi .delta.up{color:var(--gain);background:rgba(95,211,165,.12)}
.kpi .delta.down{color:var(--loss);background:rgba(255,122,122,.12)}
.kpi .delta.flat{color:var(--dust);background:rgba(255,255,255,.06)}
.pc{font-family:var(--f-text);font-weight:600;font-size:.82em}
.kpi .val .pc{font-family:var(--f-text);font-weight:600;font-size:.78em;margin-left:1px}
.kpi svg.spark{display:block;width:100%;height:36px;margin-top:10px;overflow:visible}
.kpi svg.spark path.line{stroke-dasharray:1;stroke-dashoffset:1;animation:draw 1.8s var(--ease) .4s forwards}

/* ---------- glass panels (st.container(key="panel_*")) ---------- */
[class*="st-key-panel"]{background:var(--glass);border:1px solid var(--glass-b);border-radius:14px;padding:.75rem 1rem .5rem;
  backdrop-filter:blur(14px);box-shadow:0 24px 60px -34px rgba(0,0,0,.9),inset 0 1px 0 rgba(255,255,255,.045);
  transition:border-color .4s var(--ease),box-shadow .4s;animation:rise .8s var(--ease) both}
[class*="st-key-panel"]:hover{border-color:rgba(111,182,255,.28)}

/* ---------- insight cards ---------- */
.insight-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,420px),1fr));gap:16px}
.insight{position:relative;padding:22px 24px 20px;border-radius:14px;background:var(--glass);border:1px solid var(--glass-b);backdrop-filter:blur(14px);
  animation:rise .9s var(--ease) both;animation-delay:calc(var(--i)*70ms);transition:transform .4s var(--ease),border-color .4s}
.insight:hover{transform:translateY(-3px);border-color:rgba(111,182,255,.35)}
.insight .tag{font:500 .62rem/1 var(--f-mono);letter-spacing:.2em;text-transform:uppercase;display:inline-flex;align-items:center;gap:8px}
.insight .tag::before{content:"";width:7px;height:7px;border-radius:50%;background:var(--c)}
.insight.positive{--c:var(--gain)}.insight.warning{--c:var(--loss)}.insight.neutral{--c:var(--earth)}
.insight .tag{color:var(--c)}
.insight h3{font:400 1.02rem/1.35 var(--f-display)!important;letter-spacing:.04em;margin:14px 0 4px}
.insight .big{font:400 1.7rem/1.2 var(--f-display);color:var(--sunlit);margin:6px 0 10px}
.insight p{font-size:.9rem;line-height:1.7;margin:0 0 14px;color:var(--regolith)}
.insight .rec{padding:12px 14px;border-radius:10px;background:rgba(111,182,255,.07);border:1px solid rgba(111,182,255,.16);font-size:.86rem;line-height:1.65;color:#dfe9f7}
.insight .rec b{display:block;font:500 .6rem/1 var(--f-mono);letter-spacing:.2em;text-transform:uppercase;color:var(--earth);margin-bottom:7px}
.teaser-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,300px),1fr));gap:14px}
.teaser{padding:16px 18px;border-radius:12px;background:var(--glass);border:1px solid var(--glass-b);animation:rise .9s var(--ease) both;animation-delay:calc(var(--i)*90ms)}
.teaser .tag{font:500 .6rem/1 var(--f-mono);letter-spacing:.2em;text-transform:uppercase;color:var(--earth)}
.teaser h4{font:400 .85rem/1.4 var(--f-display)!important;letter-spacing:.04em;margin:10px 0 8px}
.teaser p{font-size:.82rem;line-height:1.6;margin:0;color:var(--dust)}

.empty{padding:70px 20px;text-align:center;border:1px dashed var(--glass-b);border-radius:14px;color:var(--dust)}
.empty h3{font-size:1rem!important;letter-spacing:.14em;margin-bottom:10px}
.attrib{font-size:.8rem;line-height:1.7;color:var(--dust);margin-top:34px;padding-top:16px;border-top:1px solid var(--glass-b)}

@media (max-width:900px){.hero-copy{max-width:100%;padding:26px 22px 0}.hud{padding:22px}.hero-orbits{opacity:.35;width:80%}.block-container{padding:1.2rem 1rem 3rem}}
@media (max-width:600px){.hero-title{font-size:1.12rem;letter-spacing:.12em}.hero-sub{font-size:.88rem}}
@media (prefers-reduced-motion:reduce){*,*::before,*::after{animation-duration:.01ms!important;animation-delay:0ms!important;transition-duration:.01ms!important}}
"""


def css() -> str:
    return "<style>" + _font_css() + _CSS.replace("%%STARS%%", _stars()) + "</style>"


# ------------------------------------------------------------------ components

def _esc(text: str) -> str:
    return html.escape(str(text), quote=True)


def _disp(text: str) -> str:
    """Escape text for the display face, drawing % in the body face (Michroma's % glyph is hard to read)."""
    return _esc(text).replace("%", "<span class=pc>%</span>")


def brand() -> str:
    return f'<div class="brand">{logo_svg()}<div><b>MERIDIAN</b><span>Sales intelligence</span></div></div>'


def side_label(text: str) -> str:
    return f'<div class="side-label">{_esc(text)}</div>'


def sparkline(values: list[float], color: str = EARTH, uid: str = "a") -> str:
    vals = [float(v) for v in values]
    if len(vals) < 2:
        return ""
    w, h, pad = 120.0, 36.0, 4.0
    lo, hi = min(vals), max(vals)
    span = (hi - lo) or 1.0
    pts = [(i * w / (len(vals) - 1), h - pad - (v - lo) / span * (h - 2 * pad)) for i, v in enumerate(vals)]
    line = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in pts)
    area = f"{line} L{w:.0f} {h:.0f} L0 {h:.0f} Z"
    ex, ey = pts[-1]
    return (
        f'<svg class="spark" viewBox="0 0 {w:.0f} {h:.0f}" preserveAspectRatio="none" aria-hidden="true">'
        f'<defs><linearGradient id="sg{uid}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{color}" stop-opacity=".30"/>'
        f'<stop offset="1" stop-color="{color}" stop-opacity="0"/></linearGradient></defs>'
        f'<path d="{area}" fill="url(#sg{uid})"/>'
        f'<path class="line" pathLength="1" d="{line}" fill="none" stroke="{color}" stroke-width="1.6" vector-effect="non-scaling-stroke"/>'
        f'<circle cx="{ex:.1f}" cy="{ey:.1f}" r="2.4" fill="{color}" vector-effect="non-scaling-stroke"/></svg>'
    )


def delta_pill(text: str, direction: str) -> str:
    arrow = {"up": "▲", "down": "▼", "flat": "–"}[direction]
    return f'<span class="delta {direction}">{arrow} {_esc(text)}</span>'


def kpi_card(index: int, label: str, value: str, delta_html: str, spark_html: str, title: str = "") -> str:
    return (
        f'<div class="kpi" style="--i:{index}" title="{_esc(title or value)}">'
        f'<div class="lbl">{_esc(label)}</div><div class="val">{_disp(value)}</div>{delta_html}{spark_html}</div>'
    )


def kpi_grid(cards: list[str]) -> str:
    return '<div class="kpi-grid">' + "".join(cards) + "</div>"


_ORBITS = """
<svg class="hero-orbits" viewBox="0 0 520 300" fill="none" aria-hidden="true">
  <g class="ring"><ellipse cx="260" cy="150" rx="236" ry="82" transform="rotate(-14 260 150)" stroke="rgba(111,182,255,.35)" stroke-width="1"/>
    <circle cx="478" cy="108" r="4" fill="#6fb6ff"/></g>
  <g class="ring b"><ellipse cx="260" cy="150" rx="170" ry="52" transform="rotate(8 260 150)" stroke="rgba(242,230,201,.28)" stroke-width="1" stroke-dasharray="2 7"/>
    <circle cx="92" cy="170" r="3" fill="#f2e6c9"/></g>
  <ellipse cx="260" cy="150" rx="110" ry="30" transform="rotate(-30 260 150)" stroke="rgba(255,255,255,.12)" stroke-width="1"/>
</svg>
"""


def hero(eyebrow: str, title: str, subtitle: str, readouts: list[tuple[str, str]]) -> str:
    hud = "".join(f"<div>{_esc(k)}<b>{_esc(v)}</b></div>" for k, v in readouts)
    return (
        f'<section class="hero">{_ORBITS}<div class="hero-copy"><p class="eyebrow">{_esc(eyebrow)}</p>'
        f'<h1 class="hero-title">{_esc(title)}</h1><p class="hero-sub">{_esc(subtitle)}</p></div>'
        f'<div class="hud">{hud}</div></section>'
    )


def page_head(title: str, description: str, chip: str) -> str:
    return (
        f'<div class="pagehead"><div><p class="eyebrow" style="margin-bottom:10px">Meridian · Sales intelligence</p>'
        f"<h1>{_esc(title)}</h1><p>{_esc(description)}</p></div><span class=\"chip\">{_esc(chip)}</span></div>"
    )


def section(title: str, caption: str = "") -> str:
    cap = f"<span>{_esc(caption)}</span>" if caption else ""
    return f'<div class="section"><h2>{_esc(title)}</h2>{cap}</div>'


def insight_card(index: int, tag: str, headline: str, value: str, finding: str, recommendation: str, tone: str) -> str:
    return (
        f'<article class="insight {tone}" style="--i:{index}"><span class="tag">{_esc(tag)}</span>'
        f"<h3>{_disp(headline)}</h3><div class=\"big\">{_disp(value)}</div><p>{_esc(finding)}</p>"
        f'<div class="rec"><b>Recommendation</b>{_esc(recommendation)}</div></article>'
    )


def teaser_card(index: int, tag: str, headline: str, finding: str) -> str:
    return (
        f'<div class="teaser" style="--i:{index}"><span class="tag">{_esc(tag)}</span>'
        f"<h4>{_disp(headline)}</h4><p>{_esc(finding)}</p></div>"
    )


def empty_state(title: str, message: str) -> str:
    return f'<div class="empty"><h3>{_esc(title)}</h3><p>{_esc(message)}</p></div>'
