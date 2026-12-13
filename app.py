import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
import yfinance as yf
from plotly.subplots import make_subplots

st.set_page_config(page_title="Crypto Risk", page_icon="📈", layout="wide")

# ---------- палитра ----------
TEXT, MUTED, ACCENT = "#e8eef3", "#8aa0b0", "#8fd3ff"
UP, DOWN, AMBER, VIOLET = "#4cc38a", "#ef5b5b", "#ffb454", "#c792ea"
GRID = "rgba(143,174,196,0.09)"
TRANSPARENT = "rgba(0,0,0,0)"
FONT = "Instrument Sans, sans-serif"
RISK_ORDER = ["Низкий", "Средний", "Высокий", "Очень высокий"]
RISK_COLORS = {"Низкий": "#4cc38a", "Средний": "#e8c15a",
               "Высокий": "#f0924b", "Очень высокий": "#ef5b5b"}

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,600;12..96,800&family=Instrument+Sans:wght@400;500;600&display=swap');

.stApp { background: #0b1620; font-family: 'Instrument Sans', sans-serif; }
.block-container { padding-top: 1.6rem; max-width: 1180px; }
header[data-testid="stHeader"] { background: transparent; }
footer, #MainMenu { visibility: hidden; }

h1, h2, h3, .hero-title, .conv-big, div[data-testid="stMetricValue"],
button[data-baseweb="tab"] {
    font-family: 'Bricolage Grotesque', sans-serif !important;
    letter-spacing: -0.02em;
}
h3 { font-size: 1.2rem !important; font-weight: 600 !important; margin-top: 0.4rem; }

.hero-title {
    font-weight: 800; font-size: clamp(2rem, 4.4vw, 3.3rem);
    line-height: 1.05; color: #f2f6f9; margin: 0 0 0.6rem;
}
.hero-sub { color: #8aa0b0; font-size: 1.02rem; max-width: 50ch; line-height: 1.5; }

div[data-testid="stMetric"] {
    background: transparent; border: none; border-left: 2px solid #1f3a4a;
    border-radius: 0; padding: 0 0 0 12px;
}
div[data-testid="stMetricLabel"] { color: #8aa0b0; }
div[data-testid="stMetricValue"] { font-weight: 700; font-variant-numeric: tabular-nums; }

button[data-baseweb="tab"] { font-size: 1.02rem; font-weight: 600; color: #8aa0b0; }
button[data-baseweb="tab"][aria-selected="true"] { color: #e8eef3; }

.ticker {
    display: flex; flex-wrap: wrap; gap: 6px 26px; padding: 9px 0;
    border-top: 1px solid #16303f; border-bottom: 1px solid #16303f; margin: 4px 0 2px;
}
.ticker-item { display: flex; gap: 8px; align-items: baseline; font-variant-numeric: tabular-nums; }
.ticker-sym { font-weight: 600; color: #e8eef3; }
.ticker-price { color: #b7c6d1; }
.up { color: #4cc38a; }
.down { color: #ef5b5b; }

.badge {
    display: inline-block; padding: 4px 14px; border-radius: 999px;
    font-weight: 600; font-size: 1.02rem; margin-bottom: 0.5rem;
    animation: settle .35s ease-out;
}
.conv-line { color: #8aa0b0; font-size: 1.05rem; margin-top: 0.5rem; }
.conv-big {
    font-weight: 800; font-size: clamp(2rem, 5vw, 3.1rem); line-height: 1.1;
    color: #f2f6f9; font-variant-numeric: tabular-nums;
    animation: settle .35s ease-out;
}
@keyframes settle {
    from { opacity: 0; transform: translateY(6px); }
    to   { opacity: 1; transform: none; }
}

/* поля ввода */
div[data-baseweb="select"] > div, div[data-baseweb="input"] > div,
div[data-testid="stNumberInputContainer"] {
    border-radius: 8px; border-color: #1f3a4a; background-color: #0f1d28;
    transition: border-color .15s ease;
}
div[data-baseweb="select"] > div:hover, div[data-baseweb="input"] > div:hover {
    border-color: #3a6178;
}
[data-testid="stExpander"] { border: 1px solid #16303f; border-radius: 8px; background: transparent; }

/* кнопки: нажатие и волна */
button { transition: transform .12s cubic-bezier(.3,.7,.4,1), background-color .15s ease,
         border-color .15s ease, box-shadow .15s ease; }
button:active { transform: scale(.95); }
button[data-baseweb="tab"]:active { transform: scale(.98); }
.stButton > button, .stDownloadButton > button {
    background: transparent; color: #e8eef3; border: 1px solid #2a4658; border-radius: 8px;
    background-position: center;
}
.stButton > button:hover, .stDownloadButton > button:hover {
    border-color: #8fd3ff; color: #fff;
    background: rgba(143,211,255,.07) radial-gradient(circle, transparent 1%, rgba(143,211,255,.07) 1%) center/15000%;
}
.stButton > button:active, .stDownloadButton > button:active {
    background-color: rgba(143,211,255,.28); background-size: 100%;
    box-shadow: 0 0 0 4px rgba(143,211,255,.14); transition: background 0s, transform .12s;
}
.st-key-cv_swap button { transition: transform .28s cubic-bezier(.3,.7,.4,1); }
.st-key-cv_swap button:active { transform: rotate(180deg) scale(.92); }

@media (prefers-reduced-motion: reduce) {
    * { animation: none !important; transition: none !important; }
}
</style>
""", unsafe_allow_html=True)

PLOT_CONFIG = {
    "displaylogo": False,
    "scrollZoom": True,
    "modeBarButtonsToAdd": ["drawline", "drawopenpath", "drawrect", "drawcircle", "eraseshape"],
    "toImageButtonOptions": {"format": "png", "filename": "crypto_chart", "scale": 2},
}
PLAIN_CONFIG = {"displayModeBar": False}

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


def fmt_p(p):
    return "p < 0,001" if p < 0.001 else f"p = {p:.3f}".replace(".", ",")


def style(fig, height=400, title=None):
    fig.update_layout(
        template="plotly_dark", height=height, title=title,
        paper_bgcolor=TRANSPARENT, plot_bgcolor=TRANSPARENT,
        font=dict(family=FONT, color=TEXT),
        margin=dict(l=10, r=10, t=44 if title else 10, b=10))
    fig.update_xaxes(gridcolor=GRID, zeroline=False)
    fig.update_yaxes(gridcolor=GRID, zeroline=False)
    return fig


def show(fig, key=None, config=None):
    st.plotly_chart(fig, theme=None, key=key, config=config or PLAIN_CONFIG)


def seg(label_, options, key, default=None, fmt=None):
    """Переключатель-сегмент (на старых версиях Streamlit обычные радиокнопки)."""
    default = options[0] if default is None else default
    if hasattr(st, "segmented_control"):
        v = st.segmented_control(label_, options, default=default, key=key,
                                 format_func=fmt or str)
        return default if v is None else v
    return st.radio(label_, options, index=options.index(default), key=key,
                    horizontal=True, format_func=fmt or str)


def chips(label_, options, key, default):
    """Множественный выбор плашками (на старых версиях мультивыбор)."""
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
DEFAULT_IND = ["SMA 20", "Объём"]


def vol_estimators(d, w, ppy):
    c, o, h, l = d["Close"], d["Open"], d["High"], d["Low"]
    ln2 = np.log(2)
    cc = np.log(c / c.shift(1)).rolling(w).std() * np.sqrt(ppy)
    hl = np.log(h / l)
    park = np.sqrt((hl ** 2).rolling(w).mean() / (4 * ln2)) * np.sqrt(ppy)
    gk_term = 0.5 * hl ** 2 - (2 * ln2 - 1) * np.log(c / o) ** 2
    gk = np.sqrt(gk_term.rolling(w).mean().clip(lower=0)) * np.sqrt(ppy)
    return cc, park, gk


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
                                 fillcolor="rgba(143,211,255,0.12)"), row=1, col=1)
        if not log_y:
            lo, hi = float(c.min()), float(c.max())
            pad = (hi - lo) * 0.08 or hi * 0.02
            fig.update_yaxes(range=[lo - pad, hi + pad], row=1, col=1)

    def line(y, name, color, width=1.4):
        fig.add_trace(go.Scatter(x=x, y=y, mode="lines", name=name,
                                 line=dict(color=color, width=width)), row=1, col=1)

    if "SMA 20" in inds:
        line(c.rolling(20).mean(), "SMA 20", ACCENT)
    if "SMA 50" in inds:
        line(c.rolling(50).mean(), "SMA 50", VIOLET)
    if "EMA 20" in inds:
        line(c.ewm(span=20, adjust=False).mean(), "EMA 20", AMBER)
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
                          line=dict(color="rgba(255,180,84,0.45)", width=1, dash="dot"),
                          annotation_text=f"{lvl:.1%}", annotation_position="right",
                          annotation_font=dict(size=10, color=AMBER), row=1, col=1)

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
                                     line=dict(color=ACCENT, width=1.4)), row=i, col=1)
            fig.add_trace(go.Scatter(x=x, y=sig, mode="lines", name="Сигнал",
                                     line=dict(color=AMBER, width=1.4)), row=i, col=1)
        elif name == "ATR":
            prev = c.shift(1)
            tr = pd.concat([d["High"] - d["Low"], (d["High"] - prev).abs(),
                            (d["Low"] - prev).abs()], axis=1).max(axis=1)
            atr = tr.ewm(alpha=1 / 14, adjust=False).mean() / c * 100
            fig.add_trace(go.Scatter(x=x, y=atr, mode="lines", name="ATR (14), % цены",
                                     line=dict(color=AMBER, width=1.5)), row=i, col=1)
        elif name == "Волатильность":
            cc, _, _ = vol_estimators(d, 30, ppy)
            fig.add_trace(go.Scatter(x=x, y=cc * 100, mode="lines",
                                     name="Волатильность, % (30 свечей)",
                                     line=dict(color=ACCENT, width=1.5)), row=i, col=1)
        else:
            _, park, _ = vol_estimators(d, 30, ppy)
            fig.add_trace(go.Scatter(x=x, y=park * 100, mode="lines",
                                     name="Парк. волатильность, %",
                                     line=dict(color=VIOLET, width=1.5)), row=i, col=1)

    style(fig, height)
    fig.update_layout(hovermode="x unified", dragmode="pan",
                      legend=dict(orientation="h", y=1.03, x=0),
                      newshape=dict(line_color=AMBER))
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
                             fill="tonexty", fillcolor="rgba(143,174,196,0.12)",
                             name="Мин–макс"))
    fig.add_trace(go.Scatter(x=lab, y=cone["q75"], mode="lines", line=dict(width=0),
                             showlegend=False, hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=lab, y=cone["q25"], mode="lines", line=dict(width=0),
                             fill="tonexty", fillcolor="rgba(143,174,196,0.25)",
                             name="25–75% дней"))
    fig.add_trace(go.Scatter(x=lab, y=cone["med"], mode="lines",
                             line=dict(color="#8aa0b0", dash="dash", width=1.5),
                             name="Медиана"))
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
    fig.add_trace(go.Scatter(x=xs, y=pdf, mode="lines", line=dict(color=AMBER, width=2),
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
                               fillcolor="rgba(239,91,91,0.20)",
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
                             line=dict(color=AMBER, width=1.5)), secondary_y=True)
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
                         (gk, "Гарман–Класс", AMBER)):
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
    m1.metric(f"Потеря в худших {alpha:.0%} случаев начинается с", f"{amount * var_pct:,.0f} €".replace(",", " "),
              delta=f"−{var_pct:.1%}", delta_color="off")
    m2.metric("Средняя потеря в этих случаях", f"{amount * es_pct:,.0f} €".replace(",", " "),
              delta=f"−{es_pct:.1%}", delta_color="off")
    m3.metric("Худшее окно в истории", f"{amount * worst_pct:,.0f} €".replace(",", " "),
              delta=f"−{worst_pct:.1%}", delta_color="off")
    st.write(f"В {1 - alpha:.0%} исторических периодов длиной {hz} дн. потеря была "
             f"меньше {amount * var_pct:,.0f} €, а в остальных случаях больше. ".replace(",", " ")
             + f"Расчёт {method}.")
    st.caption("Это статистика прошлого, а не прогноз и не гарантия: будущая потеря "
               "может оказаться больше любой из цифр. Расчёт идёт по изменению цены в "
               "долларах и не учитывает курс евро.")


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
    t1, t2, t3, t4, t5, t6 = st.tabs(["Конус", "Распределение", "Просадки",
                                      "Связь с BTC", "Три оценки", "Потери в деньгах"])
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


# ---------- живые блоки ----------
@st.fragment(run_every="60s")
def ticker_strip():
    tickers = [t for t in ["BTC-USD", "ETH-USD", "SOL-USD", "BNB-USD", "XRP-USD"]
               if t in df.index]
    c, live = get_close(tickers)
    items = []
    for t in tickers:
        if t not in c.columns:
            continue
        s = c[t].dropna()
        if len(s) < 2:
            continue
        price, chg = s.iloc[-1], s.iloc[-1] / s.iloc[-2] - 1
        cls = "up" if chg >= 0 else "down"
        items.append(f'<span class="ticker-item"><span class="ticker-sym">'
                     f'{df.loc[t, "symbol_up"]}</span><span class="ticker-price">'
                     f'${fmt_price(price)}</span><span class="{cls}">{chg:+.2%}</span></span>')
    if items:
        st.markdown('<div class="ticker">' + "".join(items) + "</div>",
                    unsafe_allow_html=True)
        now = datetime.now(timezone.utc).strftime("%H:%M:%S")
        st.caption(f"Живые курсы Yahoo Finance, обновление раз в минуту, запрос в {now} UTC."
                   if live else f"Живые курсы недоступны, показаны данные на {M['built']}.")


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
    st.caption(f"Живые данные Yahoo Finance, запрос в {now} UTC, возможна задержка."
               if is_live else
               f"Живые данные недоступны, показаны сохранённые на {M['built']}.")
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

    st.subheader("Таблица")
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
    vmax = float(max(150, table["Волатильность, %"].max()))
    st.dataframe(table, hide_index=True, height=420, column_config={
        "Волатильность, %": st.column_config.ProgressColumn(
            "Волатильность, %", min_value=0, max_value=vmax, format="%.0f")})
    st.download_button("Скачать таблицу (CSV)",
                       table.to_csv(index=False).encode("utf-8-sig"),
                       "crypto_risk.csv", "text/csv", key="market_download")


# ---------- шапка ----------
hero_l, hero_r = st.columns([5, 4], gap="large")
with hero_l:
    st.markdown('<div class="hero-title">Чем крупнее монета, тем спокойнее её цена?</div>'
                f'<div class="hero-sub">Исследование на данных {M["n"]} криптовалют за '
                f'{M["period_start"][:4]}–{M["period_end"][:4]} годы и приложение, '
                'которое показывает уровень риска каждой монеты.</div>',
                unsafe_allow_html=True)
with hero_r:
    med = (hist.median(axis=1) * 100).dropna()
    fig_hero = go.Figure(go.Scatter(
        x=med.index, y=med.values, mode="lines",
        line=dict(color=ACCENT, width=2), fill="tozeroy",
        fillcolor="rgba(143,211,255,0.10)",
        hovertemplate="%{x|%d.%m.%Y}<br>%{y:.0f}%<extra></extra>"))
    fig_hero.add_annotation(x=med.index[-1], y=float(med.iloc[-1]),
                            text=f"{med.iloc[-1]:.0f}%", showarrow=False,
                            xanchor="right", yshift=14, font=dict(color=TEXT, size=14))
    style(fig_hero, 140)
    fig_hero.update_layout(margin=dict(l=0, r=0, t=4, b=0),
                           xaxis=dict(visible=False),
                           yaxis=dict(visible=False, range=[0, float(med.max()) * 1.2]))
    show(fig_hero, key="hero_chart")
    st.caption("Медианная волатильность монет выборки: как менялся риск рынка "
               "(окно 30 дней, в годовом выражении).")

ticker_strip()

k1, k2, k3, k4 = st.columns(4)
k1.metric("Монет в выборке", len(df))
k2.metric("Медианная волатильность", f"{df['volatility'].median():.0%}")
k3.metric("Капитализация ×10", f"{M['b_cap'] * 100:+.1f} п.п.",
          help="Среднее изменение годовой волатильности при росте капитализации "
               "в 10 раз и том же возрасте (по модели).")
k4.metric("Объяснено моделью", f"{M['r2']:.0%}")

coin = st.selectbox("Монета (можно набирать название)", list(df.index),
                    format_func=label, key="coin")
row = df.loc[coin]
color = RISK_COLORS.get(row["risk"], "#999999")

tab1, tab2, tab3, tab4, tab5, tab6, tab7 = st.tabs(
    ["Монета", "Графики", "Риск", "Рынок", "Сравнение", "Конвертер", "Как это работает"])

# ---------- вкладка «Монета» ----------
with tab1:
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
            number={"suffix": "%", "font": {"size": 42}},
            title={"text": "Годовая волатильность"},
            gauge={
                "axis": {"range": [0, vmax_g]},
                "bar": {"color": color},
                "steps": [
                    {"range": [0, q1], "color": "rgba(76,195,138,0.26)"},
                    {"range": [q1, q2], "color": "rgba(232,193,90,0.26)"},
                    {"range": [q2, q3], "color": "rgba(240,146,75,0.26)"},
                    {"range": [q3, vmax_g], "color": "rgba(239,91,91,0.26)"},
                ],
                "threshold": {"line": {"color": "white", "width": 4},
                              "thickness": 0.85, "value": row["expected_vol"] * 100},
            }))
        style(gauge, 280)
        gauge.update_layout(margin=dict(l=20, r=20, t=60, b=10))
        show(gauge, key="gauge")
        st.caption("Белая черта: ожидаемая волатильность для размера и возраста монеты.")

    with right:
        st.markdown(
            f'<span class="badge" style="background:{color}22;color:{color};'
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
            marker=dict(size=8, color="#5b8def", opacity=0.6),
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
                                           opacity=0.6, line=dict(color="#8aa0b0", width=1.5),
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

# ---------- вкладка «Графики» ----------
with tab2:
    t_head, t_auto = st.columns([3, 1])
    t_head.subheader(f"{row['name']}: графики и инструменты")
    auto = t_auto.toggle("Автообновление", key="st_auto", help="Перерисовывать график раз в минуту")
    studio(coin, auto)

# ---------- вкладка «Риск» ----------
with tab3:
    st.subheader(f"{row['name']}: инструменты анализа волатильности и риска")
    risk_tools(coin)

# ---------- вкладка «Рынок» ----------
with tab4:
    n_all = len(df)
    f1, f2 = st.columns(2)
    levels = f1.multiselect("Уровень риска", RISK_ORDER, default=RISK_ORDER)
    opts_top = sorted({min(10, n_all), min(25, n_all), min(50, n_all), n_all})
    top = f2.select_slider("Сколько крупнейших монет показывать",
                           options=opts_top, value=n_all)
    fdf = df.head(top)
    fdf = fdf[fdf["risk"].isin(levels)]
    if fdf.empty:
        st.warning("С такими фильтрами монет нет. Измени условия.")
    else:
        render_market(fdf)

# ---------- вкладка «Сравнение» ----------
with tab5:
    default = [t for t in ["BTC-USD", "ETH-USD", "SOL-USD"] if t in df.index]
    picks = st.multiselect("Выбери от 2 до 4 монет", list(df.index), default=default,
                           format_func=label, max_selections=4)
    if len(picks) < 2:
        st.info("Выбери хотя бы две монеты.")
    else:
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
        for t in picks:
            if t in norm.columns:
                fig_n.add_trace(go.Scatter(x=norm.index, y=norm[t], mode="lines",
                                           name=label(t)))
        style(fig_n, 360, "Цена, начало периода = 100")
        fig_n.update_layout(legend=dict(orientation="h", y=-0.15))
        show(fig_n, key="cmp_price")
        st.caption(f"Сохранённые данные на {M['built']}.")

        fig_v = go.Figure()
        for t in picks:
            if t in hist.columns:
                fig_v.add_trace(go.Scatter(x=hist.index, y=hist[t] * 100, mode="lines",
                                           name=label(t)))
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

# ---------- вкладка «Конвертер» ----------
with tab6:
    st.subheader("Конвертер валют и криптовалют")
    st.caption("Курсы обновляются раз в минуту. Можно переводить монеты в валюты, "
               "валюты в монеты и монеты друг в друга.")
    converter()

# ---------- вкладка «Как это работает» ----------
with tab7:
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

**Что живое, а что нет:** цены, свечи, графики, инструменты риска и конвертер
обновляются по данным Yahoo Finance. Модель, рейтинг риска и вкладки «Рынок» и
«Сравнение» посчитаны по сохранённым данным на {M['built']}.

**Инструменты риска:** конус волатильности (текущий уровень против собственной
истории), распределение доходностей и VaR, просадки, бета к BTC, три способа
измерить волатильность (по закрытиям, Паркинсон, Гарман–Класс) и оценка потерь
в деньгах по историческим окнам.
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
- VaR и оценки потерь опираются на историю: будущие потери могут быть больше.
- Конвертер даёт справочный расчёт по рыночным котировкам, а не реальный курс обмена.
""")

st.caption("Не является инвестиционной рекомендацией. Данные: Yahoo Finance, "
           "[CoinGecko](https://www.coingecko.com).")
