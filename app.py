import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
import yfinance as yf
from plotly.subplots import make_subplots

st.set_page_config(page_title="VOLA · риск криптовалют", page_icon="📈", layout="wide")

UP, DOWN, ACC, TEXT, MUTED, LINE = "#0a9d6e", "#e0324b", "#4c6fff", "#111827", "#6b7280", "#e8eaf0"
RISK = {"Низкий": "#0a9d6e", "Средний": "#b7860b", "Высокий": "#e8710a", "Очень высокий": "#e0324b"}
PAGES = ["Рынок", "Монета", "Портфель", "Исследование"]

st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Geist:wght@400;500;600;700&display=swap');
.stApp { background:#f7f8fa; color:#111827; font-family:'Geist',system-ui,sans-serif; }
.block-container { padding-top:1rem; max-width:1440px; }
header[data-testid="stHeader"] { background:transparent; } footer, #MainMenu { visibility:hidden; }
.logo { font-weight:700; font-size:1.55rem; letter-spacing:-.04em; padding-top:.15rem; }
.logo span { color:#4c6fff; }
.ticker { display:flex; gap:22px; flex-wrap:wrap; padding:7px 2px; border-top:1px solid #e8eaf0; border-bottom:1px solid #e8eaf0;
  margin:2px 0 14px; font-size:.86rem; font-variant-numeric:tabular-nums; color:#374151; }
.ticker b { color:#111827; margin-right:4px; } .up { color:#0a9d6e; } .down { color:#e0324b; }
.stats { display:flex; flex-wrap:wrap; align-items:center; gap:28px; background:#fff; border:1px solid #e8eaf0; border-radius:14px;
  padding:12px 18px; margin-bottom:10px; font-variant-numeric:tabular-nums; }
.stats img { width:38px; height:38px; border-radius:50%; }
.stats small { display:block; color:#6b7280; font-size:.74rem; } .stats strong { font-size:1rem; font-weight:600; }
.stats .price { font-size:1.55rem; font-weight:700; letter-spacing:-.03em; }
.risk { display:inline-block; padding:3px 12px; border-radius:999px; font-weight:600; font-size:.9rem; }
.row { display:flex; justify-content:space-between; gap:10px; padding:8px 0; border-bottom:1px solid #f0f1f5; font-size:.9rem; }
.row span { color:#6b7280; } .row b { font-variant-numeric:tabular-nums; }
.bar { position:relative; height:8px; border-radius:6px; margin:12px 0 6px;
  background:linear-gradient(90deg,#0a9d6e55,#b7860b55,#e8710a55,#e0324b66); }
.bar i { position:absolute; top:-4px; width:16px; height:16px; border-radius:50%; background:#fff; border:4px solid; transform:translateX(-50%); }
.bar em { position:absolute; top:-6px; height:20px; border-left:2px dashed #111827; }
div[data-testid="stMetric"], div[data-testid="stPlotlyChart"], div[data-testid="stDataFrame"] {
  background:#fff; border:1px solid #e8eaf0; border-radius:14px; }
div[data-testid="stMetric"] { padding:10px 16px; } div[data-testid="stPlotlyChart"] { padding:6px; }
div[data-testid="stDataFrame"] { overflow:hidden; }
button { transition:transform .1s ease, background-color .15s ease, border-color .15s ease; }
button:active { transform:scale(.96); }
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


# ---------- состояние: монета, страница, избранное (сохраняются в адресе) ----------
q = st.query_params
ss = st.session_state
if "watch" not in ss:
    ss.watch = [BY_SYM[s] for s in str(q.get("w", "BTC,ETH,SOL")).split(",") if s in BY_SYM]
if "coin" not in ss:
    ss.coin = BY_SYM.get(str(q.get("c", "")), df.index[0])
if "page" not in ss:
    ss.page = "Монета" if q.get("c") else "Рынок"
if "goto" in ss:
    ss.coin, ss.page = ss.pop("goto"), "Монета"


def to_coin():
    ss.page = "Монета"


def toggle_star():
    ss.watch = [t for t in ss.watch if t != ss.coin] if ss.coin in ss.watch else ss.watch + [ss.coin]
    st.query_params["w"] = ",".join(df.loc[t, "sym"] for t in ss.watch)


# ---------- верхняя панель ----------
a, b, c = st.columns([1, 3.2, 2], vertical_alignment="center")
with a:
    md('<div class="logo">VO<span>LA</span></div>')
with b:
    page = st.segmented_control("Раздел", PAGES, key="page", label_visibility="collapsed") or "Рынок"
with c:
    st.selectbox("Поиск монеты", list(df.index), key="coin", on_change=to_coin, label_visibility="collapsed",
                 format_func=lambda t: f"{df.loc[t, 'sym']} · {df.loc[t, 'name']}")

close, volume, live = market(tuple(df.index))


def change(t, days=1):
    if t not in close.columns:
        return np.nan
    s = close[t].dropna()
    return (s.iloc[-1] / s.iloc[-1 - days] - 1) * 100 if len(s) > days else np.nan


def last(t):
    s = close[t].dropna() if t in close.columns else pd.Series(dtype=float)
    return float(s.iloc[-1]) if len(s) else np.nan


items = []
for t in list(dict.fromkeys(ss.watch + list(df.index[:6])))[:8]:
    ch = change(t)
    if pd.notna(ch):
        items.append(f'<span><b>{df.loc[t, "sym"]}</b>&#36;{price(last(t))} '
                     f'<span class="{"up" if ch >= 0 else "down"}">{ch:+.2f}%</span></span>')
status = "🟢 Yahoo Finance" if live else f"🟠 сохранённые данные на {M['built']}"
md(f'<div class="ticker">{"".join(items)}<span style="margin-left:auto">{status}</span></div>')


# ====================== РЫНОК ======================
def market_page():
    med = hist.median(axis=1).dropna()
    index = (med <= med.iloc[-1]).mean() * 100
    day = pd.Series({t: change(t) for t in df.index}).dropna()
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Индекс волатильности", f"{index:.0f} / 100",
              help="Насколько беспокоен рынок сейчас по сравнению со своей историей.")
    m2.metric("Медианная волатильность", f"{df['volatility'].median():.0%}")
    m3.metric("Растут за 24 часа", f"{int((day > 0).sum())} из {len(day)}")
    m4.metric("Эффект капитализации ×10", f"{M['b_cap'] * 100:+.1f} п.п.",
              help="Изменение годовой волатильности при росте капитализации в 10 раз (по модели).")

    f1, f2 = st.columns([4, 1.4])
    flt = f1.segmented_control("Фильтр", ["Все", "Избранное", "Растут", "Падают", "Спокойные", "Рискованные"],
                               default="Все", key="flt", label_visibility="collapsed") or "Все"
    per = f2.segmented_control("Период", ["24ч", "7д", "30д"], default="24ч", key="per",
                               label_visibility="collapsed") or "24ч"
    days = {"24ч": 1, "7д": 7, "30д": 30}[per]
    ch = pd.Series({t: change(t, days) for t in df.index})
    d = df
    if flt == "Избранное":
        d = df[df.index.isin(ss.watch)]
    elif flt == "Растут":
        d = df.loc[ch[ch > 0].sort_values(ascending=False).index]
    elif flt == "Падают":
        d = df.loc[ch[ch < 0].sort_values().index]
    elif flt == "Спокойные":
        d = df[df["risk"] == "Низкий"].sort_values("volatility")
    elif flt == "Рискованные":
        d = df[df["risk"] == "Очень высокий"].sort_values("volatility", ascending=False)
    if d.empty:
        st.info("Здесь пока пусто. Открой монету и добавь её в избранное звёздочкой.")
        return
    order = list(d.index)
    table = pd.DataFrame({
        " ": d["image"].where(d["image"].astype(str).str.startswith("http"), None),
        "Монета": d["sym"] + "  " + d["name"],
        "30 дней": [close[t].dropna().tail(30).tolist() if t in close.columns else [] for t in order],
        "Цена, $": [last(t) for t in order],
        f"Изм. {per}": ch.reindex(order),
        "Капитализация": d["market_cap"].map(money),
        "Объём 24ч": [money(volume[t].dropna().iloc[-1]) if t in volume.columns and volume[t].notna().any()
                      else "—" for t in order],
        "Волатильность": d["volatility"] * 100,
        "К норме, п.п.": d["vs_norm"] * 100,
        "Риск": d["risk"],
    })
    sty = (table.style
           .map(lambda v: f"color:{UP}" if v >= 0 else f"color:{DOWN}", subset=[f"Изм. {per}"])
           .map(lambda v: f"color:{DOWN}" if v > 0 else f"color:{UP}", subset=["К норме, п.п."])
           .map(lambda v: f"color:{RISK[v]};font-weight:600", subset=["Риск"])
           .format({"Цена, $": price, f"Изм. {per}": "{:+.2f}%", "К норме, п.п.": "{:+.0f}"}, na_rep="—"))
    ev = st.dataframe(sty, hide_index=True, height=600, row_height=48, on_select="rerun",
                      selection_mode="single-row", key=f"table_{flt}_{per}",
                      column_config={
                          " ": st.column_config.ImageColumn(" ", width="small"),
                          "Монета": st.column_config.TextColumn(width="medium"),
                          "30 дней": st.column_config.LineChartColumn(width="small", color="auto"),
                          "Волатильность": st.column_config.ProgressColumn(
                              min_value=0, max_value=float(max(150, df["volatility"].max() * 100)), format="%.0f%%"),
                      })
    st.caption("Нажми на строку (галочка слева), чтобы открыть монету.")
    if ev and ev.selection.rows:
        ss.goto = order[ev.selection.rows[0]]
        del ss[f"table_{flt}_{per}"]
        st.rerun()


# ====================== МОНЕТА ======================
PERIODS = {"1Д": ("15m", 2, 1, None), "1Н": ("1h", 12, 7, None), "1М": ("1h", 50, 30, "4h"),
           "3М": ("1d", 1355, 91, None), "1Г": ("1d", 1355, 365, None), "3Г": ("1d", 1355, 1095, None)}


def chart(t, ctype, period, inds):
    interval, fetch_days, show_days, rule = PERIODS[period]
    d = candles(t, interval, fetch_days, rule)
    if d is None:
        if interval != "1d":
            st.info("Внутридневные данные сейчас недоступны. Выбери период 3М, 1Г или 3Г.")
            return
        d = saved[saved["Ticker"] == t].drop(columns="Ticker").reset_index(drop=True)
        st.caption(f"Показаны сохранённые данные на {M['built']}.")
    if len(d) < 5:
        st.warning("Для этой монеты нет данных графика.")
        return
    full = d["Close"]
    start = d["Date"].iloc[-1] - pd.Timedelta(days=show_days)
    mask = d["Date"] >= start
    v = d[mask]
    panels = [p for p in ("RSI", "Волатильность") if p in inds]
    fig = make_subplots(rows=1 + len(panels), cols=1, shared_xaxes=True, vertical_spacing=0.03,
                        row_heights=[1] + [0.27] * len(panels),
                        specs=[[{"secondary_y": True}]] + [[{}] for _ in panels])
    if ctype == "Свечи":
        fig.add_trace(go.Candlestick(x=v["Date"], open=v["Open"], high=v["High"], low=v["Low"], close=v["Close"],
                                     increasing=dict(line=dict(color=UP, width=1), fillcolor=UP),
                                     decreasing=dict(line=dict(color=DOWN, width=1), fillcolor=DOWN),
                                     name="Цена", showlegend=False), row=1, col=1)
    else:
        fig.add_trace(go.Scatter(x=v["Date"], y=v["Close"], line=dict(color=ACC, width=2), name="Цена",
                                 showlegend=False), row=1, col=1)

    def line(y, name, color, row=1):
        fig.add_trace(go.Scatter(x=v["Date"], y=y[mask], name=name, line=dict(color=color, width=1.2)),
                      row=row, col=1)

    if "MA" in inds:
        for w, col in ((7, "#d99a00"), (25, "#c026d3"), (99, "#6d4aff")):
            line(full.rolling(w).mean(), f"MA {w}", col)
    if "Боллинджер" in inds:
        mid, sd = full.rolling(20).mean(), full.rolling(20).std()
        line(mid + 2 * sd, "BB верх", "#94a3b8")
        line(mid - 2 * sd, "BB низ", "#94a3b8")
    if "Объём" in inds and v["Volume"].sum() > 0:
        fig.add_trace(go.Bar(x=v["Date"], y=v["Volume"], name="Объём", opacity=0.3, showlegend=False,
                             marker_color=np.where(v["Close"] >= v["Open"], UP, DOWN).tolist()),
                      row=1, col=1, secondary_y=True)
        fig.update_yaxes(range=[0, float(v["Volume"].max()) * 4.5], row=1, col=1, secondary_y=True)
    fig.update_yaxes(showgrid=False, showticklabels=False, row=1, col=1, secondary_y=True)
    for i, p in enumerate(panels, start=2):
        if p == "RSI":
            diff = full.diff()
            gain = diff.clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean()
            loss = (-diff.clip(upper=0)).ewm(alpha=1 / 14, adjust=False).mean()
            line(100 - 100 / (1 + gain / loss.replace(0, np.nan)), "RSI", "#6d4aff", i)
            fig.add_hline(y=70, line_dash="dot", line_color=DOWN, row=i, col=1)
            fig.add_hline(y=30, line_dash="dot", line_color=UP, row=i, col=1)
        else:
            per_year = {"15m": 96 * 365, "1h": 6 * 365 if rule else 24 * 365, "1d": 365}[interval]
            line(np.log(full / full.shift(1)).rolling(30).std() * np.sqrt(per_year) * 100,
                 "Волатильность 30 свечей, %", ACC, i)
    style(fig, 560 + 130 * len(panels))
    lp = float(v["Close"].iloc[-1])
    color = UP if lp >= v["Open"].iloc[-1] else DOWN
    fig.add_hline(y=lp, line=dict(color=color, width=1, dash="dot"), row=1, col=1)
    fig.add_annotation(xref="paper", yref="y", x=1, y=lp, xanchor="left", showarrow=False, text=price(lp),
                       bgcolor=color, font=dict(color="#fff", size=11))
    fig.update_layout(hovermode="x unified", dragmode="pan", margin=dict(r=72))
    fig.update_xaxes(rangeslider_visible=False, showspikes=True, spikemode="across", spikedash="dot",
                     spikecolor="#9ca3af", spikethickness=1)
    fig.update_yaxes(side="right", row=1, col=1, secondary_y=False)
    show(fig, "price_chart", tools=True)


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


def coin_page():
    t = ss.coin
    r = df.loc[t]
    st.query_params["c"] = r["sym"]
    ch = change(t)
    vol_now = volume[t].dropna().iloc[-1] if t in volume.columns and volume[t].notna().any() else np.nan
    img = f'<img src="{r["image"]}">' if str(r["image"]).startswith("http") else ""
    cls = "up" if pd.notna(ch) and ch >= 0 else "down"
    head, star = st.columns([8, 1.2], vertical_alignment="center")
    with head:
        md(f'<div class="stats">{img}<div><strong>{r["sym"]}</strong><small>{r["name"]}</small></div>'
           f'<div class="price">&#36;{price(last(t)) if pd.notna(last(t)) else "—"}</div>'
           f'<div><small>24 часа</small><strong class="{cls}">{ch:+.2f}%</strong></div>'
           f'<div><small>Капитализация</small><strong>&#36;{money(r["market_cap"])}</strong></div>'
           f'<div><small>Объём 24ч</small><strong>{"—" if pd.isna(vol_now) else "&#36;" + money(vol_now)}</strong></div>'
           f'<div><small>Волатильность</small><strong>{r["volatility"]:.0%}</strong></div>'
           f'<div><small>История</small><strong>{r["age_years"]:.1f} лет</strong></div></div>')
    star.button("★ В избранном" if t in ss.watch else "☆ В избранное", on_click=toggle_star, key="star",
                width="stretch")

    daily = candles(t, "1d", 1355)
    if daily is None:
        daily = saved[saved["Ticker"] == t].drop(columns="Ticker").reset_index(drop=True)
    left, right = st.columns([3.3, 1.1])
    with left:
        c1, c2, c3 = st.columns([2.2, 1.2, 3])
        period = c1.segmented_control("Период", list(PERIODS), default="3Г", key="period",
                                      label_visibility="collapsed") or "3Г"
        ctype = c2.segmented_control("Тип", ["Свечи", "Линия"], default="Свечи", key="ctype",
                                     label_visibility="collapsed") or "Свечи"
        inds = c3.pills("Индикаторы", ["MA", "Боллинджер", "Объём", "RSI", "Волатильность"],
                        selection_mode="multi", default=["MA", "Объём"], key="inds", label_visibility="collapsed")
        chart(t, ctype, period, inds or [])
    with right:
        with st.container(border=True):
            risk_panel(t, daily)

    t1, t2, t3 = st.tabs(["История волатильности", "Просадки", "Монеты похожего размера"])
    with t1:
        if t in hist.columns:
            fig = go.Figure(go.Scatter(x=hist.index, y=hist[t] * 100, line=dict(color=ACC, width=2),
                                       fill="tozeroy", fillcolor="rgba(76,111,255,.08)", name=r["sym"]))
            if t != "BTC-USD" and "BTC-USD" in hist.columns:
                fig.add_trace(go.Scatter(x=hist.index, y=hist["BTC-USD"] * 100, name="BTC",
                                         line=dict(color="#f59e0b", width=1.3)))
            fig.add_hline(y=r["expected_vol"] * 100, line_dash="dash", line_color=MUTED,
                          annotation_text="норма по модели")
            show(style(fig, 320), "vol_hist")
    with t2:
        dd = (daily["Close"] / daily["Close"].cummax() - 1) * 100
        fig = go.Figure(go.Scatter(x=daily["Date"], y=dd, fill="tozeroy", line=dict(color=DOWN, width=1.3),
                                   fillcolor="rgba(224,50,75,.1)", name="Просадка, %"))
        show(style(fig, 320), "drawdown")
        st.caption(f"Самое глубокое падение от максимума за показанную историю: {dd.min():.0f}%.")
    with t3:
        near = (df["log_cap"] - r["log_cap"]).abs().nsmallest(7).index
        st.dataframe(pd.DataFrame({
            "Монета": df.loc[near, "sym"], "Капитализация": df.loc[near, "market_cap"].map(money),
            "Волатильность": (df.loc[near, "volatility"] * 100).round(0).astype(int).astype(str) + "%",
            "Риск": df.loc[near, "risk"]}), hide_index=True)


# ====================== ПОРТФЕЛЬ ======================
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


{"Рынок": market_page, "Монета": coin_page, "Портфель": portfolio_page, "Исследование": research_page}[page]()
st.caption("VOLA · образовательный проект, не инвестиционная рекомендация. Данные: Yahoo Finance, CoinGecko.")
