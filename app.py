import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
import yfinance as yf

st.set_page_config(page_title="VOLA · риск криптовалют", page_icon="📈", layout="wide", initial_sidebar_state="auto")

UP, DOWN, ACC, TEXT, MUTED, LINE = "#0ca678", "#f03e5c", "#4c6ef5", "#1b2233", "#6b7385", "#eaecf2"
RISK = {"Низкий": "#0ca678", "Средний": "#b7860b", "Высокий": "#e8710a", "Очень высокий": "#f03e5c"}
PAGES = ["Рынок", "Монета", "Сравнение", "Портфель", "Конвертер", "Исследование"]
FIATS = {"USD": "Доллар США", "EUR": "Евро", "GBP": "Фунт", "RUB": "Рубль", "UAH": "Гривна", "PLN": "Злотый",
         "KZT": "Тенге", "TRY": "Лира", "CHF": "Франк", "CNY": "Юань", "JPY": "Иена"}

st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Geist:wght@400;500;600;700&display=swap');
.stApp { background:#fbfcfe; color:#1b2233; font-family:'Geist',system-ui,sans-serif; }
.block-container { padding:.8rem 1.4rem 4rem; max-width:1560px; }
header[data-testid="stHeader"] { background:transparent; height:2.2rem; } footer, #MainMenu { visibility:hidden; }
[data-testid="stToolbar"] { right:.5rem; }
.logo { font-weight:700; font-size:1.5rem; letter-spacing:-.03em; white-space:nowrap; } .logo span { color:#4c6ef5; }

/* левая колонка монет */
[data-testid="stSidebar"] { background:#fff; border-right:1px solid #eaecf2; width:232px !important; min-width:232px !important; }
[data-testid="stSidebar"][aria-expanded="false"] { min-width:0 !important; width:0 !important; }
[class*="st-key-rail_"] button { justify-content:flex-start; border:0; background:transparent; border-radius:12px; padding:.28rem .55rem; min-height:2.3rem; }
[class*="st-key-rail_"] button:hover { background:#eef1ff; }
[class*="st-key-rail_"] button[kind="primary"] { background:#e5eaff; color:#1b2233; }
[class*="st-key-rail_"] button img { height:22px !important; width:22px !important; border-radius:50%; margin-right:6px; }
[class*="st-key-rail_"] button p { font-size:.86rem; white-space:nowrap; }
.st-key-rail [data-testid="stVerticalBlock"] { gap:.1rem; }

/* таблица рынка */
.st-key-tbl { background:#fff; border:1px solid #eaecf2; border-radius:16px; padding:0 14px; gap:0; }
.st-key-tbl [data-testid="stHorizontalBlock"] { border-bottom:1px solid #f0f2f7; align-items:center; }
.st-key-tbl [data-testid="stHorizontalBlock"]:hover { background:#f7f9ff; }
.st-key-tbl [data-testid="stMarkdownContainer"] p { margin:0; }
.tr { display:grid; grid-template-columns:2.4fr 1.3fr 1.1fr 1fr 1fr .9fr 1.4fr; gap:10px; align-items:center; padding:9px 0; font-variant-numeric:tabular-nums; }
.th { color:#6b7385; font-size:.8rem; font-weight:500; padding:12px 0; }
.pair { display:flex; gap:11px; align-items:center; min-width:0; }
.pair img, .noimg { width:42px; height:42px; border-radius:11px; flex:none; background:#eef1ff; }
.noimg { display:grid; place-items:center; font-weight:700; color:#4c6ef5; }
.sym { font-weight:700; font-size:.98rem; } .nm { color:#6b7385; font-size:.86rem; margin-left:5px; }
.sub { color:#8b92a3; font-size:.74rem; margin-top:2px; white-space:nowrap; overflow:hidden; }
.val { font-weight:600; font-size:.95rem; } .sm { font-size:.8rem; font-weight:500; }
.up { color:#0ca678; } .down { color:#f03e5c; }
.tag { display:inline-block; font-size:.74rem; font-weight:600; padding:2px 8px; border-radius:7px; margin:1px 2px 1px 0; }

div.stButton > button { border-radius:999px; }
[class*="st-key-open_"] button { background:#4c6ef5; color:#fff; border:0; font-weight:600; min-height:2.1rem; }
[class*="st-key-open_"] button:hover { background:#3b5bdb; color:#fff; }
button { transition:transform .1s ease, background-color .15s ease; } button:active { transform:scale(.96); }

.stats { display:flex; flex-wrap:wrap; align-items:center; gap:26px; background:#fff; border:1px solid #eaecf2; border-radius:14px; padding:10px 18px; font-variant-numeric:tabular-nums; }
.stats img { width:36px; height:36px; border-radius:50%; } .stats small { display:block; color:#6b7385; font-size:.73rem; }
.stats strong { font-weight:600; } .stats .price { font-size:1.5rem; font-weight:700; }
.risk { display:inline-block; padding:3px 12px; border-radius:999px; font-weight:600; font-size:.9rem; }
.row { display:flex; justify-content:space-between; gap:10px; padding:7px 0; border-bottom:1px solid #f0f2f7; font-size:.88rem; }
.row span { color:#6b7385; }
.bar { position:relative; height:8px; border-radius:6px; margin:12px 0 6px; background:linear-gradient(90deg,#0ca67855,#b7860b55,#e8710a55,#f03e5c66); }
.bar i { position:absolute; top:-4px; width:16px; height:16px; border-radius:50%; background:#fff; border:4px solid; transform:translateX(-50%); }
.bar em { position:absolute; top:-6px; height:20px; border-left:2px dashed #1b2233; }
div[data-testid="stMetric"], div[data-testid="stPlotlyChart"] { background:#fff; border:1px solid #eaecf2; border-radius:14px; }
div[data-testid="stMetric"] { padding:10px 16px; } div[data-testid="stPlotlyChart"] { padding:6px; }
.big { font-size:2.4rem; font-weight:700; letter-spacing:-.03em; font-variant-numeric:tabular-nums; }
.foot { position:fixed; left:0; right:0; bottom:0; z-index:999995; background:#fff; border-top:1px solid #eaecf2; display:flex; gap:22px;
  padding:7px 18px; font-size:.8rem; white-space:nowrap; overflow-x:auto; font-variant-numeric:tabular-nums; }
@media (max-width:900px) { .tr { grid-template-columns:2fr 1fr 1fr; } .tr > div:nth-child(2), .tr > div:nth-child(4), .tr > div:nth-child(5), .tr > div:nth-child(7) { display:none; } }

/* выравнивание колонки монет, линии таблицы, меню */
.block-container { padding-top:2.6rem; }
[class*="st-key-rail_"] button > div, [class*="st-key-rail_"] button > div > span { justify-content:flex-start !important; width:100%; text-align:left; }
.st-key-rail, .st-key-rail [data-testid="stVerticalBlock"] { gap:.1rem !important; }
.st-key-tbl [data-testid="stMarkdownContainer"] { margin-bottom:0 !important; }
.st-key-tbl, .st-key-tbl [data-testid="stVerticalBlock"] { gap:0 !important; }
.st-key-page div:has(> button) { flex-wrap:wrap !important; }
.st-key-page button { border:0 !important; border-bottom:2px solid transparent !important; background:transparent !important; border-radius:0 !important; font-weight:600; }
.st-key-page button[data-testid$="Active"] { border-bottom-color:#4c6ef5 !important; color:#4c6ef5 !important; }
</style>""", unsafe_allow_html=True)

BASE = Path(__file__).parent


@st.cache_data
def load():
    d = pd.read_csv(BASE / "crypto_data.csv", index_col=0)
    h = pd.read_csv(BASE / "vol_history.csv", index_col=0, parse_dates=True)
    o = pd.read_csv(BASE / "ohlc.csv", parse_dates=["Date"])
    m = json.loads((BASE / "model.json").read_text(encoding="utf-8"))
    return d, h, o, m


df, hist, saved, M = load()
df = df.sort_values("market_cap", ascending=False)
df["sym"] = df.index.str.replace("-USD", "", regex=False)
BY_SYM = {s: t for t, s in df["sym"].items()}


def price(p):
    return f"{p:,.2f}" if p >= 1 else (f"{p:.4f}" if p >= 0.01 else f"{p:.8f}")


def money(x):
    if abs(x) >= 1e9:
        return f"{x / 1e9:,.1f} млрд"
    if abs(x) >= 1e6:
        return f"{x / 1e6:,.1f} млн"
    return f"{x:,.0f}".replace(",", " ")


def md(x):
    st.markdown(x, unsafe_allow_html=True)


@st.cache_data(ttl=60, show_spinner=False)
def market(tickers):
    """Цены и объёмы всех монет за 40 дней. Если Yahoo не отвечает, берём сохранённые данные."""
    try:
        d = yf.download(list(tickers), period="40d", interval="1d", auto_adjust=True, progress=False)
        c, v = d["Close"].dropna(how="all"), d["Volume"]
        if len(c) > 30:
            return c.ffill(), v.reindex(c.index).ffill(), True
    except Exception:
        pass
    c = saved.pivot(index="Date", columns="Ticker", values="Close").tail(40)
    v = saved.pivot(index="Date", columns="Ticker", values="Volume").tail(40)
    return c.ffill(), v.ffill(), False


@st.cache_data(ttl=60, show_spinner=False)
def candles(ticker, interval, days, rule=None):
    try:
        start = (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y-%m-%d")
        d = yf.download(ticker, start=start, interval=interval, auto_adjust=True, progress=False)
        if d is None or d.empty:
            return None
        if isinstance(d.columns, pd.MultiIndex):
            d.columns = d.columns.get_level_values(0)
        d = d[["Open", "High", "Low", "Close", "Volume"]].dropna()
        if rule:
            d = d.resample(rule).agg({"Open": "first", "High": "max", "Low": "min", "Close": "last",
                                      "Volume": "sum"}).dropna()
        d = d.reset_index()
        return d.rename(columns={d.columns[0]: "Date"}) if len(d) > 5 else None
    except Exception:
        return None


def style(fig, height):
    fig.update_layout(template="plotly_white", height=height, paper_bgcolor="#fff", plot_bgcolor="#fff",
                      font=dict(family="Geist, sans-serif", color=TEXT, size=12),
                      margin=dict(l=8, r=8, t=28, b=8), hoverlabel=dict(bgcolor="#fff", bordercolor=LINE),
                      legend=dict(orientation="h", y=1.06, x=0))
    fig.update_xaxes(gridcolor="#f1f2f6", zeroline=False)
    fig.update_yaxes(gridcolor="#f1f2f6", zeroline=False)
    return fig


def show(fig, key, tools=False):
    cfg = ({"displaylogo": False, "scrollZoom": True,
            "modeBarButtonsToAdd": ["drawline", "drawrect", "eraseshape"]} if tools else {"displayModeBar": False})
    st.plotly_chart(fig, theme=None, config=cfg, key=key)


# ---------- состояние ----------
q, ss = st.query_params, st.session_state
if "watch" not in ss:
    ss.watch = [BY_SYM[x] for x in str(q.get("w", "BTC,ETH,SOL")).split(",") if x in BY_SYM]
if "coin" not in ss:
    ss.coin = BY_SYM.get(str(q.get("c", "")), df.index[0])
if "page" not in ss:
    ss.page = "Монета" if q.get("c") else "Рынок"


def open_coin(t):
    ss.coin, ss.page = t, "Монета"


def to_coin():
    ss.page = "Монета"


def toggle_star():
    ss.watch = [t for t in ss.watch if t != ss.coin] if ss.coin in ss.watch else ss.watch + [ss.coin]
    st.query_params["w"] = ",".join(df.loc[t, "sym"] for t in ss.watch)


close, volume, live = market(tuple(df.index))


def change(t, days=1):
    if t not in close.columns:
        return np.nan
    s = close[t].dropna()
    return (s.iloc[-1] / s.iloc[-1 - days] - 1) * 100 if len(s) > days else np.nan


def last(t):
    s = close[t].dropna() if t in close.columns else pd.Series(dtype=float)
    return float(s.iloc[-1]) if len(s) else np.nan


def vol24(t):
    s = volume[t].dropna() if t in volume.columns else pd.Series(dtype=float)
    return float(s.iloc[-1]) if len(s) else np.nan


def has_logo(t):
    return str(df.loc[t, "image"]).startswith("http")


def pct(v):
    return "—" if pd.isna(v) else f'<span class="{"up" if v >= 0 else "down"}">{v:+.2f}%</span>'


# ---------- левая колонка: выбор монеты ----------
with st.sidebar:
    find = st.text_input("Поиск", placeholder="Найти монету", key="rail_q", label_visibility="collapsed").strip().lower()
    mode = st.segmented_control("Список", ["Все", "★"], default="Все", key="rail_mode",
                                label_visibility="collapsed") or "Все"
    names = df.index if mode == "Все" else [t for t in df.index if t in ss.watch]
    names = [t for t in names if find in f'{df.loc[t, "sym"]} {df.loc[t, "name"]}'.lower()]
    with st.container(key="rail"):
        for t in names:
            ch = change(t)
            logo = f'![]({df.loc[t, "image"]}) ' if has_logo(t) else ""
            tail = "" if pd.isna(ch) else f'  :{"green" if ch >= 0 else "red"}[{ch:+.1f}%]'
            st.button(f'{logo}**{df.loc[t, "sym"]}**{tail}', key=f"rail_{t}", on_click=open_coin, args=(t,), width="stretch",
                      type="primary" if (t == ss.coin and ss.page == "Монета") else "secondary")
        if not names:
            st.caption("Ничего не найдено." if find else "Избранное пока пусто.")

# ---------- верхнее меню ----------
a, b, c = st.columns([.8, 4.6, 1.7], vertical_alignment="center")
a.markdown('<div class="logo">VO<span>LA</span></div>', unsafe_allow_html=True)
with b:
    page = st.segmented_control("Раздел", PAGES, key="page", label_visibility="collapsed") or "Рынок"
c.selectbox("Монета", list(df.index), key="coin", on_change=to_coin, label_visibility="collapsed",
            format_func=lambda t: f"{df.loc[t, 'sym']} · {df.loc[t, 'name']}")


# ====================== РЫНОК ======================
def spark(t):
    s = close[t].dropna().tail(30).to_numpy() if t in close.columns else []
    if len(s) < 3:
        return ""
    lo, hi = s.min(), s.max()
    pts = " ".join(f"{i * 130 / (len(s) - 1):.1f},{36 - (v - lo) / ((hi - lo) or 1) * 32:.1f}" for i, v in enumerate(s))
    col = UP if s[-1] >= s[0] else DOWN
    return (f'<svg width="130" height="40" viewBox="0 0 130 40"><polygon points="0,40 {pts} 130,40" fill="{col}" fill-opacity=".12"/>'
            f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="1.6"/></svg>')


def row_html(t, days):
    r = df.loc[t]
    logo = f'<img src="{r["image"]}">' if has_logo(t) else f'<div class="noimg">{r["sym"][:1]}</div>'
    color, dev = RISK[r["risk"]], r["vs_norm"] * 100
    star = " · ★" if t in ss.watch else ""
    p, v = last(t), vol24(t)
    return (f'<div class="tr"><div class="pair">{logo}<div style="min-width:0"><div><span class="sym">{r["sym"]}</span>'
            f'<span class="nm">{r["name"]}</span></div><div class="sub">#{int(r["market_cap_rank"])} · {r["age_years"]:.1f} лет{star}</div></div></div>'
            f'<div>{spark(t)}</div>'
            f'<div><div class="val">{"—" if pd.isna(p) else "&#36;" + price(p)}</div><div class="sm">{pct(change(t, days))}</div></div>'
            f'<div class="val">&#36;{money(r["market_cap"])}</div>'
            f'<div class="val">{"—" if pd.isna(v) else "&#36;" + money(v)}</div>'
            f'<div><div class="val">{r["volatility"]:.0%}</div><div class="sm" style="color:#8b92a3">в год</div></div>'
            f'<div><span class="tag" style="color:{color};background:{color}17">{r["risk"]}</span><br>'
            f'<span class="tag" style="color:{DOWN if dev > 0 else UP};background:{(DOWN if dev > 0 else UP)}12">{dev:+.0f} п.п. к норме</span></div></div>')


def set_page(n):
    ss.table_page = n


def reset_page():
    ss.table_page = 0


def market_page():
    f1, f2, f3, f4 = st.columns([4.2, 1.5, 1.4, 1.5], vertical_alignment="center")
    flt = f1.segmented_control("Фильтр", ["Топ", "Избранное", "Растут", "Падают", "Спокойные", "Рискованные"], default="Топ",
                               key="flt", on_change=reset_page, label_visibility="collapsed") or "Топ"
    per = f2.segmented_control("Период", ["24ч", "7д", "30д"], default="24ч", key="per",
                               label_visibility="collapsed") or "24ч"
    view = f3.segmented_control("Вид", ["Таблица", "Карта"], default="Таблица", key="view",
                                label_visibility="collapsed") or "Таблица"
    sort = f4.selectbox("Сортировка", ["По капитализации", "По изменению", "По объёму", "По волатильности"], key="sort",
                        on_change=reset_page, label_visibility="collapsed")
    days = {"24ч": 1, "7д": 7, "30д": 30}[per]
    ch = pd.Series({t: change(t, days) for t in df.index})
    names = list(df.index)
    if flt == "Избранное":
        names = [t for t in names if t in ss.watch]
    elif flt == "Растут":
        names = [t for t in names if ch[t] > 0]
    elif flt == "Падают":
        names = [t for t in names if ch[t] < 0]
    elif flt == "Спокойные":
        names = [t for t in names if df.loc[t, "risk"] == "Низкий"]
    elif flt == "Рискованные":
        names = [t for t in names if df.loc[t, "risk"] == "Очень высокий"]
    key = {"По изменению": lambda t: -np.nan_to_num(ch[t]), "По объёму": lambda t: -np.nan_to_num(vol24(t)),
           "По волатильности": lambda t: -df.loc[t, "volatility"]}.get(sort)
    if key:
        names = sorted(names, key=key)
    if not names:
        st.info("Здесь пока пусто. Открой монету и добавь её в избранное звёздочкой.")
        return
    if view == "Карта":
        m = df.loc[names].assign(size=np.sqrt(df.loc[names, "market_cap"]), ch=ch[names])
        fig = px.treemap(m, path=["sym"], values="size", color="ch", color_continuous_scale=[DOWN, "#eef0f5", UP],
                         color_continuous_midpoint=0, hover_name="name")
        fig.update_traces(texttemplate="<b>%{label}</b><br>%{color:+.1f}%", hovertemplate="%{label}: %{color:+.2f}%<extra></extra>")
        fig.update_layout(height=620, margin=dict(l=0, r=0, t=0, b=0), coloraxis_showscale=False)
        show(fig, "heat")
        st.caption(f"Цвет: изменение цены за {per}. Размер плитки растёт с капитализацией.")
        return
    size = 20
    pages = (len(names) - 1) // size + 1
    n = min(ss.get("table_page", 0), pages - 1)
    with st.container(key="tbl"):
        h1, h2 = st.columns([10, 1.1])
        h1.markdown('<div class="tr th"><div>Монета</div><div>30 дней</div><div>Цена / изменение</div><div>Капитализация</div>'
                    '<div>Объём 24ч</div><div>Волатильность</div><div>Риск</div></div>', unsafe_allow_html=True)
        for t in names[n * size:(n + 1) * size]:
            l, r = st.columns([10, 1.1], vertical_alignment="center")
            l.markdown(row_html(t, days), unsafe_allow_html=True)
            r.button("Открыть", key=f"open_{t}", on_click=open_coin, args=(t,), width="stretch")
    p1, p2, p3 = st.columns([1, 3, 1], vertical_alignment="center")
    p1.button("← Назад", on_click=set_page, args=(n - 1,), disabled=n == 0, key="prev", width="stretch")
    p2.markdown(f"<div style='text-align:center;color:{MUTED}'>Страница {n + 1} из {pages} · монет: {len(names)}</div>",
                unsafe_allow_html=True)
    p3.button("Дальше →", on_click=set_page, args=(n + 1,), disabled=n >= pages - 1, key="next", width="stretch")


# ====================== МОНЕТА ======================
TERMINAL = """<!doctype html><html><head><meta charset="utf-8">
<script src="https://cdn.jsdelivr.net/npm/lightweight-charts@4.2.3/dist/lightweight-charts.standalone.production.js"></script>
<style>
body{margin:0;font-family:Geist,system-ui,sans-serif;background:#fff;color:#1b2233}
#box{border:1px solid #eaecf2;border-radius:14px;overflow:hidden;background:#fff}
#bar{display:flex;flex-wrap:wrap;gap:3px;padding:7px 8px;border-bottom:1px solid #eaecf2}
button{border:0;background:transparent;color:#5b6377;font:500 12px Geist,system-ui;padding:5px 9px;border-radius:7px;cursor:pointer}
button:hover{background:#f0f2f8} button.on{background:#e5eaff;color:#3b5bdb} button:active{transform:scale(.95)}
.sep{width:1px;background:#eaecf2;margin:3px 5px}
#legend{position:absolute;left:10px;top:7px;z-index:5;font-size:12px;pointer-events:none;line-height:1.6;font-variant-numeric:tabular-nums}
#c{height:500px} #r{height:120px;border-top:1px solid #eaecf2} #err{padding:30px;color:#6b7385}
</style></head><body><div id="box"><div id="bar"></div><div style="position:relative"><div id="legend"></div><div id="c"></div></div><div id="r"></div></div>
<script>
const D = __DATA__;
if (!window.LightweightCharts) { document.getElementById('box').innerHTML = '<div id="err">Библиотека графика не загрузилась. Проверь интернет и обнови страницу.</div>'; }
else {
let S = {type:'candle', ma:true, vol:true, rsi:false, log:false, range:D.range};
try { Object.assign(S, JSON.parse(localStorage.getItem('vola_chart')||'{}')); S.range = D.range; } catch(e) {}
const save = () => { try { localStorage.setItem('vola_chart', JSON.stringify(S)); } catch(e) {} };
const UP='#0ca678', DN='#f03e5c';
const opts = {autoSize:true, layout:{background:{color:'#fff'},textColor:'#6b7385',fontFamily:'Geist, system-ui'},
  grid:{vertLines:{color:'#f3f4f8'},horzLines:{color:'#f3f4f8'}}, crosshair:{mode:0},
  rightPriceScale:{borderColor:'#eaecf2',minimumWidth:78}, timeScale:{borderColor:'#eaecf2',timeVisible:D.intraday,rightOffset:4}};
const chart = LightweightCharts.createChart(document.getElementById('c'), opts);
const rsiChart = LightweightCharts.createChart(document.getElementById('r'), opts);
const pf = {type:'price', precision:D.prec, minMove:Math.pow(10,-D.prec)};
const series = {
  candle: chart.addCandlestickSeries({upColor:UP,downColor:DN,wickUpColor:UP,wickDownColor:DN,borderVisible:false,priceFormat:pf}),
  line: chart.addLineSeries({color:'#4c6ef5',lineWidth:2,priceFormat:pf}),
  area: chart.addAreaSeries({lineColor:'#4c6ef5',topColor:'rgba(76,110,245,.25)',bottomColor:'rgba(76,110,245,0)',lineWidth:2,priceFormat:pf})};
const bars = D.t.map((t,i)=>({time:t,open:D.o[i],high:D.h[i],low:D.l[i],close:D.c[i]}));
series.candle.setData(bars);
const closes = D.t.map((t,i)=>({time:t,value:D.c[i]})); series.line.setData(closes); series.area.setData(closes);
const vol = chart.addHistogramSeries({priceScaleId:'v',priceFormat:{type:'volume'},lastValueVisible:false,priceLineVisible:false});
chart.priceScale('v').applyOptions({scaleMargins:{top:0.83,bottom:0}});
vol.setData(D.t.map((t,i)=>({time:t,value:D.v[i],color:D.c[i]>=D.o[i]?'rgba(12,166,120,.35)':'rgba(240,62,92,.35)'})));
const pts = a => D.t.map((t,i)=> a[i]===null ? {time:t} : {time:t,value:a[i]});
const mas = [['ma7','#e8a100'],['ma25','#c026d3'],['ma99','#7048e8']].map(([k,col])=>{
  const s = chart.addLineSeries({color:col,lineWidth:1,priceLineVisible:false,lastValueVisible:false,crosshairMarkerVisible:false,priceFormat:pf});
  s.setData(pts(D[k])); return s; });
const rsi = rsiChart.addLineSeries({color:'#7048e8',lineWidth:1.5,title:'RSI 14',priceFormat:{type:'price',precision:0,minMove:1}});
rsi.setData(pts(D.rsi)); [70,30].forEach(p=>rsi.createPriceLine({price:p,color:'#cbd0dc',lineStyle:2,lineWidth:1,axisLabelVisible:false}));
let lock=false;
const sync=(from,to)=>from.timeScale().subscribeVisibleLogicalRangeChange(r=>{ if(!r||lock||!S.rsi) return; lock=true; to.timeScale().setVisibleLogicalRange(r); lock=false; });
sync(chart,rsiChart); sync(rsiChart,chart);
const f = v => v.toLocaleString('en-US',{minimumFractionDigits:D.prec,maximumFractionDigits:D.prec});
function legend(i){ const ch=i>0?(D.c[i]/D.c[i-1]-1)*100:0, col=ch>=0?UP:DN;
  let h=`<b>${D.sym}</b> · ${D.iv} &nbsp;O <span style="color:${col}">${f(D.o[i])}</span> H <span style="color:${col}">${f(D.h[i])}</span> L <span style="color:${col}">${f(D.l[i])}</span> C <span style="color:${col}">${f(D.c[i])}</span> <span style="color:${col}">${ch>=0?'+':''}${ch.toFixed(2)}%</span>`;
  if(S.ma) h+='<br>'+[['MA 7','ma7','#e8a100'],['MA 25','ma25','#c026d3'],['MA 99','ma99','#7048e8']].filter(x=>D[x[1]][i]!==null).map(x=>`<span style="color:${x[2]}">${x[0]} ${f(D[x[1]][i])}</span>`).join(' &nbsp;');
  document.getElementById('legend').innerHTML=h; }
const idx = new Map(D.t.map((t,i)=>[t,i]));
chart.subscribeCrosshairMove(p=>legend(p.time!==undefined && idx.has(p.time) ? idx.get(p.time) : D.t.length-1));
let levels=[], handles=[], drawing=false;
function redraw(){ handles.forEach(([s,l])=>s.removePriceLine(l)); handles=levels.map(p=>[series[S.type], series[S.type].createPriceLine({price:p,color:'#4c6ef5',lineWidth:1,lineStyle:0,axisLabelVisible:true})]); }
chart.subscribeClick(p=>{ if(!drawing||!p.point) return; const y=series[S.type].coordinateToPrice(p.point.y); if(y!==null){levels.push(y); redraw();} });
function setRange(k){ const days={'1М':30,'3М':91,'6М':182,'1Г':365,'3Г':1095,'1Д':1,'1Н':7,'Всё':0}[k], end=D.t[D.t.length-1];
  if(!days || end-days*86400<=D.t[0]) chart.timeScale().fitContent(); else chart.timeScale().setVisibleRange({from:end-days*86400,to:end}); }
const bar=document.getElementById('bar');
function btn(label, act, isOn){ const b=document.createElement('button'); b.textContent=label; b.onclick=()=>{act(); apply(); }; b._on=isOn; bar.appendChild(b); return b; }
const sep=()=>{const s=document.createElement('div'); s.className='sep'; bar.appendChild(s);};
D.ranges.forEach(k=>btn(k,()=>{S.range=k; setRange(k);},()=>S.range===k)); sep();
[['Свечи','candle'],['Линия','line'],['Область','area']].forEach(([n,k])=>btn(n,()=>{S.type=k;},()=>S.type===k)); sep();
btn('MA',()=>S.ma=!S.ma,()=>S.ma); btn('Объём',()=>S.vol=!S.vol,()=>S.vol); btn('RSI',()=>S.rsi=!S.rsi,()=>S.rsi); btn('Лог',()=>S.log=!S.log,()=>S.log); sep();
btn('— Уровень',()=>drawing=!drawing,()=>drawing); btn('Стереть',()=>{levels=[];drawing=false;},()=>false); btn('Сброс',()=>{S.range=D.range; chart.priceScale('right').applyOptions({autoScale:true}); setRange(S.range);},()=>false);
if(document.fullscreenEnabled) btn('⛶',()=>document.fullscreenElement?document.exitFullscreen():document.documentElement.requestFullscreen(),()=>false);
function apply(){ for(const k in series) series[k].applyOptions({visible:k===S.type});
  mas.forEach(s=>s.applyOptions({visible:S.ma})); vol.applyOptions({visible:S.vol});
  chart.priceScale('right').applyOptions({mode:S.log?1:0});
  document.getElementById('r').style.display=S.rsi?'block':'none'; document.getElementById('c').style.height=S.rsi?'380px':'500px';
  if(S.rsi) requestAnimationFrame(()=>{const r=chart.timeScale().getVisibleLogicalRange(); if(r) rsiChart.timeScale().setVisibleLogicalRange(r);});
  [...bar.querySelectorAll('button')].forEach(b=>b.classList.toggle('on',!!b._on())); redraw(); legend(D.t.length-1); save(); }
apply(); requestAnimationFrame(()=>setRange(S.range));
}
</script></body></html>"""

INTERVALS = {"15м": ("15m", 20, None, ["1Д", "1Н", "Всё"], "1Д"), "1ч": ("1h", 120, None, ["1Н", "1М", "3М", "Всё"], "1М"),
             "4ч": ("1h", 700, "4h", ["1М", "3М", "6М", "1Г", "Всё"], "3М"), "1д": ("1d", 1355, None, ["1М", "3М", "6М", "1Г", "3Г"], "3Г"),
             "1н": ("1wk", 2600, None, ["1Г", "3Г", "Всё"], "3Г")}


def terminal(t):
    iv = st.segmented_control("Интервал свечи", list(INTERVALS), default="1д", key="iv", label_visibility="collapsed") or "1д"
    interval, fetch_days, rule, ranges, default = INTERVALS[iv]
    d = candles(t, interval, fetch_days, rule)
    if d is None:
        if iv != "1д":
            st.info("Этот интервал сейчас недоступен. Выбери «1д».")
            return
        d = saved[saved["Ticker"] == t].drop(columns="Ticker").reset_index(drop=True)
        st.caption(f"Нет связи с Yahoo: показаны сохранённые данные на {M['built']}.")
    if len(d) < 5:
        st.warning("Для этой монеты нет данных графика.")
        return
    c = d["Close"]
    diff = c.diff()
    gain = diff.clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean()
    loss = (-diff.clip(upper=0)).ewm(alpha=1 / 14, adjust=False).mean()
    rsi = 100 - 100 / (1 + gain / loss.replace(0, np.nan))
    when = pd.DatetimeIndex(d["Date"])
    when = when.tz_convert("UTC").tz_localize(None) if when.tz is not None else when
    p = float(c.iloc[-1])

    def clean(x):
        return [None if pd.isna(v) else float(f"{v:.8g}") for v in x]

    data = {"sym": df.loc[t, "sym"], "iv": iv, "intraday": interval not in ("1d", "1wk"), "ranges": ranges, "range": default,
            "prec": 2 if p >= 1 else (4 if p >= 0.01 else 8),
            "t": [int((x - pd.Timestamp("1970-01-01")).total_seconds()) for x in when],
            "o": clean(d["Open"]), "h": clean(d["High"]), "l": clean(d["Low"]), "c": clean(c), "v": clean(d["Volume"]),
            "ma7": clean(c.rolling(7).mean()), "ma25": clean(c.rolling(25).mean()), "ma99": clean(c.rolling(99).mean()),
            "rsi": clean(rsi)}
    st.iframe(TERMINAL.replace("__DATA__", json.dumps(data)), height=552)


def coin_page():
    t = ss.coin
    r = df.loc[t]
    st.query_params["c"] = r["sym"]
    ch, v, p = change(t), vol24(t), last(t)
    img = f'<img src="{r["image"]}">' if has_logo(t) else ""
    head, star = st.columns([8, 1.3], vertical_alignment="center")
    head.markdown(
        f'<div class="stats">{img}<div><strong>{r["sym"]}</strong><small>{r["name"]}</small></div>'
        f'<div class="price">{"—" if pd.isna(p) else "&#36;" + price(p)}</div><div><small>24 часа</small><strong>{pct(ch)}</strong></div>'
        f'<div><small>Капитализация</small><strong>&#36;{money(r["market_cap"])}</strong></div>'
        f'<div><small>Объём 24ч</small><strong>{"—" if pd.isna(v) else "&#36;" + money(v)}</strong></div>'
        f'<div><small>Волатильность</small><strong>{r["volatility"]:.0%}</strong></div>'
        f'<div><small>История</small><strong>{r["age_years"]:.1f} лет</strong></div></div>', unsafe_allow_html=True)
    star.button("★ В избранном" if t in ss.watch else "☆ В избранное", on_click=toggle_star, key="star", width="stretch")
    daily = candles(t, "1d", 1355)
    if daily is None:
        daily = saved[saved["Ticker"] == t].drop(columns="Ticker").reset_index(drop=True)
    left, right = st.columns([3.3, 1.1])
    with left:
        terminal(t)
    with right:
        with st.container(border=True):
            risk_panel(t, daily)
    t1, t2, t3 = st.tabs(["История волатильности", "Просадки", "Монеты похожего размера"])
    with t1:
        if t in hist.columns:
            fig = go.Figure(go.Scatter(x=hist.index, y=hist[t] * 100, line=dict(color=ACC, width=2), name=r["sym"]))
            if t != "BTC-USD" and "BTC-USD" in hist.columns:
                fig.add_trace(go.Scatter(x=hist.index, y=hist["BTC-USD"] * 100, name="BTC", line=dict(color="#f59f00", width=1.2)))
            fig.add_hline(y=r["expected_vol"] * 100, line_dash="dash", line_color=MUTED, annotation_text="норма по модели")
            show(style(fig, 300), "vol_hist")
    with t2:
        dd = (daily["Close"] / daily["Close"].cummax() - 1) * 100
        fig = go.Figure(go.Scatter(x=daily["Date"], y=dd, fill="tozeroy", line=dict(color=DOWN, width=1.3), name="Просадка, %"))
        show(style(fig, 300), "drawdown")
        st.caption(f"Самое глубокое падение от максимума: {dd.min():.0f}%.")
    with t3:
        near = (df["log_cap"] - r["log_cap"]).abs().nsmallest(7).index
        st.dataframe(pd.DataFrame({"Монета": df.loc[near, "sym"], "Капитализация": df.loc[near, "market_cap"].map(money),
                                   "Волатильность": (df.loc[near, "volatility"] * 100).round().astype(int).astype(str) + "%",
                                   "Риск": df.loc[near, "risk"]}), hide_index=True)


# ====================== СРАВНЕНИЕ ======================
def compare_page():
    default = list(dict.fromkeys([ss.coin, "BTC-USD", "ETH-USD"]))
    picks = st.multiselect("Монеты для сравнения (2–4)", list(df.index), default=[t for t in default if t in df.index],
                           max_selections=4, key="cmp", format_func=lambda t: df.loc[t, "sym"])
    if len(picks) < 2:
        st.info("Выбери хотя бы две монеты.")
        return
    per = st.segmented_control("Период", ["30 дн.", "90 дн.", "Всё"], default="90 дн.", key="cmp_per") or "90 дн."
    piv = saved.pivot(index="Date", columns="Ticker", values="Close")[picks]
    if per != "Всё":
        piv = piv.tail(int(per.split()[0]))
    norm = piv / piv.bfill().iloc[0] * 100
    fig = go.Figure([go.Scatter(x=norm.index, y=norm[t], name=df.loc[t, "sym"]) for t in picks])
    show(style(fig, 380), "cmp_price")
    st.caption(f"Начало периода = 100. Сохранённые данные на {M['built']}.")
    st.dataframe(pd.DataFrame({
        "Монета": [df.loc[t, "sym"] for t in picks],
        "Изменение за период": [f"{norm[t].dropna().iloc[-1] - 100:+.1f}%" for t in picks],
        "Волатильность": [f"{df.loc[t, 'volatility']:.0%}" for t in picks],
        "Норма по модели": [f"{df.loc[t, 'expected_vol']:.0%}" for t in picks],
        "Капитализация": [money(df.loc[t, "market_cap"]) for t in picks],
        "Риск": [df.loc[t, "risk"] for t in picks]}), hide_index=True)
    corr = np.log(piv / piv.shift(1)).corr()
    corr.index = corr.columns = [df.loc[t, "sym"] for t in corr.columns]
    fig = px.imshow(corr, text_auto=".2f", zmin=-1, zmax=1, color_continuous_scale="RdBu_r")
    show(style(fig, 320), "cmp_corr")
    st.caption("Корреляция: чем ближе к 1, тем синхроннее движутся монеты.")


# ====================== КОНВЕРТЕР ======================
@st.cache_data(ttl=300, show_spinner=False)
def fx_rates():
    codes = [c for c in FIATS if c != "USD"]
    rates = {"USD": 1.0}
    try:
        c = yf.download([f"USD{x}=X" for x in codes], period="5d", auto_adjust=True, progress=False)["Close"]
        for x in codes:
            s = c.get(f"USD{x}=X")
            if s is not None and s.notna().any():
                rates[x] = float(s.dropna().iloc[-1])
    except Exception:
        pass
    return rates


def swap():
    ss.cv_from, ss.cv_to = ss.cv_to, ss.cv_from


def converter_page():
    rates = fx_rates()
    options = list(FIATS) + list(df.index)
    ss.setdefault("cv_from", ss.coin)
    ss.setdefault("cv_to", "EUR")
    name = lambda x: f"{x} · {FIATS[x]}" if x in FIATS else f"{df.loc[x, 'sym']} · {df.loc[x, 'name']}"
    short = lambda x: x if x in FIATS else df.loc[x, "sym"]
    usd = lambda x: (1 / rates[x] if x in rates else np.nan) if x in FIATS else last(x)
    _, mid, _ = st.columns([1, 2.2, 1])
    with mid, st.container(border=True):
        st.markdown("**Конвертер валют и криптовалют**")
        amount = st.number_input("Сумма", min_value=0.0, value=1.0, format="%.8g", key="cv_amount")
        a, b, c = st.columns([5, 1, 5], vertical_alignment="bottom")
        frm = a.selectbox("Из", options, format_func=name, key="cv_from")
        b.button("⇄", on_click=swap, key="swap", width="stretch")
        to = c.selectbox("В", options, format_func=name, key="cv_to")
        u1, u2 = usd(frm), usd(to)
        if pd.isna(u1) or pd.isna(u2):
            st.warning("Курс сейчас недоступен. Попробуй через несколько минут.")
            return

        def fmt(x):
            return f"{x:,.2f}".replace(",", " ") if abs(x) >= 1 else f"{x:.10f}".rstrip("0").rstrip(".") or "0"

        st.markdown(f'<div class="big">{fmt(amount * u1 / u2)} {short(to)}</div>', unsafe_allow_html=True)
        st.caption(f"1 {short(frm)} = {fmt(u1 / u2)} {short(to)}. Справочный курс Yahoo Finance без комиссий обменников."
                   + ("" if live else f" Цены монет сохранены на {M['built']}."))


def risk_panel(t, d):
    r = df.loc[t]
    color = RISK[r["risk"]]
    vol, exp = float(r["volatility"]), float(r["expected_vol"])
    top = max(float(df["volatility"].max()), exp)
    md(f'<div class="risk" style="background:{color}1a;color:{color}">Риск: {r["risk"]}</div>'
       f'<div class="bar"><em style="left:{exp / top * 100:.0f}%"></em>'
       f'<i style="left:{vol / top * 100:.0f}%;border-color:{color}"></i></div>'
       f'<div class="row"><span>Волатильность в год</span><b>{vol:.0%}</b></div>'
       f'<div class="row"><span>Норма по модели (пунктир)</span><b>{exp:.0%}</b></div>'
       f'<div class="row"><span>Отклонение от нормы</span><b style="color:{DOWN if vol > exp else UP}">'
       f'{(vol - exp) * 100:+.0f} п.п.</b></div>'
       f'<div class="row"><span>Рискованнее, чем</span><b>{(df["volatility"] < vol).mean():.0%} монет</b></div>')
    st.markdown("**Калькулятор риска**")
    amount = st.number_input("Сумма, €", 10, 1_000_000, 1000, 100, key="amount")
    horizon = st.segmented_control("Срок", ["1 день", "7 дней", "30 дней"], default="7 дней",
                                   key="horizon") or "7 дней"
    n = int(horizon.split()[0])
    closes = d["Close"]
    moves = (closes.shift(-n) / closes - 1).dropna()
    if len(moves) < 30:
        st.caption("Мало истории для расчёта.")
        return
    typical = vol * np.sqrt(n / 365)
    var = max(0.0, -float(moves.quantile(0.05)))
    worst = max(0.0, -float(moves.min()))
    md(f'<div class="row"><span>Обычное колебание</span><b>±{amount * typical:,.0f} €</b></div>'
       f'<div class="row"><span>В 5% худших случаев потеря от</span><b style="color:{DOWN}">{amount * var:,.0f} €</b></div>'
       f'<div class="row"><span>Худший случай в истории</span><b style="color:{DOWN}">{amount * worst:,.0f} €</b></div>')
    st.caption("Это статистика прошлого, не прогноз и не инвестиционная рекомендация.")



# ====================== ПОРТФЕЛЬ ======================
def example_portfolio():
    st.query_params["p"] = ",".join(f"{s}:{n}" for s, n in zip(df["sym"].head(3), (0.05, 1, 10)))
    st.session_state.pop("base", None)
    st.session_state.pop("editor", None)


def portfolio_page():
    if "base" not in ss or "editor" not in ss:
        rows = [p.split(":") for p in str(q.get("p", "")).split(",") if ":" in p]
        try:
            start = [(s, float(n)) for s, n in rows if s in BY_SYM]
        except ValueError:
            start = []
        ss.base = pd.DataFrame(start, columns=["Монета", "Количество"])
    left, right = st.columns([1.2, 2.4])
    with left:
        st.markdown("**Мои монеты**")
        edited = st.data_editor(ss.base, num_rows="dynamic", hide_index=True, key="editor", column_config={
            "Монета": st.column_config.SelectboxColumn(options=list(df["sym"]), required=True),
            "Количество": st.column_config.NumberColumn(min_value=0.0, format="%.8g")})
        st.caption("Добавь строку внизу таблицы. Портфель сохраняется в адресе страницы.")
    h = edited.dropna()
    h = h[(h["Количество"] > 0) & h["Монета"].isin(BY_SYM)].groupby("Монета", as_index=False)["Количество"].sum()
    st.query_params["p"] = ",".join(f"{s}:{n:g}" for s, n in zip(h["Монета"], h["Количество"]))
    with right:
        if h.empty:
            st.info("Добавь хотя бы одну монету слева, и здесь появится риск портфеля.")
            st.button("Показать пример", on_click=example_portfolio, key="example")
            return
        h["t"] = h["Монета"].map(BY_SYM)
        h["value"] = h["Количество"] * h["t"].map(last)
        h = h.dropna()
        if h.empty:
            st.warning("Нет цен для этих монет.")
            return
        total = h["value"].sum()
        h["w"] = h["value"] / total
        piv = saved.pivot(index="Date", columns="Ticker", values="Close")[list(h["t"])]
        ret = np.log(piv / piv.shift(1)).dropna()
        cov = ret.cov().to_numpy() * 365
        w = h["w"].to_numpy()
        sigma = float(np.sqrt(w @ cov @ w))
        share = w * (cov @ w) / sigma ** 2
        m1, m2, m3 = st.columns(3)
        m1.metric("Стоимость", f"${money(total)}")
        m2.metric("Волатильность портфеля", f"{sigma:.0%}")
        m3.metric("Потеря за 7 дней (VaR 95%)", f"${money(1.645 * sigma * np.sqrt(7 / 365) * total)}",
                  help="По нормальному приближению. Реальные потери могут быть больше.")
        fig = go.Figure([go.Bar(x=h["Монета"], y=w * 100, name="Доля денег, %", marker_color="#c7d2fe"),
                         go.Bar(x=h["Монета"], y=share * 100, name="Доля риска, %", marker_color=ACC)])
        show(style(fig, 340), "portfolio")
        st.caption(f"Риск посчитан по истории из {len(ret)} дней.")


# ====================== ИССЛЕДОВАНИЕ ======================
def finding(b, p, what):
    if p < 0.05:
        return f"Чем {what}, тем волатильность **{'ниже' if b < 0 else 'выше'}**: связь статистически значима."
    return f"Уверенной связи с признаком «{what} монета» на этих данных **не найдено**."


def research_page():
    st.subheader("Зависит ли риск криптовалюты от её размера и возраста?")
    st.write(f"{M['n']} монет, {M['period_start']} — {M['period_end']}. Волатильность: стандартное отклонение "
             "дневных логарифмических доходностей × √365. Модель: линейная регрессия на log10 капитализации и возраст.")
    m1, m2, m3 = st.columns(3)
    m1.metric("Капитализация ×10", f"{M['b_cap'] * 100:+.1f} п.п.")
    m2.metric("Ещё один год истории", f"{M['b_age'] * 100:+.1f} п.п.")
    m3.metric("Объяснено моделью (R²)", f"{M['r2']:.0%}")
    st.markdown("- " + finding(M["b_cap"], M["p_cap"], "крупнее") + "\n- " + finding(M["b_age"], M["p_age"], "старше"))
    a, b = st.columns([1.5, 1])
    with a:
        fig = px.scatter(df.assign(cap=df["market_cap"], v=df["volatility"] * 100), x="cap", y="v", color="risk",
                         hover_name="name", log_x=True, color_discrete_map=RISK,
                         category_orders={"risk": list(RISK)},
                         labels={"cap": "Капитализация, $", "v": "Волатильность, %", "risk": "Риск"})
        fig.update_traces(marker=dict(size=10, opacity=.85))
        show(style(fig, 400), "scatter")
    with b:
        with st.container(border=True):
            st.markdown("**Проверь модель**")
            cap = st.select_slider("Капитализация, млрд $", [0.1, 1, 10, 100, 1000], value=10, key="sim_cap")
            age = st.slider("Возраст, лет", 1.0, 12.0, 5.0, 0.5, key="sim_age")
            lc = np.log10(cap * 1e9)
            pred = max(0.0, M["const"] + M["b_cap"] * lc + M["b_age"] * age)
            st.metric("Ожидаемая волатильность", f"{pred:.0%}", help="Настоящие монеты отличаются от прогноза.")
            st.caption(f"Типичная погрешность: ±{df['vs_norm'].std() * 100:.0f} п.п.")
            if not df["log_cap"].min() <= lc <= df["log_cap"].max():
                st.caption("⚠️ Такой капитализации нет в выборке, прогноз ненадёжен.")
    if M.get("robust"):
        st.markdown("**Проверки устойчивости**")
        st.dataframe(pd.DataFrame([{"Выборка": k, "Эффект ×10, п.п.": round(v["b_cap"] * 100, 1),
                                    "p-value": round(v["p_cap"], 4), "Монет": v["n"]}
                                   for k, v in M["robust"].items()]), hide_index=True)
    st.markdown("**Ограничения.** Капитализация сегодняшняя, а не на начало периода. В выборке только монеты, "
                "дожившие до сегодня. Возраст считается по первой дате в Yahoo Finance. Связь не доказывает причину "
                "и не предсказывает цену.")



{"Рынок": market_page, "Монета": coin_page, "Сравнение": compare_page, "Портфель": portfolio_page,
 "Конвертер": converter_page, "Исследование": research_page}[page]()

items = "".join(f'<span><b>{df.loc[t, "sym"]}</b> &#36;{price(last(t))} {pct(change(t))}</span>'
                for t in list(dict.fromkeys(ss.watch + list(df.index[:8])))[:9] if pd.notna(last(t)))
status = "🟢 Yahoo Finance" if live else f"🟠 данные на {M['built']}"
st.markdown(f'<div class="foot"><span>{status}</span>{items}<span style="margin-left:auto;color:#8b92a3">'
            'Не инвестиционная рекомендация · CoinGecko</span></div>', unsafe_allow_html=True)
