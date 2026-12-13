import json
import time
from datetime import datetime, timezone
from inspect import signature
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
import yfinance as yf
from plotly.subplots import make_subplots

st.set_page_config(page_title="Vola · crypto risk terminal", page_icon="📈", layout="wide")

# ---------- палитра ----------
TEXT, MUTED, ACCENT = "#e7eaf0", "#7d8799", "#4f7cff"
UP, DOWN, WARN, VIOLET = "#16c784", "#ea3943", "#f5a524", "#a78bfa"
GRID = "rgba(125,135,153,0.10)"
TRANSPARENT = "rgba(0,0,0,0)"
FONT = "Geist, system-ui, sans-serif"
RISK_ORDER = ["Низкий", "Средний", "Высокий", "Очень высокий"]
RISK_COLORS = {"Низкий": "#16c784", "Средний": "#e8c15a",
               "Высокий": "#f5a524", "Очень высокий": "#ea3943"}
ASSET_COLORS = ["#4f7cff", "#16c784", "#f5a524", "#ea3943", "#a78bfa",
                "#22d3ee", "#f472b6", "#84cc16", "#fb923c", "#94a3b8"]

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Geist:wght@400;500;600;700&display=swap');
:root {
  --bg:#0a0b0f; --panel:#10131a; --panel2:#161a23; --line:#1f2430; --line2:#2a3140;
  --text:#e7eaf0; --muted:#7d8799; --acc:#4f7cff; --up:#16c784; --down:#ea3943; --warn:#f5a524;
}
.stApp {
  background: radial-gradient(1100px 420px at 12% -8%, rgba(79,124,255,.10), transparent 60%), var(--bg);
  font-family: 'Geist', system-ui, sans-serif; color: var(--text);
}
.block-container { padding-top: 1.1rem; max-width: 1240px; }
header[data-testid="stHeader"] { background: transparent; }
footer, #MainMenu { visibility: hidden; }
h1, h2, h3, h4 { font-family: 'Geist', sans-serif !important; letter-spacing: -0.02em; font-weight: 650; }
h3 { font-size: 1.15rem !important; margin-top: .4rem; }
div[data-testid="stCaptionContainer"], .stCaption { color: var(--muted); }

/* шапка */
.topbar { display:flex; align-items:center; justify-content:space-between; padding: 4px 0 10px; }
.brand { display:flex; align-items:center; gap:10px; font-weight:700; font-size:1.55rem; letter-spacing:-.04em; }
.brand-sub { color:var(--muted); font-size:.82rem; font-weight:500; letter-spacing:0; margin-left:6px; }
.topnote { color:var(--muted); font-size:.85rem; }

/* бегущая лента */
.tape { overflow:hidden; border-top:1px solid var(--line); border-bottom:1px solid var(--line);
  margin: 2px 0 6px; -webkit-mask-image: linear-gradient(90deg, transparent, #000 5%, #000 95%, transparent);
  mask-image: linear-gradient(90deg, transparent, #000 5%, #000 95%, transparent); }
.tape-track { display:inline-flex; white-space:nowrap; animation: tape 70s linear infinite; will-change: transform; padding: 8px 0; }
.tape:hover .tape-track { animation-play-state: paused; }
.tape-half { display:inline-flex; gap:30px; padding-right:30px; }
.tape-item { display:inline-flex; gap:8px; align-items:baseline; font-variant-numeric: tabular-nums; padding: 1px 6px; border-radius:6px; }
.tape-sym { font-weight:600; }
.tape-price { color:#b4bccb; }
@keyframes tape { from { transform: translateX(0); } to { transform: translateX(-50%); } }
.up { color: var(--up); } .down { color: var(--down); }
.flash-up { animation: flashUp 1.3s ease-out; } .flash-down { animation: flashDown 1.3s ease-out; }
@keyframes flashUp { from { background: rgba(22,199,132,.40); } to { background: transparent; } }
@keyframes flashDown { from { background: rgba(234,57,67,.40); } to { background: transparent; } }

/* индикатор «онлайн» */
.status { color: var(--muted); font-size:.85rem; display:flex; align-items:center; margin-bottom:.4rem; }
.live-dot { display:inline-block; width:8px; height:8px; border-radius:50%; background:var(--up);
  margin-right:8px; animation: pulse 1.8s infinite; }
.live-dot.off { background: var(--warn); animation: none; }
@keyframes pulse {
  0% { box-shadow: 0 0 0 0 rgba(22,199,132,.55); } 70% { box-shadow: 0 0 0 8px rgba(22,199,132,0); }
  100% { box-shadow: 0 0 0 0 rgba(22,199,132,0); }
}

/* карточки */
div[data-testid="stMetric"] {
  background: var(--panel); border: 1px solid var(--line); border-radius: 12px; padding: 12px 14px;
  transition: border-color .2s ease, transform .2s ease, box-shadow .2s ease;
}
div[data-testid="stMetric"]:hover { border-color: var(--line2); transform: translateY(-2px); box-shadow: 0 10px 28px rgba(0,0,0,.4); }
div[data-testid="stMetricLabel"] { color: var(--muted); }
div[data-testid="stMetricValue"] { font-weight: 650; font-variant-numeric: tabular-nums; letter-spacing: -0.02em; }
div[data-testid="stPlotlyChart"] {
  background: var(--panel); border: 1px solid var(--line); border-radius: 14px; padding: 6px 6px 0;
  animation: rise .45s cubic-bezier(.2,.7,.2,1);
}
div[data-testid="stDataFrame"] { border: 1px solid var(--line); border-radius: 12px; overflow: hidden; }
[data-testid="stExpander"] { border: 1px solid var(--line); border-radius: 12px; background: var(--panel); }
[data-testid="stExpander"] details[open] > div { animation: rise .3s ease-out; }
div[data-testid="stToast"] { border: 1px solid var(--line2); border-radius: 12px; background: var(--panel2); }

/* вкладки */
button[data-baseweb="tab"] { font-size:1rem; font-weight:600; color: var(--muted); transition: color .2s ease; }
button[data-baseweb="tab"]:hover { color: #fff; }
button[data-baseweb="tab"][aria-selected="true"] { color: #fff; }
div[data-baseweb="tab-highlight"] { transition: all .3s cubic-bezier(.3,.7,.2,1); }
div[data-baseweb="tab-panel"] { animation: panelIn .38s cubic-bezier(.2,.7,.2,1); }
@keyframes panelIn { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: none; } }
@keyframes rise { from { opacity: 0; transform: translateY(8px); } to { opacity: 1; transform: none; } }

/* поля ввода */
div[data-baseweb="select"] > div, div[data-baseweb="input"] > div, div[data-testid="stNumberInputContainer"] {
  border-radius: 10px; border-color: var(--line2); background-color: var(--panel);
  transition: border-color .15s ease, box-shadow .15s ease;
}
div[data-baseweb="select"] > div:hover, div[data-baseweb="input"] > div:hover { border-color: #43506a; }
div[data-baseweb="select"] > div:focus-within, div[data-baseweb="input"] > div:focus-within {
  border-color: var(--acc); box-shadow: 0 0 0 3px rgba(79,124,255,.18);
}
div[data-baseweb="popover"] { animation: pop .16s ease-out; transform-origin: top center; }
@keyframes pop { from { opacity: 0; transform: scale(.97) translateY(-4px); } to { opacity: 1; transform: none; } }

/* плашки и сегменты */
button[data-testid^="stBaseButton-pills"], button[data-testid^="stBaseButton-segmented_control"] {
  border-radius: 999px; border: 1px solid var(--line2); background: var(--panel);
  transition: transform .12s ease, background-color .18s ease, border-color .18s ease, box-shadow .18s ease;
}
button[data-testid^="stBaseButton-pills"]:hover, button[data-testid^="stBaseButton-segmented_control"]:hover {
  border-color: var(--acc); transform: translateY(-1px);
}
button[data-testid="stBaseButton-pillsActive"], button[data-testid="stBaseButton-segmented_controlActive"] {
  background: rgba(79,124,255,.20); border-color: var(--acc); color:#fff; box-shadow: 0 0 14px rgba(79,124,255,.25);
}

/* кнопки: подъём, нажатие, волна */
button { transition: transform .14s cubic-bezier(.3,.7,.4,1), background-color .18s ease, border-color .18s ease, box-shadow .18s ease; }
button:active { transform: scale(.95); }
button[data-baseweb="tab"]:active { transform: scale(.98); }
.stButton > button, .stDownloadButton > button {
  background: var(--panel); color: var(--text); border: 1px solid var(--line2); border-radius: 10px;
  background-position: center;
}
.stButton > button:hover, .stDownloadButton > button:hover {
  border-color: var(--acc); color:#fff; transform: translateY(-1px); box-shadow: 0 6px 18px rgba(79,124,255,.18);
  background: rgba(79,124,255,.10) radial-gradient(circle, transparent 1%, rgba(79,124,255,.10) 1%) center/15000%;
}
.stButton > button:active, .stDownloadButton > button:active {
  background-color: rgba(79,124,255,.38); background-size: 100%; transform: scale(.95);
  box-shadow: 0 0 0 4px rgba(79,124,255,.18); transition: background 0s, transform .12s;
}
.st-key-cv_swap button { transition: transform .3s cubic-bezier(.3,.7,.4,1); }
.st-key-cv_swap button:active { transform: rotate(180deg) scale(.92); }
.st-key-star button:active { transform: scale(.9) rotate(-8deg); }

/* строки монет */
[class*="st-key-mv_"] button, [class*="st-key-wl_"] button {
  width: 100%; justify-content: flex-start; text-align: left; padding: .55rem .85rem; border-radius: 12px;
}
[class*="st-key-mv_"] button:hover, [class*="st-key-wl_"] button:hover { transform: translateX(4px); }
[class*="st-key-mv_"] button:active, [class*="st-key-wl_"] button:active { transform: translateX(4px) scale(.98); }

/* значки */
.badge { display:inline-block; padding:4px 14px; border-radius:999px; font-weight:600; font-size:1rem; margin-bottom:.5rem;
  animation: rise .35s ease-out; }
.badge.vh { animation: rise .35s ease-out, glow 2.4s ease-in-out infinite; }
@keyframes glow { 0%,100% { box-shadow: 0 0 0 rgba(234,57,67,0); } 50% { box-shadow: 0 0 16px rgba(234,57,67,.45); } }
.conv-line { color: var(--muted); font-size: 1.05rem; margin-top: .5rem; }
.conv-big { font-weight: 700; font-size: clamp(2rem, 5vw, 3.1rem); line-height: 1.1; letter-spacing:-.03em;
  font-variant-numeric: tabular-nums; animation: rise .35s ease-out; }
.sub { color: var(--muted); max-width: 70ch; line-height: 1.5; margin-bottom: .6rem; }

@media (prefers-reduced-motion: reduce) { * { animation: none !important; transition: none !important; } }
</style>
""", unsafe_allow_html=True)

PLOT_CONFIG = {
    "displaylogo": False, "scrollZoom": True,
    "modeBarButtonsToAdd": ["drawline", "drawopenpath", "drawrect", "drawcircle", "eraseshape"],
    "toImageButtonOptions": {"format": "png", "filename": "crypto_chart", "scale": 2},
}
PLAIN_CONFIG = {"displayModeBar": False}
BTN_KW = {"width": "stretch"} if "width" in signature(st.button).parameters else {"use_container_width": True}

BASE = Path(__file__).parent


@st.cache_data
def load_data():
    d = pd.read_csv(BASE / "crypto_data.csv", index_col=0)
    h = pd.read_csv(BASE / "vol_history.csv", index_col=0, parse_dates=True)
    o = pd.read_csv(BASE / "ohlc.csv", parse_dates=["Date"])
    with open(BASE / "model.json", encoding="utf-8") as f:
        m = json.load(f)
    return d, h, o, m


df, hist, ohlc_saved, M = load_data()
df = df.sort_values("market_cap", ascending=False)
df["symbol_up"] = df.index.str.replace("-USD", "", regex=False)
SYM2T = {s: t for t, s in df["symbol_up"].items()}

FIATS = {"USD": "Доллар США", "EUR": "Евро", "GBP": "Фунт стерлингов",
         "RUB": "Российский рубль", "UAH": "Гривна", "PLN": "Злотый",
         "CZK": "Чешская крона", "TRY": "Турецкая лира", "KZT": "Тенге",
         "CNY": "Юань", "JPY": "Иена", "CHF": "Швейцарский франк",
         "CAD": "Канадский доллар", "AUD": "Австралийский доллар"}


# ---------- вспомогательные функции ----------
def label(t):
    return f"{df.loc[t, 'name']} · {df.loc[t, 'symbol_up']}"


def code(a):
    return a if a in FIATS else df.loc[a, "symbol_up"]


def asset_label(a):
    return f"{a} · {FIATS[a]}" if a in FIATS else label(a)


def fmt_price(p):
    if p >= 1:
        return f"{p:,.2f}"
    if p >= 0.01:
        return f"{p:.4f}"
    return f"{p:.8f}"


def fmt_amount(x):
    ax = abs(x)
    if ax >= 1000:
        s = f"{x:,.2f}".replace(",", " ")
    elif ax >= 1:
        s = f"{x:.4f}".rstrip("0").rstrip(".")
    elif ax >= 0.0001:
        s = f"{x:.6f}".rstrip("0").rstrip(".")
    else:
        s = f"{x:.10f}".rstrip("0").rstrip(".")
    return s or "0"


def fmt_money(x):
    return f"{x:,.0f}".replace(",", " ")


def fmt_p(p):
    return "p < 0,001" if p < 0.001 else f"p = {p:.3f}".replace(".", ",")


def style(fig, height=400, title=None):
    fig.update_layout(
        template="plotly_dark", height=height, title=title,
        paper_bgcolor=TRANSPARENT, plot_bgcolor=TRANSPARENT,
        font=dict(family=FONT, color=TEXT),
        transition=dict(duration=350, easing="cubic-in-out"),
        margin=dict(l=10, r=10, t=44 if title else 10, b=10))
    fig.update_xaxes(gridcolor=GRID, zeroline=False)
    fig.update_yaxes(gridcolor=GRID, zeroline=False)
    return fig


def show(fig, key=None, config=None):
    st.plotly_chart(fig, theme=None, key=key, config=config or PLAIN_CONFIG)


def seg(label_, options, key, default=None, fmt=None):
    default = options[0] if default is None else default
    if hasattr(st, "segmented_control"):
        v = st.segmented_control(label_, options, default=default, key=key,
                                 format_func=fmt or str)
        return default if v is None else v
    return st.radio(label_, options, index=options.index(default), key=key,
                    horizontal=True, format_func=fmt or str)


def chips(label_, options, key, default):
    if hasattr(st, "pills"):
        v = st.pills(label_, options, selection_mode="multi", default=default, key=key)
        return list(v or [])
    return st.multiselect(label_, options, default=default, key=key)


# ---------- данные ----------
@st.cache_data(ttl=60, show_spinner=False)
def fetch(ticker, period, interval):
    try:
        d = yf.download(ticker, period=period, interval=interval,
                        auto_adjust=True, progress=False)
    except Exception:
        return None
    if d is None or d.empty:
        return None
    if isinstance(d.columns, pd.MultiIndex):
        d.columns = d.columns.get_level_values(0)
    d = d[["Open", "High", "Low", "Close", "Volume"]].dropna().reset_index()
    d = d.rename(columns={d.columns[0]: "Date"})
    return d


@st.cache_data(ttl=60, show_spinner=False)
def fetch_close(tickers, period="5d"):
    try:
        d = yf.download(list(tickers), period=period, interval="1d",
                        auto_adjust=True, progress=False)
    except Exception:
        return None
    if d is None or d.empty:
        return None
    c = d["Close"]
    if isinstance(c, pd.Series):
        c = c.to_frame(name=tickers[0])
    c = c.dropna(how="all")
    return c if len(c) else None


def get_close(tickers):
    c = fetch_close(tuple(tickers))
    if c is not None and len(c) >= 2:
        return c, True
    piv = (ohlc_saved[ohlc_saved["Ticker"].isin(tickers)]
           .pivot(index="Date", columns="Ticker", values="Close").tail(5))
    return piv, False


def get_all_close():
    return get_close(list(df.index))


@st.cache_data(ttl=60, show_spinner=False)
def fetch_fx():
    codes = [c for c in FIATS if c != "USD"]
    tickers = [f"USD{c}=X" for c in codes]
    try:
        d = yf.download(tickers, period="5d", interval="1d",
                        auto_adjust=True, progress=False)
    except Exception:
        return {}
    if d is None or d.empty:
        return {}
    c = d["Close"]
    if isinstance(c, pd.Series):
        c = c.to_frame(name=tickers[0])
    rates = {"USD": 1.0}
    for cur in codes:
        t = f"USD{cur}=X"
        if t in c.columns:
            s = c[t].dropna()
            if len(s):
                rates[cur] = float(s.iloc[-1])
    return rates


def load_daily(ticker, period="5y"):
    d = fetch(ticker, period, "1d")
    if d is not None and len(d) > 60:
        return d.reset_index(drop=True), True
    s = (ohlc_saved[ohlc_saved["Ticker"] == ticker]
         .drop(columns="Ticker").reset_index(drop=True))
    return s, False


def log_ret(d):
    s = d.set_index(pd.DatetimeIndex(d["Date"]).tz_localize(None).normalize())["Close"]
    return np.log(s / s.shift(1)).dropna()


@st.cache_data
def window_stats():
    piv = ohlc_saved.pivot(index="Date", columns="Ticker", values="Close")
    lr = np.log(piv / piv.shift(1))
    out = pd.DataFrame({"ret": piv.iloc[-1] / piv.bfill().iloc[0] - 1,
                        "vol": lr.std() * np.sqrt(365)})
    return out.dropna(), int(ohlc_saved["Date"].nunique())


@st.cache_data
def saved_pivot():
    return ohlc_saved.pivot(index="Date", columns="Ticker", values="Close")


@st.cache_data
def spark_data():
    piv = saved_pivot().tail(30)
    out = {}
    for t in piv.columns:
        s = piv[t].dropna()
        if len(s) > 5:
            lo, hi = float(s.min()), float(s.max())
            out[t] = ((s - lo) / (hi - lo + 1e-12)).round(4).tolist()
    ch7 = (piv.iloc[-1] / piv.iloc[-8] - 1) if len(piv) > 8 else pd.Series(dtype=float)
    return out, ch7


# ---------- избранное, выбор монеты, ссылки ----------
def qp_get(k):
    try:
        return str(st.query_params.get(k, ""))
    except Exception:
        return ""


def qp_set(k, v):
    try:
        st.query_params[k] = v
    except Exception:
        pass


if "watch" not in st.session_state:
    w0 = [SYM2T[s] for s in qp_get("w").split(",") if s in SYM2T]
    st.session_state["watch"] = w0 or [t for t in ("BTC-USD", "ETH-USD", "SOL-USD") if t in df.index]
if "coin_request" in st.session_state:
    req = st.session_state.pop("coin_request")
    if req in df.index:
        st.session_state["coin"] = req
if "coin" not in st.session_state:
    st.session_state["coin"] = SYM2T.get(qp_get("c"), df.index[0])


def set_coin(t):
    st.session_state["coin"] = t
    st.session_state["quick"] = None
    st.toast(f"Открыта монета: {df.loc[t, 'name']}. Смотри вкладки «Монета», «Графики», «Риск».", icon="📈")


def on_quick():
    v = st.session_state.get("quick")
    if v in df.index:
        st.session_state["coin"] = v


def on_coin_change():
    st.session_state["quick"] = None


def toggle_watch(t):
    w = list(st.session_state["watch"])
    if t in w:
        w.remove(t)
        st.toast(f"{df.loc[t, 'symbol_up']} убрана из избранного", icon="🗑️")
    else:
        w.append(t)
        st.toast(f"{df.loc[t, 'symbol_up']} добавлена в избранное", icon="⭐")
    st.session_state["watch"] = w
    st.session_state["quick"] = None
    qp_set("w", ",".join(df.loc[x, "symbol_up"] for x in w))


# ---------- график-студия ----------
TF = {
    "1 час": ("1h", {"7 дней": "7d", "1 месяц": "1mo", "3 месяца": "3mo"}),
    "1 день": ("1d", {"1 месяц": "1mo", "3 месяца": "3mo", "6 месяцев": "6mo",
                      "1 год": "1y", "2 года": "2y", "5 лет": "5y"}),
    "1 неделя": ("1wk", {"2 года": "2y", "5 лет": "5y", "Всё время": "max"}),
}
PPY = {"1h": 24 * 365, "1d": 365, "1wk": 52}
OVERLAYS = ["SMA 20", "SMA 50", "EMA 20", "Боллинджер", "Фибоначчи"]
PANELS = ["Объём", "RSI", "MACD", "ATR", "Волатильность", "Парк. волатильность"]


def vol_estimators(d, w, ppy):
    c, o, h, l = d["Close"], d["Open"], d["High"], d["Low"]
    ln2 = np.log(2)
    cc = np.log(c / c.shift(1)).rolling(w).std() * np.sqrt(ppy)
    hl = np.log(h / l)
    park = np.sqrt((hl ** 2).rolling(w).mean() / (4 * ln2)) * np.sqrt(ppy)
    gk_term = 0.5 * hl ** 2 - (2 * ln2 - 1) * np.log(c / o) ** 2
    gk = np.sqrt(gk_term.rolling(w).mean().clip(lower=0)) * np.sqrt(ppy)
    return cc, park, gk


def atr_pct_series(d):
    prev = d["Close"].shift(1)
    tr = pd.concat([d["High"] - d["Low"], (d["High"] - prev).abs(),
                    (d["Low"] - prev).abs()], axis=1).max(axis=1)
    return tr.ewm(alpha=1 / 14, adjust=False).mean() / d["Close"] * 100


def build_chart(d, ctype, inds, log_y=False, slider=False, ppy=365, height=None):
    d = d.reset_index(drop=True)
    x, c = d["Date"], d["Close"]
    has_vol = "Volume" in d.columns and d["Volume"].sum() > 0
    extras = [i for i in PANELS if i in inds and (i != "Объём" or has_vol)]
    rows = 1 + len(extras)
    height = height or (500 + 100 * len(extras))
    heights = [0.58] + [0.42 / len(extras)] * len(extras) if extras else [1.0]
    fig = make_subplots(rows=rows, cols=1, shared_xaxes=True,
                        row_heights=heights, vertical_spacing=0.025)

    if ctype == "Свечи":
        fig.add_trace(go.Candlestick(
            x=x, open=d["Open"], high=d["High"], low=d["Low"], close=c,
            increasing_line_color=UP, increasing_fillcolor=UP,
            decreasing_line_color=DOWN, decreasing_fillcolor=DOWN,
            name="Цена"), row=1, col=1)
    elif ctype == "OHLC-бары":
        fig.add_trace(go.Ohlc(
            x=x, open=d["Open"], high=d["High"], low=d["Low"], close=c,
            increasing_line_color=UP, decreasing_line_color=DOWN,
            name="Цена"), row=1, col=1)
    elif ctype == "Линия":
        fig.add_trace(go.Scatter(x=x, y=c, mode="lines", name="Цена",
                                 line=dict(color=ACCENT, width=2)), row=1, col=1)
    else:
        fig.add_trace(go.Scatter(x=x, y=c, mode="lines", name="Цена",
                                 line=dict(color=ACCENT, width=2), fill="tozeroy",
                                 fillcolor="rgba(79,124,255,0.14)"), row=1, col=1)
        if not log_y:
            lo, hi = float(c.min()), float(c.max())
            pad = (hi - lo) * 0.08 or hi * 0.02
            fig.update_yaxes(range=[lo - pad, hi + pad], row=1, col=1)

    def line(y, name, color, width=1.4):
        fig.add_trace(go.Scatter(x=x, y=y, mode="lines", name=name,
                                 line=dict(color=color, width=width)), row=1, col=1)

    if "SMA 20" in inds:
        line(c.rolling(20).mean(), "SMA 20", "#7aa2ff")
    if "SMA 50" in inds:
        line(c.rolling(50).mean(), "SMA 50", VIOLET)
    if "EMA 20" in inds:
        line(c.ewm(span=20, adjust=False).mean(), "EMA 20", WARN)
    if "Боллинджер" in inds:
        mid, sd = c.rolling(20).mean(), c.rolling(20).std()
        fig.add_trace(go.Scatter(x=x, y=mid - 2 * sd, mode="lines", showlegend=False,
                                 line=dict(color="#7a8ea0", width=1)), row=1, col=1)
        fig.add_trace(go.Scatter(x=x, y=mid + 2 * sd, mode="lines", name="Боллинджер",
                                 line=dict(color="#7a8ea0", width=1), fill="tonexty",
                                 fillcolor="rgba(122,142,160,0.12)"), row=1, col=1)
    if "Фибоначчи" in inds:
        hi, lo = float(d["High"].max()), float(d["Low"].min())
        for lvl in (0, 0.236, 0.382, 0.5, 0.618, 0.786, 1):
            fig.add_hline(y=hi - (hi - lo) * lvl,
                          line=dict(color="rgba(245,165,36,0.45)", width=1, dash="dot"),
                          annotation_text=f"{lvl:.1%}", annotation_position="right",
                          annotation_font=dict(size=10, color=WARN), row=1, col=1)

    for i, name in enumerate(extras, start=2):
        if name == "Объём":
            cols = np.where(c >= d["Open"], UP, DOWN).tolist()
            fig.add_trace(go.Bar(x=x, y=d["Volume"], marker_color=cols, opacity=0.55,
                                 name="Объём"), row=i, col=1)
        elif name == "RSI":
            delta = c.diff()
            gain = delta.clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean()
            loss = (-delta.clip(upper=0)).ewm(alpha=1 / 14, adjust=False).mean()
            rsi = 100 - 100 / (1 + gain / loss.replace(0, np.nan))
            fig.add_trace(go.Scatter(x=x, y=rsi, mode="lines", name="RSI (14)",
                                     line=dict(color=VIOLET, width=1.5)), row=i, col=1)
            fig.add_hline(y=70, line_dash="dot", line_color=DOWN, row=i, col=1)
            fig.add_hline(y=30, line_dash="dot", line_color=UP, row=i, col=1)
            fig.update_yaxes(range=[0, 100], row=i, col=1)
        elif name == "MACD":
            macd = c.ewm(span=12, adjust=False).mean() - c.ewm(span=26, adjust=False).mean()
            sig = macd.ewm(span=9, adjust=False).mean()
            hh = macd - sig
            fig.add_trace(go.Bar(x=x, y=hh, marker_color=np.where(hh >= 0, UP, DOWN).tolist(),
                                 opacity=0.5, name="MACD гистограмма"), row=i, col=1)
            fig.add_trace(go.Scatter(x=x, y=macd, mode="lines", name="MACD",
                                     line=dict(color="#7aa2ff", width=1.4)), row=i, col=1)
            fig.add_trace(go.Scatter(x=x, y=sig, mode="lines", name="Сигнал",
                                     line=dict(color=WARN, width=1.4)), row=i, col=1)
        elif name == "ATR":
            fig.add_trace(go.Scatter(x=x, y=atr_pct_series(d), mode="lines",
                                     name="ATR (14), % цены",
                                     line=dict(color=WARN, width=1.5)), row=i, col=1)
        elif name == "Волатильность":
            cc, _, _ = vol_estimators(d, 30, ppy)
            fig.add_trace(go.Scatter(x=x, y=cc * 100, mode="lines",
                                     name="Волатильность, % (30 свечей)",
                                     line=dict(color="#7aa2ff", width=1.5)), row=i, col=1)
        else:
            _, park, _ = vol_estimators(d, 30, ppy)
            fig.add_trace(go.Scatter(x=x, y=park * 100, mode="lines",
                                     name="Парк. волатильность, %",
                                     line=dict(color=VIOLET, width=1.5)), row=i, col=1)

    style(fig, height)
    fig.update_layout(hovermode="x unified", dragmode="pan",
                      legend=dict(orientation="h", y=1.03, x=0),
                      newshape=dict(line_color=WARN))
    fig.update_xaxes(rangeslider_visible=False, showspikes=True, spikemode="across",
                     spikesnap="cursor", spikethickness=1, spikecolor="#5b7285")
    if slider:
        fig.update_xaxes(rangeslider_visible=True, rangeslider_thickness=0.06,
                         row=rows, col=1)
    if log_y:
        fig.update_yaxes(type="log", row=1, col=1)
    return fig


def chart_stats(d, ppy):
    c = d["Close"]
    ret = c.iloc[-1] / c.iloc[0] - 1
    dd = (c / c.cummax() - 1).min()
    lr = np.log(c / c.shift(1)).dropna()
    vol = lr.std() * np.sqrt(ppy) if len(lr) > 2 else np.nan
    return ret, d["High"].max(), d["Low"].min(), dd, vol


def studio(coin, auto):
    @st.fragment(run_every="60s" if auto else None)
    def body():
        c1, c2 = st.columns([1.2, 1])
        with c1:
            ctype = seg("Тип графика", ["Свечи", "OHLC-бары", "Линия", "Область"], "st_type")
        with c2:
            tf = seg("Интервал свечи", list(TF), "st_tf", default="1 день")
        interval, periods = TF[tf]
        plabels = list(periods)
        per = seg("Период", plabels, f"st_per_{tf}", default=plabels[min(2, len(plabels) - 1)])

        with st.expander("Индикаторы и настройки", expanded=True):
            ov = chips("На графике цены", OVERLAYS, "st_ov", ["SMA 20"])
            pn = chips("Отдельные панели", PANELS, "st_pn", ["Объём"])
            o1, o2 = st.columns(2)
            log_y = o1.toggle("Логарифмическая шкала", key="st_log")
            slider = o2.toggle("Ползунок диапазона", key="st_slider")

        d = fetch(coin, periods[per], interval)
        note = None
        if d is None:
            if interval == "1d":
                d = (ohlc_saved[ohlc_saved["Ticker"] == coin]
                     .drop(columns="Ticker").reset_index(drop=True))
                note = f"Живые данные недоступны, показаны сохранённые на {M['built']}."
            else:
                st.warning("Данные для этого интервала сейчас недоступны. "
                           "Выбери интервал «1 день» или попробуй через минуту.")
                return
        if len(d) < 5:
            st.warning("Для этой монеты слишком мало данных за выбранный период.")
            return

        fig = build_chart(d, ctype, ov + pn, log_y, slider, PPY[interval])
        show(fig, key="studio_chart", config=PLOT_CONFIG)
        st.caption("Колёсико мыши меняет масштаб, перетаскивание сдвигает график. "
                   "Линии, фигуры и сохранение в PNG находятся на панели над графиком. "
                   "Индикаторы считаются по показанным данным, поэтому длинные средние "
                   "начинаются не сразу.")
        if note:
            st.caption(note)
        elif auto:
            now = datetime.now(timezone.utc).strftime("%H:%M:%S")
            st.caption(f"Автообновление раз в минуту, запрос в {now} UTC.")

        ret, hi, lo, dd, vol = chart_stats(d, PPY[interval])
        m1, m2, m3, m4, m5 = st.columns(5)
        m1.metric("Изменение за период", f"{ret:+.1%}")
        m2.metric("Максимум", "$" + fmt_price(hi))
        m3.metric("Минимум", "$" + fmt_price(lo))
        m4.metric("Макс. просадка", f"{dd:.1%}")
        m5.metric("Волатильность (год)", "н/д" if np.isnan(vol) else f"{vol:.0%}")
        st.download_button("Скачать данные графика (CSV)",
                           d.to_csv(index=False).encode("utf-8-sig"),
                           f"{coin}_{interval}_{periods[per]}.csv", "text/csv",
                           key="st_download")

    body()


# ---------- инструменты анализа риска ----------
def tool_cone(lr):
    wins = [w for w in (7, 14, 30, 60, 90, 180, 365) if len(lr) > w * 2]
    if not wins:
        st.info("Для конуса волатильности данных пока мало.")
        return
    rows = []
    for w in wins:
        rv = (lr.rolling(w).std() * np.sqrt(365) * 100).dropna()
        rows.append(dict(w=w, mn=rv.min(), q25=rv.quantile(0.25), med=rv.median(),
                         q75=rv.quantile(0.75), mx=rv.max(), now=rv.iloc[-1],
                         pct=(rv <= rv.iloc[-1]).mean()))
    cone = pd.DataFrame(rows)
    lab = [f"{w} дн." for w in cone["w"]]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=lab, y=cone["mx"], mode="lines", line=dict(width=0),
                             showlegend=False, hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=lab, y=cone["mn"], mode="lines", line=dict(width=0),
                             fill="tonexty", fillcolor="rgba(125,135,153,0.12)",
                             name="Мин–макс"))
    fig.add_trace(go.Scatter(x=lab, y=cone["q75"], mode="lines", line=dict(width=0),
                             showlegend=False, hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=lab, y=cone["q25"], mode="lines", line=dict(width=0),
                             fill="tonexty", fillcolor="rgba(125,135,153,0.26)",
                             name="25–75% дней"))
    fig.add_trace(go.Scatter(x=lab, y=cone["med"], mode="lines",
                             line=dict(color=MUTED, dash="dash", width=1.5), name="Медиана"))
    fig.add_trace(go.Scatter(x=lab, y=cone["now"], mode="lines+markers",
                             line=dict(color=ACCENT, width=2.5),
                             marker=dict(size=8), name="Сейчас"))
    style(fig, 380)
    fig.update_layout(yaxis_title="Годовая волатильность, %", xaxis_title="Окно расчёта",
                      legend=dict(orientation="h", y=1.1))
    show(fig, key="cone")
    sel = cone.loc[(cone["w"] - 30).abs().idxmin()]
    m1, m2, m3 = st.columns(3)
    m1.metric(f"Сейчас ({int(sel['w'])} дн.)", f"{sel['now']:.0f}%")
    m2.metric("Обычно (медиана)", f"{sel['med']:.0f}%")
    m3.metric("Выше, чем в … % периодов", f"{sel['pct']:.0%}")
    st.caption("Конус показывает, где текущая волатильность находится относительно "
               "собственной истории монеты при окнах разной длины. Если линия «Сейчас» "
               "у верхней границы, монета сейчас необычно неспокойна для себя.")


def tool_dist(lr):
    r = lr * 100
    mu, sd = float(r.mean()), float(r.std())
    q05 = float(r.quantile(0.05))
    xs = np.linspace(float(r.min()), float(r.max()), 200)
    pdf = np.exp(-0.5 * ((xs - mu) / sd) ** 2) / (sd * np.sqrt(2 * np.pi))
    fig = go.Figure()
    fig.add_trace(go.Histogram(x=r, nbinsx=60, histnorm="probability density",
                               marker_color=ACCENT, opacity=0.65, name="Факт"))
    fig.add_trace(go.Scatter(x=xs, y=pdf, mode="lines", line=dict(color=WARN, width=2),
                             name="Нормальное распределение"))
    fig.add_vline(x=q05, line_dash="dot", line_color=DOWN,
                  annotation_text="VaR 95%", annotation_font_color=DOWN)
    style(fig, 360)
    fig.update_layout(xaxis_title="Доходность за день, %", yaxis_title="Плотность",
                      legend=dict(orientation="h", y=1.1), bargap=0.05)
    show(fig, key="dist")
    a1, a2, a3, a4 = st.columns(4)
    a1.metric("Средний день", f"{mu:+.2f}%")
    a2.metric("Разброс дня (σ)", f"{sd:.2f}%")
    a3.metric("Худший день", f"{r.min():.1f}%")
    a4.metric("Лучший день", f"{r.max():+.1f}%")
    b1, b2, b3, b4 = st.columns(4)
    b1.metric("Дней с движением больше 5%", f"{(r.abs() > 5).mean():.0%}")
    b2.metric("VaR 95% за день", f"{-q05:.1f}%")
    b3.metric("Средняя потеря в худших 5%", f"{-r[r <= q05].mean():.1f}%")
    b4.metric("Эксцесс (хвосты)", f"{r.kurt():+.1f}")
    st.caption("Эксцесс больше нуля означает «тяжёлые хвосты»: экстремальные дни "
               "случаются чаще, чем предсказывает нормальное распределение. "
               "VaR 95%: в 95% прошлых дней потеря была не больше этого значения.")


def tool_drawdown(d):
    c = d["Close"]
    dd = c / c.cummax() - 1
    fig = go.Figure(go.Scatter(x=d["Date"], y=dd * 100, mode="lines", fill="tozeroy",
                               line=dict(color=DOWN, width=1.5),
                               fillcolor="rgba(234,57,67,0.20)",
                               hovertemplate="%{x|%d.%m.%Y}<br>%{y:.1f}%<extra></extra>"))
    style(fig, 330)
    fig.update_layout(yaxis_title="Просадка от максимума, %")
    show(fig, key="drawdown")
    under = dd < 0
    runs = under.groupby((~under).cumsum()).sum()
    peak_pos = int(np.flatnonzero((c == c.cummax()).to_numpy())[-1])
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Макс. просадка", f"{dd.min():.0%}")
    m2.metric("Сейчас от максимума", f"{dd.iloc[-1]:.0%}")
    m3.metric("Самая долгая просадка", f"{int(runs.max())} дн.")
    m4.metric("Дней с последнего максимума", f"{len(c) - 1 - peak_pos}")
    st.caption("Просадка показывает, насколько цена была ниже своего предыдущего "
               "максимума. Глубина и длительность просадок это самый наглядный "
               "способ почувствовать риск.")


def tool_beta(coin, lr):
    if coin == "BTC-USD":
        st.info("BTC сам задаёт движение рынка, поэтому для него бета не считается. "
                "Выбери другую монету.")
        return
    b, _ = load_daily("BTC-USD")
    br = log_ret(b)
    m = pd.concat([lr.rename("a"), br.rename("b")], axis=1, join="inner").dropna()
    if len(m) < 60:
        st.info("Данных для расчёта связи с BTC пока мало.")
        return
    beta = m["a"].cov(m["b"]) / m["b"].var()
    corr = m["a"].corr(m["b"])
    idio = m["a"].std() * np.sqrt(365) * np.sqrt(max(0.0, 1 - corr ** 2))
    win = 60 if len(m) > 120 else max(20, len(m) // 4)
    rc = m["a"].rolling(win).corr(m["b"])
    rb = m["a"].rolling(win).cov(m["b"]) / m["b"].rolling(win).var()
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(go.Scatter(x=rc.index, y=rc, mode="lines", name="Корреляция",
                             line=dict(color=ACCENT, width=2)), secondary_y=False)
    fig.add_trace(go.Scatter(x=rb.index, y=rb, mode="lines", name="Бета",
                             line=dict(color=WARN, width=1.5)), secondary_y=True)
    style(fig, 340)
    fig.update_yaxes(title_text="Корреляция", range=[-1, 1], secondary_y=False)
    fig.update_yaxes(title_text="Бета", secondary_y=True, showgrid=False)
    fig.update_layout(legend=dict(orientation="h", y=1.1))
    show(fig, key="beta")
    m1, m2, m3 = st.columns(3)
    m1.metric("Бета к BTC", f"{beta:.2f}")
    m2.metric("Корреляция с BTC", f"{corr:.2f}")
    m3.metric("Собственная волатильность", f"{idio:.0%}",
              help="Та часть годовой волатильности, которую не объясняет движение BTC.")
    st.caption(f"Бета 1,5 значит: когда BTC меняется на 1%, эта монета в среднем меняется "
               f"на 1,5%. Линии скользящие (окно {win} дней). Если корреляция падает, "
               "монета начинает жить своей жизнью и хуже диверсифицирует портфель.")


def tool_estimators(d):
    w = 30 if len(d) > 90 else 14
    cc, park, gk = vol_estimators(d, w, 365)
    fig = go.Figure()
    for s, name, col in ((cc, "По закрытиям", ACCENT), (park, "Паркинсон", VIOLET),
                         (gk, "Гарман–Класс", WARN)):
        fig.add_trace(go.Scatter(x=d["Date"], y=s * 100, mode="lines", name=name,
                                 line=dict(color=col, width=1.6)))
    style(fig, 340)
    fig.update_layout(yaxis_title=f"Годовая волатильность, % (окно {w} дн.)",
                      legend=dict(orientation="h", y=1.1))
    show(fig, key="estimators")
    ln2 = np.log(2)
    hl = np.log(d["High"] / d["Low"])
    full_cc = np.log(d["Close"] / d["Close"].shift(1)).std() * np.sqrt(365)
    full_park = np.sqrt((hl ** 2).mean() / (4 * ln2)) * np.sqrt(365)
    gk_t = 0.5 * hl ** 2 - (2 * ln2 - 1) * np.log(d["Close"] / d["Open"]) ** 2
    full_gk = np.sqrt(max(float(gk_t.mean()), 0.0)) * np.sqrt(365)
    m1, m2, m3 = st.columns(3)
    m1.metric("По закрытиям (как в исследовании)", f"{full_cc:.0%}")
    m2.metric("Паркинсон (максимум и минимум)", f"{full_park:.0%}")
    m3.metric("Гарман–Класс (все четыре цены)", f"{full_gk:.0%}")
    st.caption("Три способа измерить одно и то же. Паркинсон и Гарман–Класс используют "
               "внутридневной размах, поэтому замечают колебания, которые «по закрытиям» "
               "не видны. Если оценки сильно расходятся, внутри дня цена двигалась "
               "заметно сильнее, чем между закрытиями.")


def tool_loss(c, lr):
    c1, c2, c3 = st.columns(3)
    amount = c1.number_input("Сумма вложения, €", min_value=10, max_value=1_000_000,
                             value=1000, step=100, key="var_amount")
    hz = c2.select_slider("Горизонт, дней", options=[1, 7, 14, 30], value=7, key="var_h")
    with c3:
        conf = seg("Уровень уверенности", ["95%", "99%"], "var_conf")
    alpha = 1 - int(conf.strip("%")) / 100
    rh = np.log(c.shift(-hz) / c).dropna()
    if len(rh) >= 120:
        q = float(rh.quantile(alpha))
        tail = float(rh[rh <= q].mean())
        worst = float(rh.min())
        method = f"по {len(rh)} историческим окнам длиной {hz} дн."
    else:
        q = float(lr.quantile(alpha)) * np.sqrt(hz)
        tail = float(lr[lr <= lr.quantile(alpha)].mean()) * np.sqrt(hz)
        worst = float(lr.min()) * np.sqrt(hz)
        method = "по дневным данным с масштабированием на корень из горизонта (данных мало)"
    var_pct, es_pct, worst_pct = 1 - np.exp(q), 1 - np.exp(tail), 1 - np.exp(worst)
    m1, m2, m3 = st.columns(3)
    m1.metric(f"Потеря в худших {alpha:.0%} случаев начинается с",
              f"{fmt_money(amount * var_pct)} €", delta=f"−{var_pct:.1%}", delta_color="off")
    m2.metric("Средняя потеря в этих случаях",
              f"{fmt_money(amount * es_pct)} €", delta=f"−{es_pct:.1%}", delta_color="off")
    m3.metric("Худшее окно в истории",
              f"{fmt_money(amount * worst_pct)} €", delta=f"−{worst_pct:.1%}", delta_color="off")
    st.write(f"В {1 - alpha:.0%} исторических периодов длиной {hz} дн. потеря была "
             f"меньше {fmt_money(amount * var_pct)} €, а в остальных случаях больше. "
             f"Расчёт {method}.")
    st.caption("Это статистика прошлого, а не прогноз и не гарантия: будущая потеря "
               "может оказаться больше любой из цифр. Расчёт идёт по изменению цены в "
               "долларах и не учитывает курс евро.")


def tool_range(coin, lr, sigma_full):
    cdf, _ = get_close([coin])
    s_last = cdf[coin].dropna() if coin in cdf.columns else pd.Series(dtype=float)
    price = float(s_last.iloc[-1]) if len(s_last) else float(np.exp(0))
    c1, c2 = st.columns(2)
    with c1:
        basis = seg("Волатильность для расчёта", ["За весь период", "Последние 30 дней"],
                    "range_basis")
    with c2:
        h = seg("Горизонт, дней", [7, 30, 90], "range_h", default=30)
    sigma = sigma_full if basis == "За весь период" else float(lr.tail(30).std() * np.sqrt(365))
    t = np.arange(0, h + 1)
    s = sigma * np.sqrt(t / 365)
    u1, l1, u2, l2 = (price * np.exp(k * s) for k in (1, -1, 2, -2))
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=t, y=u2, mode="lines", line=dict(width=0),
                             showlegend=False, hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=t, y=l2, mode="lines", line=dict(width=0), fill="tonexty",
                             fillcolor="rgba(79,124,255,0.12)", name="95% диапазон"))
    fig.add_trace(go.Scatter(x=t, y=u1, mode="lines", line=dict(width=0),
                             showlegend=False, hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=t, y=l1, mode="lines", line=dict(width=0), fill="tonexty",
                             fillcolor="rgba(79,124,255,0.26)", name="68% диапазон"))
    fig.add_trace(go.Scatter(x=t, y=[price] * len(t), mode="lines",
                             line=dict(color=TEXT, dash="dash", width=1.4), name="Сейчас"))
    style(fig, 360)
    fig.update_layout(xaxis_title="Дней вперёд", yaxis_title="Цена, $",
                      legend=dict(orientation="h", y=1.1))
    show(fig, key="range_fan")
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Цена сейчас", "$" + fmt_price(price))
    m2.metric("Диапазон 68%", f"{fmt_price(l1[-1])} – {fmt_price(u1[-1])}")
    m3.metric("Диапазон 95%", f"{fmt_price(l2[-1])} – {fmt_price(u2[-1])}")
    m4.metric("Волатильность в расчёте", f"{sigma:.0%}")
    st.caption("Это статистический диапазон, а не прогноз: он показывает, насколько "
               "широко цена обычно «разбегается» при такой волатильности (без учёта "
               "тренда). Реальные движения крипторынка чаще выходят за 95% диапазон, "
               "потому что хвосты распределения тяжелее нормальных.")


def tool_position(coin, d):
    atr = float(atr_pct_series(d).iloc[-1]) / 100
    cdf, _ = get_close([coin])
    s_last = cdf[coin].dropna() if coin in cdf.columns else pd.Series(dtype=float)
    price = float(s_last.iloc[-1]) if len(s_last) else float(d["Close"].iloc[-1])
    c1, c2, c3 = st.columns(3)
    capital = c1.number_input("Капитал, $", min_value=100.0, max_value=1e9, value=10000.0,
                              step=500.0, key="pos_cap")
    risk_pct = c2.number_input("Риск на сделку, % капитала", min_value=0.1, max_value=20.0,
                               value=1.0, step=0.25, key="pos_risk")
    with c3:
        side = seg("Направление", ["Лонг", "Шорт"], "pos_side")
    e1, e2 = st.columns(2)
    entry = e1.number_input("Цена входа, $", min_value=0.0, value=float(price),
                            format="%.8g", key=f"pos_entry_{coin}")
    default_stop = entry * (1 - 1.5 * atr) if side == "Лонг" else entry * (1 + 1.5 * atr)
    stop = e2.number_input("Стоп, $", min_value=0.0, value=float(default_stop),
                           format="%.8g", key=f"pos_stop_{coin}_{side}")
    ok = (stop < entry) if side == "Лонг" else (stop > entry)
    if entry <= 0 or not ok:
        st.warning("Для лонга стоп должен быть ниже входа, для шорта выше.")
        return
    risk_amount = capital * risk_pct / 100
    dist = abs(entry - stop)
    qty = risk_amount / dist
    notional = qty * entry
    sign = 1 if side == "Лонг" else -1
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Размер позиции", f"{fmt_amount(qty)} {df.loc[coin, 'symbol_up']}")
    m2.metric("Объём сделки", f"${fmt_money(notional)}", delta=f"{notional / capital:.0%} капитала",
              delta_color="off")
    m3.metric("Потеря на стопе", f"${fmt_money(risk_amount)}")
    m4.metric("Дневной ATR", f"{atr:.1%}", help="Средний дневной размах цены (ATR 14) в % от цены.")
    t1, t2 = st.columns(2)
    t1.metric("Цель 2R", "$" + fmt_price(entry + sign * 2 * dist))
    t2.metric("Цель 3R", "$" + fmt_price(entry + sign * 3 * dist))
    if notional > capital:
        st.warning(f"Объём сделки больше капитала ({notional / capital:.1f}×): потребуется плечо. "
                   "Уменьши риск на сделку или отодвинь стоп.")
    if dist / entry < atr:
        st.warning(f"Стоп ближе одного дневного ATR ({atr:.1%}): обычное дневное колебание "
                   "может выбить позицию без смены тренда.")
    st.caption("Образовательный калькулятор: размер позиции = риск в деньгах / расстояние до "
               "стопа. 2R и 3R это цели, где прибыль вдвое и втрое больше риска. "
               "Стоп по умолчанию равен 1,5 ATR. Не является инвестиционной рекомендацией.")


def risk_tools(coin):
    d, live = load_daily(coin)
    d = d.dropna().reset_index(drop=True)
    if len(d) < 60:
        st.warning("Для этой монеты слишком мало данных, чтобы оценить риск.")
        return
    lr = log_ret(d)
    c = d.set_index(pd.DatetimeIndex(d["Date"]).tz_localize(None).normalize())["Close"]
    if live:
        st.caption(f"История: {len(d)} дней по данным Yahoo Finance.")
    else:
        st.caption(f"Живая история недоступна: показаны сохранённые {len(d)} дней на "
                   f"{M['built']}. Длинные окна и оценки хвостов здесь менее надёжны.")
    t1, t2, t3, t4, t5, t6, t7, t8 = st.tabs(
        ["Конус", "Распределение", "Просадки", "Связь с BTC", "Три оценки",
         "Потери в деньгах", "Диапазон цены", "Размер позиции"])
    with t1:
        tool_cone(lr)
    with t2:
        tool_dist(lr)
    with t3:
        tool_drawdown(d)
    with t4:
        tool_beta(coin, lr)
    with t5:
        tool_estimators(d)
    with t6:
        tool_loss(c, lr)
    with t7:
        tool_range(coin, lr, float(df.loc[coin, "volatility"]))
    with t8:
        tool_position(coin, d)


# ---------- портфель ----------
HOLD_COLS = ["Монета", "Количество", "Цена покупки, $"]


def default_holdings():
    syms = list(df["symbol_up"].head(3))
    qty = [0.05, 1.0, 10.0]
    return pd.DataFrame({HOLD_COLS[0]: syms, HOLD_COLS[1]: qty[:len(syms)],
                         HOLD_COLS[2]: [np.nan] * len(syms)})


def parse_holdings(raw):
    if not set(HOLD_COLS[:2]).issubset(raw.columns):
        return None
    out = raw.copy()
    if HOLD_COLS[2] not in out.columns:
        out[HOLD_COLS[2]] = np.nan
    out = out[HOLD_COLS].copy()
    out[HOLD_COLS[0]] = (out[HOLD_COLS[0]].astype(str).str.upper().str.strip()
                         .str.replace("-USD", "", regex=False))
    out[HOLD_COLS[1]] = pd.to_numeric(out[HOLD_COLS[1]], errors="coerce")
    out[HOLD_COLS[2]] = pd.to_numeric(out[HOLD_COLS[2]], errors="coerce")
    out = out[out[HOLD_COLS[0]].isin(df["symbol_up"])].dropna(subset=[HOLD_COLS[1]])
    return out.reset_index(drop=True) if len(out) else None


def reset_holdings():
    st.session_state["hold_base"] = default_holdings()
    st.session_state.pop("hold_editor", None)


def portfolio_tab():
    st.markdown('<div class="sub">Добавь свои позиции и посмотри, из чего на самом деле '
                'состоит риск портфеля. Данные остаются только в этой сессии браузера: '
                'чтобы сохранить портфель, скачай CSV.</div>', unsafe_allow_html=True)
    if "hold_base" not in st.session_state:
        st.session_state["hold_base"] = default_holdings()

    up = st.file_uploader("Загрузить портфель (CSV)", type=["csv"], key="hold_upload")
    if up is not None:
        sig = f"{up.name}-{up.size}"
        if st.session_state.get("_hold_sig") != sig:
            st.session_state["_hold_sig"] = sig
            try:
                parsed = parse_holdings(pd.read_csv(up))
            except Exception:
                parsed = None
            if parsed is None:
                st.error("Не удалось прочитать файл. Нужны столбцы «Монета» и «Количество».")
            else:
                st.session_state["hold_base"] = parsed
                st.session_state.pop("hold_editor", None)

    edited = st.data_editor(
        st.session_state["hold_base"], num_rows="dynamic", hide_index=True, key="hold_editor",
        column_config={
            HOLD_COLS[0]: st.column_config.SelectboxColumn("Монета", options=list(df["symbol_up"]),
                                                           required=True),
            HOLD_COLS[1]: st.column_config.NumberColumn("Количество", min_value=0.0,
                                                        format="%.8g"),
            HOLD_COLS[2]: st.column_config.NumberColumn("Цена покупки, $", min_value=0.0,
                                                        format="%.8g"),
        })
    b1, b2, _ = st.columns([1, 1, 3])
    b1.button("Сбросить пример", on_click=reset_holdings, key="hold_reset", **BTN_KW)
    b2.download_button("Скачать CSV", edited.to_csv(index=False).encode("utf-8-sig"),
                       "portfolio.csv", "text/csv", key="hold_dl", **BTN_KW)

    h = parse_holdings(edited)
    if h is None:
        st.info("Добавь хотя бы одну позицию: выбери монету и укажи количество.")
        return
    h["t"] = h[HOLD_COLS[0]].map(SYM2T)
    h["cost"] = h[HOLD_COLS[1]] * h[HOLD_COLS[2]]
    agg = h.groupby("t", sort=False).agg(qty=(HOLD_COLS[1], "sum"),
                                         cost=("cost", lambda s: s.sum(min_count=1))).reset_index()
    tick = list(agg["t"])
    prices, live = get_close(tick)
    prices = prices.ffill()
    agg["price"] = [float(prices[t].dropna().iloc[-1]) if t in prices.columns and prices[t].notna().any()
                    else np.nan for t in tick]
    agg["prev"] = [float(prices[t].dropna().iloc[-2]) if t in prices.columns and prices[t].notna().sum() > 1
                   else np.nan for t in tick]
    agg = agg.dropna(subset=["price"])
    if agg.empty:
        st.warning("Нет цен для выбранных монет.")
        return
    agg["value"] = agg["qty"] * agg["price"]
    total = float(agg["value"].sum())
    agg["w"] = agg["value"] / total
    day_pnl = float((agg["qty"] * (agg["price"] - agg["prev"])).sum(skipna=True))
    has_cost = agg["cost"].notna()
    pnl = float((agg.loc[has_cost, "value"] - agg.loc[has_cost, "cost"]).sum()) if has_cost.any() else None
    pnl_pct = (pnl / float(agg.loc[has_cost, "cost"].sum())) if has_cost.any() and agg.loc[has_cost, "cost"].sum() > 0 else None

    # риск по сохранённой истории
    piv = saved_pivot()
    cols = [t for t in agg["t"] if t in piv.columns]
    sig_p, div_ratio, rc_share, vols, betas = None, None, None, None, None
    if len(cols) == len(agg) and len(piv) > 40:
        lrs = np.log(piv[cols] / piv[cols].shift(1)).dropna()
        if len(lrs) > 30:
            cov = lrs.cov().to_numpy() * 365
            w = agg.set_index("t").loc[cols, "w"].to_numpy()
            var_p = float(w @ cov @ w)
            sig_p = float(np.sqrt(max(var_p, 0)))
            vols = np.sqrt(np.diag(cov))
            div_ratio = float((w * vols).sum() / sig_p) if sig_p > 0 else None
            rc_share = (w * (cov @ w)) / var_p if var_p > 0 else None
            if "BTC-USD" in piv.columns:
                br = np.log(piv["BTC-USD"] / piv["BTC-USD"].shift(1)).dropna()
                al = lrs.join(br.rename("btc"), how="inner")
                betas = np.array([al[t].cov(al["btc"]) / al["btc"].var() for t in cols])

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Стоимость портфеля", f"${fmt_money(total)}",
              delta=f"{fmt_money(day_pnl)} $ за день" if abs(day_pnl) >= 0.5 else None)
    m2.metric("Прибыль / убыток", "н/д" if pnl is None else f"${fmt_money(pnl)}",
              delta=None if pnl_pct is None else f"{pnl_pct:+.1%}",
              help="Считается только по позициям, где указана цена покупки.")
    m3.metric("Волатильность портфеля", "н/д" if sig_p is None else f"{sig_p:.0%}",
              help="Годовая, по ковариациям доходностей сохранённого периода.")
    m4.metric("Эффект диверсификации", "н/д" if div_ratio is None else f"{div_ratio:.2f}×",
              help="Сумма взвешенных волатильностей монет, делённая на волатильность портфеля. "
                   "Чем больше, тем сильнее риск «гасится» разнообразием.")
    st.caption("Цены живые (Yahoo Finance)." if live else
               f"Живые цены недоступны, использованы сохранённые на {M['built']}.")

    colors = {t: ASSET_COLORS[i % len(ASSET_COLORS)] for i, t in enumerate(agg["t"])}
    syms = [df.loc[t, "symbol_up"] for t in agg["t"]]
    g1, g2 = st.columns(2)
    with g1:
        fig_a = go.Figure(go.Pie(labels=syms, values=agg["value"], hole=0.62, sort=False,
                                 marker=dict(colors=[colors[t] for t in agg["t"]],
                                             line=dict(color="#10131a", width=2)),
                                 textinfo="label+percent"))
        style(fig_a, 340, "Доля капитала")
        fig_a.update_layout(showlegend=False)
        show(fig_a, key="pf_alloc")
    with g2:
        if rc_share is not None:
            order = {t: i for i, t in enumerate(cols)}
            share = [rc_share[order[t]] for t in agg["t"]]
            fig_r = go.Figure(go.Bar(x=syms, y=np.array(share) * 100,
                                     marker_color=[colors[t] for t in agg["t"]],
                                     hovertemplate="%{x}: %{y:.0f}% риска<extra></extra>"))
            style(fig_r, 340, "Доля риска")
            fig_r.update_layout(yaxis_title="% риска портфеля")
            show(fig_r, key="pf_risk")
        else:
            st.info("Для расчёта риска нужна история всех выбранных монет.")
    if rc_share is not None:
        order = {t: i for i, t in enumerate(cols)}
        top = agg.assign(rs=[rc_share[order[t]] for t in agg["t"]]).sort_values("rs", ascending=False).iloc[0]
        st.write(f"**{df.loc[top['t'], 'symbol_up']}** занимает {top['w']:.0%} капитала, "
                 f"но даёт {top['rs']:.0%} риска портфеля.")

    table = pd.DataFrame({
        "Монета": syms,
        "Количество": [fmt_amount(q) for q in agg["qty"]],
        "Цена, $": agg["price"].round(8),
        "Стоимость, $": agg["value"].round(2),
        "Доля, %": (agg["w"] * 100).round(1),
        "За день, %": ((agg["price"] / agg["prev"] - 1) * 100).round(2),
        "Результат, %": ((agg["value"] / agg["cost"] - 1) * 100).round(1),
    })
    if rc_share is not None:
        order = {t: i for i, t in enumerate(cols)}
        table["Доля риска, %"] = [round(float(rc_share[order[t]]) * 100, 1) for t in agg["t"]]
        table["Бета к BTC"] = [round(float(betas[order[t]]), 2) for t in agg["t"]] if betas is not None else np.nan
    st.dataframe(table, hide_index=True)

    if sig_p is not None:
        st.subheader("Оценка потерь")
        v1, v7, v30 = (1.645 * sig_p * np.sqrt(hz / 365) * total for hz in (1, 7, 30))
        a1, a2, a3 = st.columns(3)
        a1.metric("VaR 95%, 1 день", f"${fmt_money(v1)}")
        a2.metric("VaR 95%, 7 дней", f"${fmt_money(v7)}")
        a3.metric("VaR 95%, 30 дней", f"${fmt_money(v30)}")
        st.caption("Параметрический VaR по волатильности портфеля: в 95% случаев потеря за "
                   "период должна быть меньше этой суммы. Реальные хвосты тяжелее, поэтому "
                   "цифры оптимистичны. Это не гарантия.")
    if betas is not None:
        st.subheader("Стресс-тест по BTC")
        shock = st.slider("Если BTC изменится на, %", -60, 60, -20, 5, key="pf_shock")
        order = {t: i for i, t in enumerate(cols)}
        b_arr = np.array([betas[order[t]] for t in agg["t"]])
        moves = b_arr * shock / 100
        port_move = float((agg["w"].to_numpy() * moves).sum())
        s1, s2 = st.columns(2)
        s1.metric("Ожидаемое изменение портфеля", f"{port_move:+.1%}")
        s2.metric("В деньгах", f"${fmt_money(total * port_move)}")
        st.caption("Линейная оценка: изменение каждой монеты = бета к BTC × шок. В сильных "
                   "обвалах корреляции растут, и реальные потери обычно больше.")


# ---------- живые блоки ----------
@st.fragment(run_every="60s")
def tape():
    c, live = get_all_close()
    c = c.ffill()
    prev = st.session_state.setdefault("_px", {})
    items = []
    for t in list(df.index[:14]):
        if t not in c.columns:
            continue
        s = c[t].dropna()
        if len(s) < 2:
            continue
        price, chg = float(s.iloc[-1]), float(s.iloc[-1] / s.iloc[-2] - 1)
        flash = ""
        if t in prev and price > prev[t]:
            flash = " flash-up"
        elif t in prev and price < prev[t]:
            flash = " flash-down"
        prev[t] = price
        cls = "up" if chg >= 0 else "down"
        items.append(f'<span class="tape-item{flash}"><span class="tape-sym">{df.loc[t, "symbol_up"]}</span>'
                     f'<span class="tape-price">${fmt_price(price)}</span>'
                     f'<span class="{cls}">{chg:+.2%}</span></span>')
    if items:
        half = f'<span class="tape-half">{"".join(items)}</span>'
        delay = -(time.time() % 70)
        st.markdown(f'<div class="tape"><div class="tape-track" style="animation-delay:{delay:.1f}s">'
                    f'{half}{half}</div></div>', unsafe_allow_html=True)
    now = datetime.now(timezone.utc).strftime("%H:%M:%S")
    dot = "" if live else " off"
    txt = (f"Живые курсы Yahoo Finance, обновление раз в минуту · {now} UTC" if live
           else f"Живые курсы недоступны, показаны данные на {M['built']}")
    st.markdown(f'<div class="status"><span class="live-dot{dot}"></span>{txt}</div>',
                unsafe_allow_html=True)


@st.fragment(run_every="60s")
def live_panel(coin, expected_vol):
    daily = fetch(coin, "6mo", "1d")
    is_live = daily is not None and len(daily) > 31
    if not is_live:
        daily = (ohlc_saved[ohlc_saved["Ticker"] == coin]
                 .drop(columns="Ticker").reset_index(drop=True))
    if len(daily) < 2:
        st.warning("Для этой монеты нет данных.")
        return

    last_row = daily.iloc[-1]
    last, prev = last_row["Close"], daily["Close"].iloc[-2]
    chg = last / prev - 1
    vol30 = None
    if len(daily) > 30:
        r = np.log(daily["Close"] / daily["Close"].shift(1)).dropna()
        vol30 = r.tail(30).std() * np.sqrt(365)

    c1, c2, c3 = st.columns(3)
    c1.metric("Цена", "$" + fmt_price(last), delta=f"{chg:+.2%} за день")
    if vol30 is not None:
        c2.metric("Волатильность за 30 дней", f"{vol30:.0%}",
                  delta=f"{(vol30 - expected_vol) * 100:+.0f} п.п. к норме",
                  delta_color="inverse")
    else:
        c2.metric("Волатильность за 30 дней", "н/д")
    c3.metric("Размах последней свечи",
              f"{(last_row['High'] - last_row['Low']) / last_row['Close']:.1%}")

    now = datetime.now(timezone.utc).strftime("%H:%M:%S")
    dot = "" if is_live else " off"
    txt = (f"Живые данные Yahoo Finance · {now} UTC, возможна задержка" if is_live
           else f"Живые данные недоступны, показаны сохранённые на {M['built']}")
    st.markdown(f'<div class="status"><span class="live-dot{dot}"></span>{txt}</div>',
                unsafe_allow_html=True)
    fig = build_chart(daily.tail(90), "Свечи", ["SMA 20", "Объём"], height=440)
    fig.update_layout(dragmode="zoom")
    show(fig, key="live_chart")
    st.caption("Зелёная свеча: цена за день выросла, красная: упала. Чем длиннее "
               "свеча и её «тени», тем выше волатильность в этот день. "
               "Больше инструментов на вкладках «Графики» и «Риск».")


def swap_assets():
    a, b = st.session_state.get("cv_from"), st.session_state.get("cv_to")
    st.session_state["cv_from"], st.session_state["cv_to"] = b, a


@st.fragment(run_every="60s")
def converter():
    rates = fetch_fx()
    opts = list(FIATS) + list(df.index)
    st.session_state.setdefault("cv_from", "BTC-USD" if "BTC-USD" in df.index else df.index[0])
    st.session_state.setdefault("cv_to", "EUR")

    a1, a2, a3, a4 = st.columns([1.1, 1.7, 0.4, 1.7])
    amount = a1.number_input("Сумма", min_value=0.0, value=1.0, format="%g", key="cv_amount")
    frm = a2.selectbox("Отдаю", opts, format_func=asset_label, key="cv_from")
    a3.markdown("<div style='height:1.9rem'></div>", unsafe_allow_html=True)
    a3.button("⇄", on_click=swap_assets, key="cv_swap", help="Поменять местами")
    to = a4.selectbox("Получаю", opts, format_func=asset_label, key="cv_to")

    prices, live = get_close(["BTC-USD", "ETH-USD"] +
                             [a for a in (frm, to) if a not in FIATS])

    def usd_per_unit(asset):
        if asset in FIATS:
            r = rates.get(asset)
            return 1 / r if r else None
        if prices is None or asset not in prices.columns:
            return None
        s = prices[asset].dropna()
        return float(s.iloc[-1]) if len(s) else None

    u_from, u_to = usd_per_unit(frm), usd_per_unit(to)
    if not u_from or not u_to:
        st.warning("Курс для этой пары сейчас недоступен. Выбери другую валюту "
                   "или попробуй через минуту.")
        return

    result = amount * u_from / u_to
    st.markdown(f'<div class="conv-line">{fmt_amount(amount)} {code(frm)} =</div>'
                f'<div class="conv-big">{fmt_amount(result)} {code(to)}</div>',
                unsafe_allow_html=True)
    st.caption(f"1 {code(frm)} = {fmt_amount(u_from / u_to)} {code(to)} · "
               f"1 {code(to)} = {fmt_amount(u_to / u_from)} {code(frm)}")

    rows = []
    for cur in FIATS:
        if cur in rates and cur != frm:
            rows.append((f"{cur} · {FIATS[cur]}", fmt_amount(amount * u_from * rates[cur])))
    for t in ("BTC-USD", "ETH-USD"):
        if t != frm and t in df.index and prices is not None and t in prices.columns:
            s = prices[t].dropna()
            if len(s):
                rows.append((label(t), fmt_amount(amount * u_from / float(s.iloc[-1]))))
    if rows:
        with st.expander("То же в других валютах"):
            st.dataframe(pd.DataFrame(rows, columns=["Валюта", "Эквивалент"]),
                         hide_index=True, height=300)

    missing = [c for c in FIATS if c not in rates]
    now = datetime.now(timezone.utc).strftime("%H:%M:%S")
    st.caption(f"Курсы Yahoo Finance, обновление раз в минуту, запрос в {now} UTC. "
               "Это справочный расчёт, а не курс обмена: реальные сервисы берут комиссию."
               if rates and live else
               "Живые курсы недоступны, показаны последние сохранённые цены монет; "
               "курсы валют без связи с Yahoo не рассчитываются.")
    if missing and rates:
        st.caption("Нет курса для: " + ", ".join(missing) + ".")


# ---------- обзор ----------
def vol_index():
    med = hist.median(axis=1).dropna()
    now = float(med.iloc[-1])
    pct = float((med <= now).mean())
    if pct < 0.25:
        name, col = "Спокойно", UP
    elif pct < 0.6:
        name, col = "Нормально", "#e8c15a"
    elif pct < 0.85:
        name, col = "Повышенная", WARN
    else:
        name, col = "Экстремальная", DOWN
    return med * 100, now, pct, name, col


def coin_rows(items, prefix):
    for t, price, chg in items:
        colr = "green" if chg >= 0 else "red"
        st.button(f"**{df.loc[t, 'symbol_up']}**  {df.loc[t, 'name']} · {fmt_price(price)} · :{colr}[{chg:+.2%}]",
                  key=f"{prefix}_{t}", on_click=set_coin, args=(t,), **BTN_KW)


def handle_table_selection(event, order):
    try:
        rows = list(event.selection.rows)
    except Exception:
        return
    sig = (tuple(rows), tuple(order))
    if rows and st.session_state.get("_scr_sig") != sig:
        st.session_state["_scr_sig"] = sig
        if rows[0] < len(order):
            st.session_state["coin_request"] = order[rows[0]]
            st.toast(f"Открыта монета: {df.loc[order[rows[0]], 'name']}", icon="📈")
            st.rerun()
    elif not rows:
        st.session_state["_scr_sig"] = None


def render_overview():
    med, now, pct, vname, vcol = vol_index()
    left, right = st.columns([1, 2], gap="medium")
    with left:
        g = go.Figure(go.Indicator(
            mode="gauge+number", value=pct * 100,
            number={"font": {"size": 40}, "valueformat": ".0f"},
            title={"text": "Индекс волатильности рынка"},
            gauge={"axis": {"range": [0, 100], "tickwidth": 0},
                   "bar": {"color": vcol, "thickness": 0.28},
                   "bgcolor": "rgba(0,0,0,0)", "borderwidth": 0,
                   "steps": [{"range": [0, 25], "color": "rgba(22,199,132,.16)"},
                             {"range": [25, 60], "color": "rgba(232,193,90,.16)"},
                             {"range": [60, 85], "color": "rgba(245,165,36,.16)"},
                             {"range": [85, 100], "color": "rgba(234,57,67,.16)"}]}))
        style(g, 250)
        g.update_layout(margin=dict(l=20, r=20, t=50, b=0))
        show(g, key="vol_index")
        st.markdown(f'<span class="badge" style="background:{vcol}22;color:{vcol};border:1px solid {vcol}">'
                    f'{vname}</span>', unsafe_allow_html=True)
        st.caption(f"Где текущая медианная волатильность монет ({now * 100:.0f}%) стоит "
                   f"относительно всей истории выборки. Данные до {M['period_end']}.")
    with right:
        fig = go.Figure(go.Scatter(x=med.index, y=med.values, mode="lines",
                                   line=dict(color=ACCENT, width=2), fill="tozeroy",
                                   fillcolor="rgba(79,124,255,0.12)",
                                   hovertemplate="%{x|%d.%m.%Y}<br>%{y:.0f}%<extra></extra>"))
        fig.add_hline(y=float(med.median()), line_dash="dot", line_color=MUTED,
                      annotation_text="медиана за период", annotation_font_color=MUTED)
        style(fig, 330, "Медианная волатильность монет выборки, % годовых (окно 30 дней)")
        show(fig, key="vol_trend")

    c, live = get_all_close()
    c = c.ffill()
    last, prevp = c.iloc[-1], c.iloc[-2]
    chg = (last / prevp - 1).dropna()
    chg = chg[chg.index.isin(df.index)]
    up_n = int((chg > 0).sum())

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Монет в выборке", len(df))
    k2.metric("Растут за день", f"{up_n} из {len(chg)}")
    k3.metric("Медианная волатильность", f"{df['volatility'].median():.0%}")
    k4.metric("Капитализация ×10", f"{M['b_cap'] * 100:+.1f} п.п.",
              help="Среднее изменение годовой волатильности при росте капитализации "
                   "в 10 раз и том же возрасте (по модели).")

    m1, m2, m3 = st.columns(3, gap="medium")
    with m1:
        st.subheader("Растут")
        coin_rows([(t, float(last[t]), float(v)) for t, v in chg.nlargest(5).items()], "mv_up")
    with m2:
        st.subheader("Падают")
        coin_rows([(t, float(last[t]), float(v)) for t, v in chg.nsmallest(5).items()], "mv_dn")
    with m3:
        st.subheader("Избранное")
        wl = [t for t in st.session_state["watch"] if t in chg.index]
        if wl:
            coin_rows([(t, float(last[t]), float(chg[t])) for t in wl[:6]], "wl")
        else:
            st.caption("Пока пусто. Открой монету и нажми «☆ В избранное».")
    st.caption("Нажми на строку, чтобы открыть монету во вкладках «Монета», «Графики» и «Риск». "
               + ("Изменение за день по живым данным." if live else
                  f"Живые данные недоступны, показаны данные на {M['built']}."))

    st.subheader("Скринер")
    f1, f2, f3 = st.columns([2, 3, 1.4])
    qtxt = f1.text_input("Поиск", placeholder="Название или тикер", key="scr_q",
                         label_visibility="collapsed")
    levels = f2.pills("Риск", RISK_ORDER, selection_mode="multi", default=RISK_ORDER,
                      key="scr_lv", label_visibility="collapsed") if hasattr(st, "pills") else RISK_ORDER
    only_w = f3.toggle("Только избранное", key="scr_watch")
    sdf = df[df["risk"].isin(levels or RISK_ORDER)]
    if qtxt:
        qq = qtxt.strip().lower()
        sdf = sdf[sdf["name"].str.lower().str.contains(qq) | sdf["symbol_up"].str.lower().str.contains(qq)]
    if only_w:
        sdf = sdf[sdf.index.isin(st.session_state["watch"])]
    if sdf.empty:
        st.info("Ничего не найдено. Измени поиск или фильтры.")
        return
    sp, ch7 = spark_data()
    table = pd.DataFrame({
        "Лого": sdf["image"].where(sdf["image"].astype(str).str.startswith("http"), None),
        "#": sdf["market_cap_rank"].astype(int),
        "Монета": sdf["name"] + " · " + sdf["symbol_up"],
        "Цена, $": [float(last[t]) if t in last.index and pd.notna(last[t]) else None for t in sdf.index],
        "За день, %": [round(float(chg[t]) * 100, 2) if t in chg.index else None for t in sdf.index],
        "За 7 дней, %": [round(float(ch7[t]) * 100, 1) if t in ch7.index and pd.notna(ch7[t]) else None
                         for t in sdf.index],
        "30 дней": [sp.get(t) for t in sdf.index],
        "Капитализация, млрд $": (sdf["market_cap"] / 1e9).round(2),
        "Волатильность, %": (sdf["volatility"] * 100).round(0),
        "Отклонение, п.п.": (sdf["vs_norm"] * 100).round(0),
        "Риск": sdf["risk"],
    })
    order = list(sdf.index)
    vmax = float(max(150, table["Волатильность, %"].max()))
    event = st.dataframe(
        table, hide_index=True, height=520, on_select="rerun", selection_mode="single-row",
        key="scr_table",
        column_config={
            "Лого": st.column_config.ImageColumn(" ", width="small"),
            "Цена, $": st.column_config.NumberColumn("Цена, $", format="%.6g"),
            "За день, %": st.column_config.NumberColumn("За день, %", format="%.2f"),
            "30 дней": st.column_config.LineChartColumn("30 дней", y_min=0, y_max=1),
            "Волатильность, %": st.column_config.ProgressColumn(
                "Волатильность, %", min_value=0, max_value=vmax, format="%.0f"),
        })
    st.caption("Кликни по строке, чтобы открыть монету. Заголовки столбцов сортируют таблицу.")
    handle_table_selection(event, order)


# ---------- вкладка «Рынок» ----------
def hbar(d, title, col):
    fig = go.Figure(go.Bar(
        x=d["vs_norm"] * 100, y=d["symbol_up"], orientation="h", marker_color=col,
        hovertemplate="%{y}: %{x:+.0f} п.п.<extra></extra>"))
    style(fig, 360, title)
    fig.update_layout(yaxis=dict(autorange="reversed"),
                      xaxis_title="Отклонение от нормы, п.п.")
    return fig


def render_market(fdf):
    st.subheader("Карта рынка")
    st.caption("Размер плитки пропорционален корню из капитализации (иначе BTC "
               "закрыл бы всё остальное). Цвет: зелёный спокойнее, красный рискованнее.")
    tm = fdf.assign(root="Крипторынок", size=np.sqrt(fdf["market_cap"]),
                    vol_pct=fdf["volatility"] * 100)
    fig_t = px.treemap(tm, path=["root", "symbol_up"], values="size",
                       color="vol_pct", color_continuous_scale="RdYlGn_r",
                       hover_name="name", labels={"vol_pct": "Волатильность, %"})
    fig_t.update_traces(hovertemplate="<b>%{label}</b><br>Волатильность: "
                                      "%{color:.0f}%<extra></extra>")
    style(fig_t, 460)
    fig_t.update_layout(margin=dict(l=0, r=0, t=10, b=0))
    show(fig_t, key="treemap")

    st.subheader("Факт против ожидания модели")
    st.caption("Точка выше пунктирной линии: монета рискованнее, чем ожидается "
               "для её размера и возраста. Ниже: спокойнее.")
    sc = fdf.assign(exp=fdf["expected_vol"] * 100, act=fdf["volatility"] * 100)
    fig_s = px.scatter(sc, x="exp", y="act", color="risk",
                       category_orders={"risk": RISK_ORDER},
                       color_discrete_map=RISK_COLORS, hover_name="name",
                       hover_data={"exp": ":.0f", "act": ":.0f", "risk": False},
                       labels={"exp": "Ожидаемая волатильность, %",
                               "act": "Фактическая волатильность, %", "risk": "Риск"})
    lo = float(min(sc["exp"].min(), sc["act"].min()))
    hi = float(max(sc["exp"].max(), sc["act"].max()))
    fig_s.add_shape(type="line", x0=lo, y0=lo, x1=hi, y1=hi,
                    line=dict(color="white", dash="dash"))
    fig_s.update_traces(marker=dict(size=10, opacity=0.85))
    style(fig_s, 440)
    show(fig_s, key="scatter_market")

    ws, n_days = window_stats()
    rr = ws.join(fdf[["name", "symbol_up", "market_cap", "risk"]], how="inner")
    if len(rr) > 2:
        st.subheader(f"Риск и доходность за {n_days} дней")
        st.caption("Левее и выше значит лучше: меньше колебаний и больше роста. "
                   "Размер точки показывает капитализацию. Это прошлый период, "
                   "он не обязан повториться.")
        fig_r = px.scatter(rr.assign(vol=rr["vol"] * 100, ret=rr["ret"] * 100,
                                     size=np.sqrt(rr["market_cap"])),
                           x="vol", y="ret", size="size", size_max=34, color="risk",
                           category_orders={"risk": RISK_ORDER},
                           color_discrete_map=RISK_COLORS, hover_name="name",
                           hover_data={"vol": ":.0f", "ret": ":.0f", "size": False,
                                       "risk": False},
                           labels={"vol": "Волатильность, % годовых",
                                   "ret": "Изменение цены за период, %", "risk": "Риск"})
        fig_r.add_hline(y=0, line_color="rgba(255,255,255,0.35)", line_width=1)
        style(fig_r, 440)
        show(fig_r, key="risk_return")

    b1, b2 = st.columns(2)
    with b1:
        show(hbar(fdf.nlargest(10, "vs_norm"), "Рискованнее нормы (топ-10)", DOWN),
             key="bar_hi")
    with b2:
        show(hbar(fdf.nsmallest(10, "vs_norm"), "Спокойнее нормы (топ-10)", UP),
             key="bar_lo")

    table = pd.DataFrame({
        "#": fdf["market_cap_rank"].astype(int),
        "Монета": fdf["name"],
        "Тикер": fdf["symbol_up"],
        "Капитализация, млрд $": (fdf["market_cap"] / 1e9).round(2),
        "Возраст, лет": fdf["age_years"].round(1),
        "Волатильность, %": (fdf["volatility"] * 100).round(0),
        "Ожидаемая, %": (fdf["expected_vol"] * 100).round(0),
        "Отклонение, п.п.": (fdf["vs_norm"] * 100).round(0),
        "Риск": fdf["risk"],
    })
    st.download_button("Скачать таблицу (CSV)",
                       table.to_csv(index=False).encode("utf-8-sig"),
                       "crypto_risk.csv", "text/csv", key="market_download")


def render_compare():
    default = [t for t in ["BTC-USD", "ETH-USD", "SOL-USD"] if t in df.index]
    picks = st.multiselect("Выбери от 2 до 4 монет", list(df.index), default=default,
                           format_func=label, max_selections=4, key="cmp_picks")
    if len(picks) < 2:
        st.info("Выбери хотя бы две монеты.")
        return
    cmp_tbl = pd.DataFrame({
        "Монета": [label(t) for t in picks],
        "Капитализация, млрд $": [round(df.loc[t, "market_cap"] / 1e9, 2) for t in picks],
        "Возраст, лет": [round(df.loc[t, "age_years"], 1) for t in picks],
        "Волатильность, %": [round(df.loc[t, "volatility"] * 100) for t in picks],
        "Ожидаемая, %": [round(df.loc[t, "expected_vol"] * 100) for t in picks],
        "Отклонение, п.п.": [round(df.loc[t, "vs_norm"] * 100) for t in picks],
        "Риск": [df.loc[t, "risk"] for t in picks],
    })
    st.dataframe(cmp_tbl, hide_index=True)

    days_cmp = seg("Период, дней", [30, 90, 180], "cmp_days", default=90)
    prc = (ohlc_saved[ohlc_saved["Ticker"].isin(picks)]
           .pivot(index="Date", columns="Ticker", values="Close").tail(days_cmp))
    norm = prc / prc.bfill().iloc[0] * 100
    fig_n = go.Figure()
    for i, t in enumerate(picks):
        if t in norm.columns:
            fig_n.add_trace(go.Scatter(x=norm.index, y=norm[t], mode="lines", name=label(t),
                                       line=dict(color=ASSET_COLORS[i % len(ASSET_COLORS)])))
    style(fig_n, 360, "Цена, начало периода = 100")
    fig_n.update_layout(legend=dict(orientation="h", y=-0.15))
    show(fig_n, key="cmp_price")
    st.caption(f"Сохранённые данные на {M['built']}.")

    fig_v = go.Figure()
    for i, t in enumerate(picks):
        if t in hist.columns:
            fig_v.add_trace(go.Scatter(x=hist.index, y=hist[t] * 100, mode="lines", name=label(t),
                                       line=dict(color=ASSET_COLORS[i % len(ASSET_COLORS)])))
    style(fig_v, 360, "Волатильность, % (окно 30 дней)")
    fig_v.update_layout(legend=dict(orientation="h", y=-0.15))
    show(fig_v, key="cmp_vol")

    rets = np.log(prc / prc.shift(1)).dropna(how="all")
    corr = rets.corr()
    corr.index = [df.loc[t, "symbol_up"] for t in corr.index]
    corr.columns = [df.loc[t, "symbol_up"] for t in corr.columns]
    fig_c = px.imshow(corr, text_auto=".2f", zmin=-1, zmax=1,
                      color_continuous_scale="RdBu_r", aspect="auto")
    style(fig_c, 340, "Корреляция дневных доходностей")
    show(fig_c, key="cmp_corr")
    st.caption("Чем ближе к 1, тем синхроннее монеты движутся. Низкая корреляция "
               "означает, что монеты лучше разбавляют риск друг друга.")


# ====================== РАЗМЕТКА СТРАНИЦЫ ======================
st.markdown(
    '<div class="topbar"><div class="brand">'
    '<svg width="28" height="28" viewBox="0 0 26 26"><rect width="26" height="26" rx="8" fill="#4f7cff"/>'
    '<polyline points="4,15 8,15 11,7 14,20 17,11 19,15 22,15" fill="none" stroke="#fff" '
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>'
    'vola<span class="brand-sub">crypto risk terminal</span></div>'
    f'<div class="topnote">{M["n"]} монет · {M["period_start"][:4]}–{M["period_end"][:4]}</div></div>',
    unsafe_allow_html=True)
tape()

bar1, bar2 = st.columns([4, 1.3])
with bar1:
    st.selectbox("Монета (можно набирать название)", list(df.index), format_func=label,
                 key="coin", on_change=on_coin_change, label_visibility="collapsed")
coin = st.session_state["coin"]
row = df.loc[coin]
color = RISK_COLORS.get(row["risk"], "#999999")
with bar2:
    star_on = coin in st.session_state["watch"]
    st.button("★ В избранном" if star_on else "☆ В избранное", key="star",
              on_click=toggle_watch, args=(coin,), **BTN_KW)
qp_set("c", row["symbol_up"])

quick_opts = list(dict.fromkeys(st.session_state["watch"] + list(df.index[:6])))[:10]
if hasattr(st, "pills"):
    st.pills("Быстрый выбор", quick_opts, key="quick", on_change=on_quick,
             format_func=lambda t: df.loc[t, "symbol_up"], label_visibility="collapsed")

tab1, tab2, tab3, tab4, tab5, tab6, tab7, tab8 = st.tabs(
    ["Обзор", "Монета", "Графики", "Риск", "Портфель", "Рынок", "Конвертер", "Как это работает"])

# ---------- Обзор ----------
with tab1:
    render_overview()

# ---------- Монета ----------
with tab2:
    head_logo, head_text = st.columns([1, 9])
    img = row.get("image")
    if isinstance(img, str) and img.startswith("http"):
        head_logo.image(img, width=56)
    head_text.markdown(f"### {row['name']} ({row['symbol_up']})")
    head_text.caption(f"Место по капитализации: #{int(row['market_cap_rank'])}, "
                      f"около {row['market_cap'] / 1e9:.1f} млрд $, "
                      f"возраст данных {row['age_years']:.1f} лет")

    left, right = st.columns(2)
    with left:
        q1, q2, q3 = (df["volatility"].quantile([0.25, 0.5, 0.75]) * 100).tolist()
        vmax_g = max(df["volatility"].max(), row["volatility"]) * 100 * 1.1
        gauge = go.Figure(go.Indicator(
            mode="gauge+number", value=row["volatility"] * 100,
            number={"suffix": "%", "font": {"size": 42}, "valueformat": ".0f"},
            title={"text": "Годовая волатильность"},
            gauge={
                "axis": {"range": [0, vmax_g], "tickwidth": 0},
                "bar": {"color": color, "thickness": 0.3},
                "bgcolor": "rgba(0,0,0,0)", "borderwidth": 0,
                "steps": [
                    {"range": [0, q1], "color": "rgba(22,199,132,0.18)"},
                    {"range": [q1, q2], "color": "rgba(232,193,90,0.18)"},
                    {"range": [q2, q3], "color": "rgba(245,165,36,0.18)"},
                    {"range": [q3, vmax_g], "color": "rgba(234,57,67,0.18)"},
                ],
                "threshold": {"line": {"color": "white", "width": 4},
                              "thickness": 0.85, "value": row["expected_vol"] * 100},
            }))
        style(gauge, 280)
        gauge.update_layout(margin=dict(l=20, r=20, t=60, b=10))
        show(gauge, key="gauge")
        st.caption("Белая черта: ожидаемая волатильность для размера и возраста монеты.")

    with right:
        vh = " vh" if row["risk"] == "Очень высокий" else ""
        st.markdown(
            f'<span class="badge{vh}" style="background:{color}22;color:{color};'
            f'border:1px solid {color}">Риск: {row["risk"]}</span>',
            unsafe_allow_html=True)
        st.caption("Уровень относителен: монета сравнивается только с другими "
                   "криптовалютами выборки, а не с акциями или облигациями.")
        st.metric("Ожидаемая для размера и возраста", f"{row['expected_vol']:.0%}",
                  delta=f"{row['vs_norm'] * 100:+.0f} п.п. к норме", delta_color="inverse")
        pct = (df["volatility"] < row["volatility"]).mean()
        st.write(f"**{row['symbol_up']}** рискованнее, чем {pct:.0%} монет выборки.")
        if row["vs_norm"] > 0.05:
            st.info("Эта монета заметно рискованнее, чем обычно бывает "
                    "при таком размере и возрасте.")
        elif row["vs_norm"] < -0.05:
            st.info("Эта монета спокойнее, чем обычно бывает "
                    "при таком размере и возрасте.")
        else:
            st.info("Риск этой монеты близок к норме для её размера и возраста.")

    st.subheader("Сейчас на рынке")
    live_panel(coin, float(row["expected_vol"]))

    with st.expander("Где монета среди остальных"):
        others = df.drop(coin)
        fig_p = go.Figure()
        fig_p.add_trace(go.Scatter(
            x=others["log_cap"], y=others["volatility"] * 100, mode="markers",
            text=others["name"], name="Другие монеты",
            marker=dict(size=8, color="#5b7ad8", opacity=0.6),
            hovertemplate="%{text}<br>Волатильность: %{y:.0f}%<extra></extra>"))
        fig_p.add_trace(go.Scatter(
            x=[row["log_cap"]], y=[row["volatility"] * 100], mode="markers+text",
            text=[row["symbol_up"]], textposition="top center", name=row["symbol_up"],
            marker=dict(size=16, color=color, line=dict(width=2, color="white"))))
        style(fig_p, 400)
        fig_p.update_layout(xaxis_title="log10 рыночной капитализации",
                            yaxis_title="Годовая волатильность, %",
                            legend=dict(orientation="h", y=1.08))
        show(fig_p, key="pos_chart")

    with st.expander("Как менялась волатильность"):
        if coin in hist.columns:
            show_btc = st.toggle("Сравнить с BTC", value=(coin != "BTC-USD"), key="hist_btc")
            fig_h = go.Figure()
            fig_h.add_trace(go.Scatter(x=hist.index, y=hist[coin] * 100, mode="lines",
                                       line=dict(color=color, width=2), name=row["symbol_up"]))
            if show_btc and coin != "BTC-USD" and "BTC-USD" in hist.columns:
                fig_h.add_trace(go.Scatter(x=hist.index, y=hist["BTC-USD"] * 100, mode="lines",
                                           opacity=0.6, line=dict(color=MUTED, width=1.5),
                                           name="BTC"))
            fig_h.add_hline(y=row["expected_vol"] * 100, line_dash="dash", line_color="white",
                            annotation_text="Норма для размера и возраста")
            style(fig_h, 360)
            fig_h.update_layout(yaxis_title="Волатильность, % (окно 30 дней)",
                                legend=dict(orientation="h", y=1.1))
            show(fig_h, key="vol_hist")
        else:
            st.warning("Для этой монеты нет истории волатильности.")

    monthly = row["volatility"] / (12 ** 0.5)
    amount_inv = st.number_input("Сумма вложения, €", min_value=10, max_value=10000,
                                 value=100, key="monthly_amount")
    st.write(f"Типичное месячное колебание: около ±{monthly:.0%}. "
             f"Для {amount_inv} € это примерно от {amount_inv * (1 - monthly):.0f} "
             f"до {amount_inv * (1 + monthly):.0f} €.")
    st.caption("Это типичный месяц (одно стандартное отклонение). Бывают месяцы с "
               "гораздо большими колебаниями. Точнее потери оценивает вкладка «Риск».")

# ---------- Графики ----------
with tab3:
    t_head, t_auto = st.columns([3, 1])
    t_head.subheader(f"{row['name']}: графики и инструменты")
    auto = t_auto.toggle("Автообновление", key="st_auto", help="Перерисовывать график раз в минуту")
    studio(coin, auto)

# ---------- Риск ----------
with tab4:
    st.subheader(f"{row['name']}: волатильность и риск")
    risk_tools(coin)

# ---------- Портфель ----------
with tab5:
    st.subheader("Портфель")
    portfolio_tab()

# ---------- Рынок ----------
with tab6:
    n_all = len(df)
    f1, f2 = st.columns(2)
    levels = f1.multiselect("Уровень риска", RISK_ORDER, default=RISK_ORDER, key="mk_levels")
    opts_top = sorted({min(10, n_all), min(25, n_all), min(50, n_all), n_all})
    top = f2.select_slider("Сколько крупнейших монет показывать",
                           options=opts_top, value=n_all, key="mk_top")
    fdf = df.head(top)
    fdf = fdf[fdf["risk"].isin(levels)]
    if fdf.empty:
        st.warning("С такими фильтрами монет нет. Измени условия.")
    else:
        render_market(fdf)
    st.subheader("Сравнение монет")
    render_compare()

# ---------- Конвертер ----------
with tab7:
    st.subheader("Конвертер валют и криптовалют")
    st.caption("Курсы обновляются раз в минуту. Можно переводить монеты в валюты, "
               "валюты в монеты и монеты друг в друга.")
    converter()

# ---------- Как это работает ----------
with tab8:
    st.header("Как это работает")
    formula = (f"ожидаемая волатильность ≈ {M['const']:.2f} "
               f"{M['b_cap']:+.3f} × log10(капитализация) "
               f"{M['b_age']:+.3f} × возраст (лет)")
    st.markdown(f"""
**Выборка:** {M['n']} криптовалют из числа крупнейших по капитализации, период
{M['period_start']} — {M['period_end']}. Стейблкоины, обёрнутые и «стейкнутые»
токены исключены.

**Главный результат:** при том же возрасте рост капитализации в 10 раз связан с
изменением годовой волатильности на {M['b_cap'] * 100:+.1f} п.п. ({fmt_p(M['p_cap'])}),
а каждый дополнительный год истории с изменением на {M['b_age'] * 100:+.1f} п.п.
({fmt_p(M['p_age'])}). Модель объясняет {M['r2']:.0%} различий
(скорректированный R² = {M['adj_r2']:.2f}).

**Формула модели:** {formula}.

**Как считается волатильность:** стандартное отклонение дневных логарифмических
доходностей, умноженное на корень из 365 (крипторынок работает каждый день).

**Что живое, а что нет:** цены, лента, свечи, графики, инструменты риска, портфель и
конвертер обновляются по данным Yahoo Finance. Модель, рейтинг риска, индекс
волатильности рынка и вкладка «Рынок» посчитаны по сохранённым данным на {M['built']}.

**Индекс волатильности рынка:** процентиль текущей медианной 30-дневной волатильности
монет выборки относительно всей её истории (0 это самый спокойный период, 100 самый
беспокойный).

**Инструменты:** конус волатильности, распределение доходностей и VaR, просадки, бета к
BTC, три способа измерить волатильность (по закрытиям, Паркинсон, Гарман–Класс), потери в
деньгах, статистический диапазон цены, калькулятор размера позиции, портфель с вкладом
каждой монеты в риск и стресс-тестом по BTC.

**Избранное** запоминается в адресе страницы: добавь её в закладки, чтобы вернуться к тому
же списку.
""")

    rob = M.get("robust", {})
    if rob:
        st.subheader("Проверки устойчивости")
        st.caption("Эффект роста капитализации в 10 раз на разных подвыборках "
                   "(с учётом возраста).")
        rt = pd.DataFrame({
            "Подвыборка": list(rob.keys()),
            "Эффект ×10 капитализации, п.п.": [round(v["b_cap"] * 100, 1) for v in rob.values()],
            "Значимость": [fmt_p(v["p_cap"]) for v in rob.values()],
            "Монет": [v["n"] for v in rob.values()],
        })
        st.dataframe(rt, hide_index=True)

    st.markdown("""
**Ограничения:**
- Использована сегодняшняя капитализация, а не капитализация на начало периода.
- В выборку попали только монеты, существующие сегодня и имеющие данные Yahoo Finance
  не менее чем за 90% периода: молодые проекты и монеты с другими тикерами исключены
  (ошибка выжившего).
- Возраст это дата первых данных в Yahoo Finance, а не дата запуска монеты.
- Модель показывает связь, а не причинность, и описывает прошлое, а не предсказывает будущее.
- VaR, диапазоны цены и оценки потерь опираются на историю и нормальное приближение: будущие
  потери могут быть больше.
- Портфель и калькулятор позиции образовательные и не являются инвестиционной рекомендацией.
- Конвертер даёт справочный расчёт по рыночным котировкам, а не реальный курс обмена.
""")

st.caption("Не является инвестиционной рекомендацией. Данные: Yahoo Finance, "
           "[CoinGecko](https://www.coingecko.com).")
