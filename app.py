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
HEATMAP = r"""<!doctype html><html><head><meta charset="utf-8">
<script src="https://cdn.jsdelivr.net/npm/lightweight-charts@4.2.3/dist/lightweight-charts.standalone.production.js"></script>
<style>
*{box-sizing:border-box} body{margin:0;font-family:Geist,system-ui,sans-serif;color:#1b2233}
#wrap{position:relative;height:648px;background:#fff;border:1px solid #eaecf2;border-radius:14px;overflow:hidden}
#map{position:absolute;inset:6px}
.t{position:absolute;border:2px solid #fff;border-radius:8px;overflow:hidden;cursor:pointer;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;line-height:1.25;transition:filter .15s,transform .15s}
.t:hover{filter:brightness(.95);transform:scale(1.015);z-index:2;box-shadow:0 6px 18px rgba(20,30,60,.2)}
.t img{border-radius:50%;background:#fff;margin-bottom:3px}
#veil{position:absolute;inset:0;background:rgba(27,34,51,.35);display:none;align-items:center;justify-content:center;z-index:10}
#card{background:#fff;border-radius:16px;width:min(760px,94%);padding:16px 18px;box-shadow:0 20px 60px rgba(20,30,60,.3);animation:pop .2s ease-out}
@keyframes pop{from{opacity:0;transform:scale(.94)}}
.head{display:flex;gap:12px;align-items:center} .head img{width:44px;height:44px;border-radius:50%} .head h3{margin:0;font-size:18px} .head small{color:#6b7385}
.price{margin-left:auto;text-align:right;font-size:22px;font-weight:700} .price div{font-size:13px;font-weight:600}
.stats{display:flex;flex-wrap:wrap;gap:8px;margin:12px 0} .s{background:#f6f7fb;border-radius:10px;padding:7px 12px;font-size:13px;font-weight:600} .s span{display:block;color:#6b7385;font-size:11px;font-weight:500}
button{border:0;background:transparent;font:500 12px system-ui;padding:6px 10px;border-radius:7px;cursor:pointer;color:#5b6377} button:hover{background:#f0f2f8} button.on{background:#e5eaff;color:#3b5bdb}
#x{font-size:18px;margin-left:8px} #c{height:330px}
</style></head><body><div id="wrap"><div id="map"></div><div id="veil"><div id="card"></div></div></div>
<script>
const D=__DATA__, $=id=>document.getElementById(id), UP='#0ca678', DN='#f03e5c';
const pc=v=>v===null?'—':(v>=0?'+':'')+v.toFixed(2)+'%';
const color=v=>{if(v===null)return'#eef0f5';const k=Math.min(1,Math.abs(v)/D.scale),to=v>=0?[12,166,120]:[240,62,92];return`rgb(${to.map(c=>Math.round(241+(c-241)*(.12+.88*k))).join(',')})`;};
function layout(items,x,y,w,h){ if(!items.length)return; if(items.length===1){tile(items[0],x,y,w,h);return;}
 const total=items.reduce((a,b)=>a+b.size,0); let s=0,i=0; while(i<items.length-1&&s+items[i].size/2<total/2){s+=items[i].size;i++;} if(i===0){s=items[0].size;i=1;}
 const k=s/total; if(w>=h){layout(items.slice(0,i),x,y,w*k,h);layout(items.slice(i),x+w*k,y,w*(1-k),h);}else{layout(items.slice(0,i),x,y,w,h*k);layout(items.slice(i),x,y+h*k,w,h*(1-k));}}
function tile(c,x,y,w,h){const d=document.createElement('div');d.className='t';Object.assign(d.style,{left:x+'px',top:y+'px',width:w+'px',height:h+'px',background:color(c.ch)});
 const m=Math.min(w,h), strong=c.ch!==null&&Math.abs(c.ch)>D.scale*.6; if(strong)d.style.color='#fff'; d.title=`${c.name}: ${pc(c.ch)}`;
 let html=''; if(c.img&&m>44)html+=`<img src="${c.img}" width="${Math.min(46,m*.34)}" height="${Math.min(46,m*.34)}" onerror="this.remove()">`;
 if(m>26)html+=`<b style="font-size:${Math.max(9,Math.min(20,m*.16))}px">${c.sym}</b>`; if(m>40)html+=`<span style="font-size:${Math.max(9,Math.min(14,m*.11))}px">${pc(c.ch)}</span>`;
 d.innerHTML=html;d.onclick=()=>open(c);$('map').appendChild(d);}
function draw(){$('map').innerHTML='';layout(D.coins,0,0,$('map').clientWidth,$('map').clientHeight);}
let chart=null;
function close(){$('veil').style.display='none';if(chart){chart.remove();chart=null;}}
function open(c){close();$('veil').style.display='flex';
 $('card').innerHTML=`<div class="head">${c.img?`<img src="${c.img}" onerror="this.remove()">`:''}<div><h3>${c.sym}</h3><small>${c.name}</small></div><div class="price">$${c.price}<div style="color:${(c.d1??0)>=0?UP:DN}">${pc(c.d1)} за 24ч</div></div><button id="x" title="Закрыть (Esc)">✕</button></div>
 <div class="stats">${c.stats.map(s=>`<div class="s"><span>${s[0]}</span>${s[1]}</div>`).join('')}</div><div id="rg"></div><div id="c"></div>`;
 $('x').onclick=close;
 if(!window.LightweightCharts){$('c').textContent='Библиотека графика не загрузилась.';return;}
 chart=LightweightCharts.createChart($('c'),{autoSize:true,layout:{textColor:'#6b7385'},grid:{vertLines:{color:'#f3f4f8'},horzLines:{color:'#f3f4f8'}},rightPriceScale:{borderVisible:false},timeScale:{borderVisible:false}});
 const s=chart.addCandlestickSeries({upColor:UP,downColor:DN,wickUpColor:UP,wickDownColor:DN,borderVisible:false,priceFormat:{type:'price',precision:c.prec,minMove:Math.pow(10,-c.prec)}});
 s.setData(c.k.map(r=>({time:r[0],open:r[1],high:r[2],low:r[3],close:r[4]})));
 const n=c.k.length, bs=[];[['1М',30],['3М',91],['6М',182]].forEach(([l,d])=>{const b=document.createElement('button');b.textContent=l;b.onclick=()=>{bs.forEach(z=>z.classList.remove('on'));b.classList.add('on');if(n>d)chart.timeScale().setVisibleLogicalRange({from:n-d,to:n});else chart.timeScale().fitContent();};$('rg').appendChild(b);bs.push(b);});bs[1].click();}
$('veil').onclick=e=>{if(e.target===$('veil'))close();}; document.addEventListener('keydown',e=>{if(e.key==='Escape')close();});
window.addEventListener('resize',draw); draw();
</script></body></html>
"""


@st.cache_data(ttl=600, show_spinner=False)
def map_history(tickers):
    """Дневные свечи за полгода по всем монетам для всплывающих графиков."""
    d = None
    try:
        d = yf.download(list(tickers), period="6mo", interval="1d", auto_adjust=True, progress=False)
        if d is None or len(d) < 30:
            d = None
    except Exception:
        d = None
    out = {}
    for t in tickers:
        x = None
        if d is not None and t in d["Close"].columns:
            x = d.xs(t, axis=1, level=1)[["Open", "High", "Low", "Close"]].dropna()
        if x is None or len(x) < 5:
            x = saved[saved["Ticker"] == t].set_index("Date")[["Open", "High", "Low", "Close"]].tail(182)
        out[t] = [[pd.Timestamp(i).strftime("%Y-%m-%d")] + [float(f"{v:.7g}") for v in row]
                  for i, row in zip(x.index, x.to_numpy())]
    return out


def heatmap(names, ch, days, per):
    hist_k = map_history(tuple(df.index))
    num = lambda v: None if pd.isna(v) else round(float(v), 2)
    coins = []
    for t in sorted(names, key=lambda x: -df.loc[x, "market_cap"]):
        r, p, v = df.loc[t], last(t), vol24(t)
        coins.append({"sym": r["sym"], "name": r["name"], "img": r["image"] if has_logo(t) else "",
                      "size": float(np.sqrt(r["market_cap"])), "ch": num(ch[t]), "d1": num(change(t)),
                      "price": "—" if pd.isna(p) else price(p), "prec": 2 if p >= 1 else (4 if p >= 0.01 else 8),
                      "k": hist_k[t],
                      "stats": [["7 дней", "—" if pd.isna(change(t, 7)) else f"{change(t, 7):+.1f}%"],
                                ["30 дней", "—" if pd.isna(change(t, 30)) else f"{change(t, 30):+.1f}%"],
                                ["Капитализация", "$" + money(r["market_cap"])],
                                ["Объём 24ч", "—" if pd.isna(v) else "$" + money(v)],
                                ["Волатильность", f"{r['volatility']:.0%}"],
                                ["Норма по модели", f"{r['expected_vol']:.0%}"], ["Риск", r["risk"]]]})
    data = json.dumps({"coins": coins, "scale": {1: 5, 7: 12, 30: 25}[days]}).replace("</", "<\\/")
    st.iframe(HEATMAP.replace("__DATA__", data), height=652)
    st.caption(f"Нажми на монету, чтобы открыть её график. Цвет: изменение цены за {per}, площадь растёт с капитализацией.")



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
        heatmap(names, ch, days, per)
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
TERMINAL = r"""<!doctype html><html><head><meta charset="utf-8">
<script src="https://cdn.jsdelivr.net/npm/lightweight-charts@4.2.3/dist/lightweight-charts.standalone.production.js"></script>
<style>
*{box-sizing:border-box} body{margin:0;font-family:Geist,system-ui,sans-serif;--bg:#fff;--fg:#1b2233;--mut:#6b7385;--ln:#eaecf2;--hov:#f0f2f8}
body.dark{--bg:#131722;--fg:#d6d9e0;--mut:#8b91a3;--ln:#2a2e39;--hov:#232734}
#box{height:828px;display:flex;flex-direction:column;border:1px solid var(--ln);border-radius:14px;overflow:hidden;background:var(--bg);color:var(--fg)}
.bar{display:flex;align-items:center;gap:2px;padding:4px 6px;border-bottom:1px solid var(--ln);flex:none;white-space:nowrap}
#bottom{border:0;border-top:1px solid var(--ln);overflow-x:auto}
button{border:0;background:transparent;color:var(--fg);font:500 12px Geist,system-ui;padding:6px 8px;border-radius:7px;cursor:pointer;display:inline-flex;align-items:center;gap:5px}
button:hover{background:var(--hov)} button.on{background:#e5eaff;color:#3b5bdb} button:active{transform:scale(.94)} button:disabled{opacity:.35;cursor:default}
.sep{width:1px;height:20px;background:var(--ln);margin:0 5px;flex:none} .grow{flex:1}
#mid{flex:1;display:flex;min-height:0}
#tools{width:42px;flex:none;border-right:1px solid var(--ln);display:flex;flex-direction:column;align-items:center;gap:1px;padding:5px 0;overflow-y:auto}
#tools button{padding:5px} #tools hr{width:24px;border:0;border-top:1px solid var(--ln);margin:3px 0}
svg{width:19px;height:19px;fill:none;stroke:currentColor;stroke-width:1.5;stroke-linecap:round;stroke-linejoin:round}
#charts{flex:1;display:flex;flex-direction:column;min-width:0}
#main{flex:1;position:relative;min-height:0} #c,#cv{position:absolute;inset:0} #cv{z-index:3;pointer-events:none;width:100%;height:100%} #cv.draw{pointer-events:auto;cursor:crosshair}
#rsi,#macd{height:130px;flex:none;border-top:1px solid var(--ln);display:none}
#legend{position:absolute;left:10px;top:6px;z-index:4;font-size:12px;pointer-events:none;line-height:1.6;font-variant-numeric:tabular-nums}
.pop{position:absolute;z-index:20;color:var(--fg);background:var(--bg);border:1px solid var(--ln);border-radius:12px;box-shadow:0 10px 30px rgba(20,30,60,.18);padding:6px;display:none;min-width:220px}
.pop label,.pop .it{display:flex;justify-content:space-between;gap:18px;align-items:center;padding:7px 10px;border-radius:8px;font-size:13px;cursor:pointer}
.pop label:hover,.pop .it:hover{background:var(--hov)} .pop small{color:var(--mut)}
#toast{position:absolute;left:50%;bottom:48px;transform:translateX(-50%);background:#1b2233;color:#fff;font-size:12px;padding:7px 14px;border-radius:999px;z-index:30;display:none;white-space:nowrap}
#clock{color:var(--mut);font-size:12px;padding:0 8px;font-variant-numeric:tabular-nums}
#err{padding:30px;color:#6b7385}
body.dark select,body.dark select option{background:#131722;color:#d6d9e0}
</style></head><body>
<div id="box">
 <div class="bar" id="top"></div>
 <div id="mid"><div id="tools"></div><div id="charts"><div id="main"><div id="c"></div><canvas id="cv"></canvas><div id="legend"></div><div id="toast"></div></div><div id="rsi"></div><div id="macd"></div></div></div>
 <div class="bar" id="bottom"></div>
</div>
<div class="pop" id="menu"></div><div class="pop" id="inds"></div>
<script>
const D = __DATA__;
(function(){
if(!window.LightweightCharts){document.getElementById('box').innerHTML='<div id="err">Библиотека графика не загрузилась. Проверь интернет и обнови страницу.</div>';return;}
const $=id=>document.getElementById(id), N=D.t.length, UP='#0ca678', DN='#f03e5c';
const store={get(k,d){try{return JSON.parse(localStorage.getItem(k))??d}catch(e){return d}},set(k,v){try{localStorage.setItem(k,JSON.stringify(v))}catch(e){}}};
let S=Object.assign({type:'candle',ma:true,ema:false,bb:false,vol:true,rsi:false,macd:false,cmp:false,log:false,pct:false,dark:false,grid:true,tools:true,magnet:false},store.get('vola_chart2',{}));
S.range=D.range;
const key='vola_draw_'+D.sym; let shapes=store.get(key,[]), undo=[], redo=[], tool='cursor', draft=null, sel=-1, drag=null, hidden=false, locked=false, replay=null, timer=null;
const ch=LightweightCharts.createChart($('c'),{autoSize:true,crosshair:{mode:0},rightPriceScale:{minimumWidth:76},timeScale:{timeVisible:D.intraday,rightOffset:6}});
const rc=LightweightCharts.createChart($('rsi'),{autoSize:true,crosshair:{mode:0},rightPriceScale:{minimumWidth:76},timeScale:{visible:false,rightOffset:6}});
const mc=LightweightCharts.createChart($('macd'),{autoSize:true,crosshair:{mode:0},rightPriceScale:{minimumWidth:76},timeScale:{visible:false,rightOffset:6}});
const pf={type:'price',precision:D.prec,minMove:Math.pow(10,-D.prec)};
const main={candle:ch.addCandlestickSeries({upColor:UP,downColor:DN,wickUpColor:UP,wickDownColor:DN,borderVisible:false,priceFormat:pf}),
 hollow:ch.addCandlestickSeries({upColor:'rgba(0,0,0,0)',downColor:DN,borderUpColor:UP,borderDownColor:DN,wickUpColor:UP,wickDownColor:DN,priceFormat:pf}),
 bar:ch.addBarSeries({upColor:UP,downColor:DN,priceFormat:pf}),
 line:ch.addLineSeries({color:'#4c6ef5',lineWidth:2,priceFormat:pf}),
 area:ch.addAreaSeries({lineColor:'#4c6ef5',topColor:'rgba(76,110,245,.25)',bottomColor:'rgba(76,110,245,0)',lineWidth:2,priceFormat:pf})};
const vol=ch.addHistogramSeries({priceScaleId:'v',priceFormat:{type:'volume'},lastValueVisible:false,priceLineVisible:false});
ch.priceScale('v').applyOptions({scaleMargins:{top:.83,bottom:0}});
const thin=(c,color,extra={})=>c.addLineSeries(Object.assign({color,lineWidth:1,priceLineVisible:false,lastValueVisible:false,crosshairMarkerVisible:false,priceFormat:pf},extra));
const ema=(a,n)=>{const k=2/(n+1);let p=a[0];return a.map(v=>p=v*k+p*(1-k));};
const sma=(a,n)=>a.map((v,i)=>i<n-1?null:a.slice(i-n+1,i+1).reduce((x,y)=>x+y,0)/n);
const sm=sma(D.c,20), sd=D.c.map((v,i)=>i<19?null:Math.sqrt(D.c.slice(i-19,i+1).reduce((x,y)=>x+(y-sm[i])**2,0)/20));
const e12=ema(D.c,12), e26=ema(D.c,26), mcd=e12.map((v,i)=>v-e26[i]), sig=ema(mcd,9);
const ind={ma:[['MA 7',sma(D.c,7),'#e8a100'],['MA 25',sma(D.c,25),'#c026d3'],['MA 99',sma(D.c,99),'#7048e8']],
 ema:[['EMA 20',ema(D.c,20),'#0891b2'],['EMA 50',ema(D.c,50),'#ea580c']],
 bb:[['BB верх',sm.map((v,i)=>v===null?null:v+2*sd[i]),'#94a3b8'],['BB середина',sm,'#cbd5e1'],['BB низ',sm.map((v,i)=>v===null?null:v-2*sd[i]),'#94a3b8']]};
const lines={}; for(const k in ind) lines[k]=ind[k].map(x=>thin(ch,x[2]));
const cmp=thin(ch,'#f59f00',{lineWidth:2,title:'BTC в масштабе'});
const rsiS=thin(rc,'#7048e8',{lineWidth:1.5,lastValueVisible:true,title:'RSI',priceFormat:{type:'price',precision:0,minMove:1}});
[70,30].forEach(p=>rsiS.createPriceLine({price:p,color:'#cbd0dc',lineStyle:2,lineWidth:1,axisLabelVisible:false}));
const mh=mc.addHistogramSeries({priceFormat:pf,lastValueVisible:false,priceLineVisible:false}), ml=thin(mc,'#4c6ef5',{title:'MACD'}), ms=thin(mc,'#f59f00');
function feed(){ const n=replay===null?N:replay, T=D.t.slice(0,n);
 const bars=T.map((t,i)=>({time:t,open:D.o[i],high:D.h[i],low:D.l[i],close:D.c[i]})), cl=T.map((t,i)=>({time:t,value:D.c[i]}));
 ['candle','hollow','bar'].forEach(k=>main[k].setData(bars)); main.line.setData(cl); main.area.setData(cl);
 vol.setData(T.map((t,i)=>({time:t,value:D.v[i],color:D.c[i]>=D.o[i]?'rgba(12,166,120,.35)':'rgba(240,62,92,.35)'})));
 const pts=a=>T.map((t,i)=>a[i]===null?{time:t}:{time:t,value:a[i]});
 for(const k in ind) ind[k].forEach((x,j)=>lines[k][j].setData(pts(x[1])));
 let scale=null; cmp.setData(D.btc?T.map((t,i)=>{const b=D.btc[i]; if(b===null)return{time:t}; if(scale===null)scale=D.c[i]/b; return{time:t,value:b*scale};}):[]);
 const diff=D.c.map((v,i)=>i?v-D.c[i-1]:0); let g=0,l=0; rsiS.setData(T.map((t,i)=>{g+=(Math.max(diff[i],0)-g)/14; l+=(Math.max(-diff[i],0)-l)/14; return i<14?{time:t}:{time:t,value:l?100-100/(1+g/l):100};}));
 mh.setData(T.map((t,i)=>({time:t,value:mcd[i]-sig[i],color:mcd[i]>=sig[i]?'rgba(12,166,120,.6)':'rgba(240,62,92,.6)'}))); ml.setData(pts(mcd)); ms.setData(pts(sig));
 legend(n-1); }
const f=v=>v.toLocaleString('en-US',{minimumFractionDigits:D.prec,maximumFractionDigits:D.prec});
function legend(i){const c=i>0?(D.c[i]/D.c[i-1]-1)*100:0,col=c>=0?UP:DN,s=v=>`<span style="color:${col}">${f(v)}</span>`;
 let h=`<b>${D.sym}</b> · ${D.iv} &nbsp;O ${s(D.o[i])} H ${s(D.h[i])} L ${s(D.l[i])} C ${s(D.c[i])} <span style="color:${col}">${c>=0?'+':''}${c.toFixed(2)}%</span>`;
 for(const k in ind) if(S[k]) h+='<br>'+ind[k].filter(x=>x[1][i]!==null).map(x=>`<span style="color:${x[2]}">${x[0]} ${f(x[1][i])}</span>`).join(' &nbsp;');
 if(S.vol) h+=`<br><span style="color:var(--mut)">Объём ${Intl.NumberFormat('en',{notation:'compact'}).format(D.v[i])}</span>`; $('legend').innerHTML=h;}
const idx=new Map(D.t.map((t,i)=>[t,i]));
ch.subscribeCrosshairMove(p=>legend(p.time!==undefined&&idx.has(p.time)?idx.get(p.time):(replay??N)-1));
let lock=false; [ch,rc,mc].forEach(a=>a.timeScale().subscribeVisibleLogicalRangeChange(r=>{if(!r||lock)return;lock=true;[ch,rc,mc].forEach(b=>{if(b!==a)b.timeScale().setVisibleLogicalRange(r)});lock=false;}));
/* ---------- рисование ---------- */
const cv=$('cv'), cx=cv.getContext('2d'), step=N>1?D.t[N-1]-D.t[N-2]:86400;
const L2t=L=>{const i=Math.max(0,Math.min(N-1,Math.floor(L))), j=Math.min(N-1,i+1); return L<0||L>=N-1 ? (L<0?D.t[0]+L*step:D.t[N-1]+(L-(N-1))*step) : D.t[i]+(D.t[j]-D.t[i])*(L-i);};
const t2L=t=>{if(t<=D.t[0])return(t-D.t[0])/step; if(t>=D.t[N-1])return N-1+(t-D.t[N-1])/step; let a=0,b=N-1; while(b-a>1){const m=(a+b)>>1; D.t[m]<=t?a=m:b=m;} return a+(t-D.t[a])/(D.t[b]-D.t[a]);};
const act=()=>main[S.type];
const X=t=>ch.timeScale().logicalToCoordinate(t2L(t)), Y=p=>act().priceToCoordinate(p);
function point(e){const r=cv.getBoundingClientRect(), x=e.clientX-r.left, y=e.clientY-r.top; let L=ch.timeScale().coordinateToLogical(x), p=act().coordinateToPrice(y);
 if(L===null||p===null) return null;
 if(S.magnet){const i=Math.max(0,Math.min(N-1,Math.round(L))); L=i; p=[D.o[i],D.h[i],D.l[i],D.c[i]].reduce((a,b)=>Math.abs(b-p)<Math.abs(a-p)?b:a);}
 return {t:L2t(L),p,x,y};}
const save=()=>store.set(key,shapes);
function commit(){undo.push(JSON.stringify(shapes)); if(undo.length>60)undo.shift(); redo=[];}
const FIB=[0,.236,.382,.5,.618,.786,1];
function paint(s,selected){const a=s.a,b=s.b||s.a, x1=X(a.t),y1=Y(a.p),x2=X(b.t),y2=Y(b.p); if(x1===null||y1===null||x2===null||y2===null)return;
 const W=cv.clientWidth,H=cv.clientHeight, col=s.type==='measure'?(b.p>=a.p?UP:DN):'#2962ff';
 cx.strokeStyle=col; cx.fillStyle=col; cx.lineWidth=selected?2.5:1.5; cx.font='11px system-ui'; cx.setLineDash([]); cx.beginPath();
 if(s.type==='trend'){cx.moveTo(x1,y1);cx.lineTo(x2,y2);cx.stroke();}
 else if(s.type==='ray'){const k=4000/(Math.hypot(x2-x1,y2-y1)||1);cx.moveTo(x1,y1);cx.lineTo(x1+(x2-x1)*k,y1+(y2-y1)*k);cx.stroke();}
 else if(s.type==='hline'){cx.moveTo(0,y1);cx.lineTo(W,y1);cx.stroke();cx.fillText(f(a.p),6,y1-4);}
 else if(s.type==='vline'){cx.moveTo(x1,0);cx.lineTo(x1,H);cx.stroke();}
 else if(s.type==='rect'){cx.globalAlpha=.12;cx.fillRect(x1,y1,x2-x1,y2-y1);cx.globalAlpha=1;cx.strokeRect(x1,y1,x2-x1,y2-y1);}
 else if(s.type==='fib'){FIB.forEach(l=>{const p=b.p+(a.p-b.p)*l,y=Y(p);cx.beginPath();cx.moveTo(Math.min(x1,x2),y);cx.lineTo(Math.max(x1,x2),y);cx.stroke();cx.fillText(`${(l*100).toFixed(1)}%  ${f(p)}`,Math.min(x1,x2)+4,y-3);});cx.setLineDash([4,4]);cx.beginPath();cx.moveTo(x1,y1);cx.lineTo(x2,y2);cx.stroke();}
 else if(s.type==='brush'){s.pts.forEach((q,i)=>{const x=X(q.t),y=Y(q.p);i?cx.lineTo(x,y):cx.moveTo(x,y)});cx.stroke();}
 else if(s.type==='text'){cx.font='600 13px system-ui';cx.fillText(s.text,x1,y1);}
 else if(s.type==='measure'){cx.globalAlpha=.13;cx.fillRect(x1,y1,x2-x1,y2-y1);cx.globalAlpha=1;cx.moveTo((x1+x2)/2,y1);cx.lineTo((x1+x2)/2,y2);cx.moveTo(x1,(y1+y2)/2);cx.lineTo(x2,(y1+y2)/2);cx.stroke();
   const t=`${b.p>=a.p?'+':''}${f(b.p-a.p)} (${((b.p/a.p-1)*100).toFixed(2)}%) · ${Math.round(t2L(b.t)-t2L(a.t))} свечей · ${((b.t-a.t)/86400).toFixed(D.intraday?1:0)} дн.`;
   const w=cx.measureText(t).width+14, tx=Math.max(4,Math.min(W-w-4,(x1+x2)/2-w/2)), ty=Math.max(4,Math.min(H-24,Math.max(y1,y2)+8));cx.fillRect(tx,ty,w,20);cx.fillStyle='#fff';cx.fillText(t,tx+7,ty+14);}
 if(selected){cx.fillStyle='#fff';[[x1,y1],[x2,y2]].forEach(([x,y])=>{cx.beginPath();cx.arc(x,y,4,0,7);cx.fill();cx.stroke();});}}
function loop(){const W=cv.clientWidth,H=cv.clientHeight,r=devicePixelRatio||1; if(cv.width!==W*r||cv.height!==H*r){cv.width=W*r;cv.height=H*r;}
 cx.setTransform(r,0,0,r,0,0);cx.clearRect(0,0,W,H); cx.save();cx.beginPath();cx.rect(0,0,W-ch.priceScale('right').width(),H-ch.timeScale().height());cx.clip();
 if(!hidden){shapes.forEach((s,i)=>paint(s,i===sel)); if(draft)paint(draft,false);} cx.restore(); requestAnimationFrame(loop);}
const segd=(px,py,ax,ay,bx,by)=>{const dx=bx-ax,dy=by-ay,k=Math.max(0,Math.min(1,((px-ax)*dx+(py-ay)*dy)/(dx*dx+dy*dy||1)));return Math.hypot(px-ax-k*dx,py-ay-k*dy);};
function hit(x,y){for(let i=shapes.length-1;i>=0;i--){const s=shapes[i],a=s.a,b=s.b||s.a,x1=X(a.t),y1=Y(a.p),x2=X(b.t),y2=Y(b.p);
 if(s.type==='hline'){if(Math.abs(y-y1)<6)return i;} else if(s.type==='vline'){if(Math.abs(x-x1)<6)return i;}
 else if(s.type==='trend'){if(segd(x,y,x1,y1,x2,y2)<6)return i;} else if(s.type==='ray'){const k=4000/(Math.hypot(x2-x1,y2-y1)||1);if(segd(x,y,x1,y1,x1+(x2-x1)*k,y1+(y2-y1)*k)<6)return i;}
 else if(s.type==='brush'){if(s.pts.some(q=>Math.hypot(x-X(q.t),y-Y(q.p))<8))return i;} else if(s.type==='text'){if(x>x1-4&&x<x1+s.text.length*8+4&&y>y1-16&&y<y1+4)return i;}
 else if(x>=Math.min(x1,x2)-4&&x<=Math.max(x1,x2)+4&&y>=Math.min(y1,y2)-4&&y<=Math.max(y1,y2)+4)return i;} return -1;}
const one=['hline','vline','text'];
cv.addEventListener('pointerdown',e=>{const q=point(e); if(!q)return; const a={t:q.t,p:q.p};
 if(one.includes(tool)){const s={type:tool,a}; if(tool==='text'){const v=prompt('Текст заметки'); if(!v){setTool('cursor');return;} s.text=v;} commit();shapes.push(s);save();setTool('cursor');return;}
 if(tool==='brush'){draft={type:'brush',a,pts:[a]};cv.setPointerCapture(e.pointerId);return;}
 if(!draft){draft={type:tool,a,b:a,px:q.x,py:q.y};cv.setPointerCapture(e.pointerId);} else finish(a);});
cv.addEventListener('pointermove',e=>{if(!draft)return;const q=point(e);if(!q)return; if(draft.type==='brush')draft.pts.push({t:q.t,p:q.p}); else draft.b={t:q.t,p:q.p};});
cv.addEventListener('pointerup',e=>{if(!draft)return;const q=point(e); if(draft.type==='brush'){finish(draft.pts[draft.pts.length-1]);} else if(q&&Math.hypot(q.x-draft.px,q.y-draft.py)>8) finish({t:q.t,p:q.p});});
function finish(b){const s=draft;draft=null;delete s.px;delete s.py;s.b=b; if(s.type==='measure'){commit();shapes=shapes.filter(z=>z.type!=='measure');} else commit(); shapes.push(s);save();setTool('cursor');}
$('main').addEventListener('pointerdown',e=>{if(tool!=='cursor'||hidden)return;const r=cv.getBoundingClientRect(),x=e.clientX-r.left,y=e.clientY-r.top;sel=hit(x,y);
 if(sel>=0&&!locked){e.stopPropagation();e.preventDefault();const q=point(e);drag={q,orig:JSON.stringify(shapes),moved:false};ch.applyOptions({handleScroll:false});}},true);
window.addEventListener('pointermove',e=>{if(!drag)return;const q=point(e);if(!q)return;const dt=q.t-drag.q.t,dp=q.p-drag.q.p,s=JSON.parse(drag.orig)[sel];
 const mv=z=>({t:z.t+dt,p:z.p+dp}); s.a=mv(s.a); if(s.b)s.b=mv(s.b); if(s.pts)s.pts=s.pts.map(mv); shapes[sel]=s; drag.moved=true;});
window.addEventListener('pointerup',()=>{if(!drag)return;if(drag.moved){undo.push(drag.orig);redo=[];save();}drag=null;ch.applyOptions({handleScroll:true});});
/* ---------- панели ---------- */
const I=p=>`<svg viewBox="0 0 24 24">${p}</svg>`;
const icons={cursor:I('<path d="M12 3v6M12 15v6M3 12h6M15 12h6"/>'),trend:I('<path d="M5 19L19 5"/><circle cx="5" cy="19" r="2"/><circle cx="19" cy="5" r="2"/>'),ray:I('<path d="M5 19L21 3"/><circle cx="5" cy="19" r="2"/><circle cx="12" cy="12" r="2"/>'),
 hline:I('<path d="M2 12h20"/><circle cx="12" cy="12" r="2"/>'),vline:I('<path d="M12 2v20"/><circle cx="12" cy="12" r="2"/>'),rect:I('<rect x="4" y="6" width="16" height="12"/>'),fib:I('<path d="M3 5h18M3 10h18M3 14h18M3 19h18"/>'),
 brush:I('<path d="M4 20c2 0 4-1 4-4 2-1 4 0 4 1M11 15l9-11"/>'),text:I('<path d="M5 6V4h14v2M12 4v16M9 20h6"/>'),measure:I('<path d="M3 17L17 3l4 4L7 21zM7 13l2 2M10 10l2 2M13 7l2 2"/>'),
 zin:I('<circle cx="10" cy="10" r="6"/><path d="M15 15l5 5M7 10h6M10 7v6"/>'),zout:I('<circle cx="10" cy="10" r="6"/><path d="M15 15l5 5M7 10h6"/>'),magnet:I('<path d="M6 3v9a6 6 0 0012 0V3h-4v9a2 2 0 01-4 0V3z"/>'),
 lock:I('<rect x="5" y="11" width="14" height="9"/><path d="M8 11V8a4 4 0 018 0v3"/>'),eye:I('<path d="M2 12s4-6 10-6 10 6 10 6-4 6-10 6S2 12 2 12z"/><circle cx="12" cy="12" r="2.5"/>'),trash:I('<path d="M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13"/>'),
 menu:I('<path d="M4 7h16M4 12h16M4 17h16"/>'),undo:I('<path d="M9 14L4 9l5-5M4 9h10a6 6 0 010 12h-3"/>'),redo:I('<path d="M15 14l5-5-5-5M20 9H10a6 6 0 000 12h3"/>'),cam:I('<path d="M4 8h3l2-3h6l2 3h3v11H4z"/><circle cx="12" cy="13" r="3.5"/>'),full:I('<path d="M4 9V4h5M15 4h5v5M20 15v5h-5M9 20H4v-5"/>')};
const names={cursor:'Курсор (Esc)',trend:'Линия тренда (Alt+T)',ray:'Луч',hline:'Горизонтальная линия (Alt+H)',vline:'Вертикальная линия (Alt+V)',rect:'Прямоугольник',fib:'Уровни Фибоначчи (Alt+F)',brush:'Кисть',text:'Заметка',measure:'Линейка (Shift+клик)'};
const btns=[]; function add(to,html,title,fn,on){const b=document.createElement('button');b.innerHTML=html;b.title=title;b.onclick=e=>{e.stopPropagation();fn(e);sync();};$(to).appendChild(b);btns.push([b,on]);return b;}
const sep=(to,c='sep')=>{const d=document.createElement(c==='hr'?'hr':'div');if(c!=='hr')d.className=c;$(to).appendChild(d);};
function toast(t){$('toast').textContent=t;$('toast').style.display='block';clearTimeout(toast.t);toast.t=setTimeout(()=>$('toast').style.display='none',2600);}
function setTool(t){tool=t;draft=null;sel=-1;cv.classList.toggle('draw',t!=='cursor'); if(t!=='cursor'){hidden=false; if(!one.includes(t)&&t!=='brush')toast('Нажми на график и тяни, или кликни в двух точках');} sync();}
Object.keys(names).forEach(k=>add('tools',icons[k],names[k],()=>setTool(k),()=>tool===k));
sep('tools','hr');
add('tools',icons.zin,'Приблизить',()=>zoom(.7)); add('tools',icons.zout,'Отдалить',()=>zoom(1.4));
add('tools',icons.magnet,'Магнит: прилипать к OHLC',()=>S.magnet=!S.magnet,()=>S.magnet);
add('tools',icons.lock,'Заблокировать рисунки',()=>locked=!locked,()=>locked);
add('tools',icons.eye,'Скрыть рисунки',()=>hidden=!hidden,()=>hidden);
add('tools',icons.trash,'Удалить выбранный рисунок или все',remove);
function remove(){if(!shapes.length)return;commit(); if(sel>=0)shapes.splice(sel,1); else shapes=[]; sel=-1;save();toast('Удалено. Вернуть: Ctrl+Z');}
function doUndo(){if(!undo.length)return;redo.push(JSON.stringify(shapes));shapes=JSON.parse(undo.pop());sel=-1;save();}
function doRedo(){if(!redo.length)return;undo.push(JSON.stringify(shapes));shapes=JSON.parse(redo.pop());sel=-1;save();}
function zoom(k){const r=ch.timeScale().getVisibleLogicalRange();if(!r)return;const w=(r.to-r.from)*k;ch.timeScale().setVisibleLogicalRange({from:r.to-w,to:r.to});}
add('top',icons.menu,'Меню',()=>pop('menu',6)); sep('top');
const sl=document.createElement('select'); sl.style.cssText='border:0;background:transparent;color:inherit;font:500 12px system-ui;padding:5px';
[['candle','Свечи'],['hollow','Полые свечи'],['bar','Бары'],['line','Линия'],['area','Область']].forEach(([v,n])=>sl.add(new Option(n,v))); sl.value=S.type; sl.onchange=()=>{S.type=sl.value;sync();}; $('top').appendChild(sl);
add('top','ƒx Индикаторы ▾','Индикаторы',()=>pop('inds',150));
if(D.btc) add('top','⊕ Сравнить с BTC','Наложить BTC в масштабе монеты',()=>S.cmp=!S.cmp,()=>S.cmp);
const rb=add('top','⏮ Повтор','Повтор истории: прокрутить рынок заново по свечам',()=>{replay===null?startReplay():stopReplay();},()=>replay!==null);
const pl=add('top','▶','Пуск / пауза',()=>{if(timer){clearInterval(timer);timer=null;pl.textContent='▶';}else play();}), nx=add('top','⏭','Следующая свеча',()=>tick());
sep('top'); add('top',icons.undo,'Отменить (Ctrl+Z)',doUndo); add('top',icons.redo,'Вернуть (Ctrl+Y)',doRedo);
sep('top','grow');
add('top',icons.cam,'Сохранить снимок PNG',snapshot);
if(document.fullscreenEnabled) add('top',icons.full,'Во весь экран (Shift+F)',full);
function full(){if(!document.fullscreenEnabled)return;document.fullscreenElement?document.exitFullscreen():document.documentElement.requestFullscreen();}
document.addEventListener('fullscreenchange',()=>$('box').style.height=document.fullscreenElement?'100vh':'828px');
function snapshot(){const a=ch.takeScreenshot(),o=document.createElement('canvas');o.width=a.width;o.height=a.height;const g=o.getContext('2d');g.drawImage(a,0,0);g.drawImage(cv,0,0,cv.width,cv.height,0,0,cv.clientWidth*a.width/$('c').clientWidth,cv.clientHeight*a.height/$('c').clientHeight);
 const l=document.createElement('a');l.href=o.toDataURL('image/png');l.download=D.sym+'_'+D.iv+'.png';l.click();toast('Снимок сохранён в загрузки');}
function startReplay(){replay=Math.max(30,Math.floor(N*.6));feed();ch.timeScale().setVisibleLogicalRange({from:replay-90,to:replay+8});toast('Повтор истории: ▶ пуск, ⏭ по одной свече');}
function stopReplay(){clearInterval(timer);timer=null;pl.textContent='▶';replay=null;feed();range(S.range);}
function tick(){if(replay===null)return;if(replay>=N){clearInterval(timer);timer=null;pl.textContent='▶';toast('Дошли до конца истории');return;}replay++;feed();}
function play(){if(replay===null)return;pl.textContent='❚❚';timer=setInterval(tick,450);}
const RG={'1Д':1,'5Д':5,'1М':30,'3М':91,'6М':182,'YTD':-1,'1Г':365,'3Г':1095,'Всё':0};
function range(k){const end=D.t[(replay??N)-1];let d=RG[k];if(d===-1)d=(end-Date.UTC(new Date(end*1000).getUTCFullYear(),0,1)/1000)/86400;
 if(!d||end-d*86400<=D.t[0])ch.timeScale().fitContent();else ch.timeScale().setVisibleRange({from:end-d*86400,to:end});}
D.ranges.forEach(k=>add('bottom',k,'Показать период',()=>{S.range=k;range(k);},()=>S.range===k));
sep('bottom','grow'); const clk=document.createElement('span');clk.id='clock';$('bottom').appendChild(clk);
setInterval(()=>clk.textContent=new Date().toISOString().slice(11,19)+' UTC',1000);
add('bottom','%','Шкала в процентах',()=>{S.pct=!S.pct;S.log=false;},()=>S.pct); add('bottom','лог','Логарифмическая шкала',()=>{S.log=!S.log;S.pct=false;},()=>S.log);
add('bottom','авто','Вернуть масштаб (двойной клик по шкале)',()=>{ch.priceScale('right').applyOptions({autoScale:true});range(S.range);});
function pop(id,x){const p=$(id),o=p.style.display==='block';document.querySelectorAll('.pop').forEach(q=>q.style.display='none');p.style.display=o?'none':'block';p.style.left=x+'px';p.style.top='44px';}
function check(to,label,k){const l=document.createElement('label');l.innerHTML=label+'<input type="checkbox">';const c=l.querySelector('input');c.checked=S[k];c.onchange=()=>{S[k]=c.checked;sync();};$(to).appendChild(l);}
[['Скользящие средние MA 7/25/99','ma'],['EMA 20/50','ema'],['Полосы Боллинджера','bb'],['Объём','vol'],['RSI 14','rsi'],['MACD 12/26/9','macd']].forEach(x=>check('inds',...x));
check('menu','Тёмная тема графика','dark'); check('menu','Сетка','grid'); check('menu','Панель рисования','tools');
const item=(t,h,fn)=>{const d=document.createElement('div');d.className='it';d.innerHTML=t+`<small>${h}</small>`;d.onclick=fn;$('menu').appendChild(d);};
item('Во весь экран','Shift+F',full); item('Горячие клавиши','',()=>{alert('Alt+T — линия тренда\nAlt+H — горизонтальная линия\nAlt+V — вертикальная линия\nAlt+F — Фибоначчи\nShift+клик — линейка\nEsc — курсор\nDelete — удалить выбранное\nCtrl+Z / Ctrl+Y — отменить / вернуть\nShift+F — полный экран');});
item('Очистить все рисунки','',()=>{sel=-1;remove();});
document.querySelectorAll('.pop').forEach(p=>p.onclick=e=>e.stopPropagation()); document.addEventListener('click',()=>document.querySelectorAll('.pop').forEach(p=>p.style.display='none'));
$('main').addEventListener('pointerdown',e=>{document.querySelectorAll('.pop').forEach(p=>p.style.display='none'); if(e.shiftKey&&tool==='cursor'){e.stopPropagation();e.preventDefault();setTool('measure');const q=point(e);if(q)draft={type:'measure',a:{t:q.t,p:q.p},b:{t:q.t,p:q.p},px:q.x,py:q.y};}},true);
document.addEventListener('keydown',e=>{const k=e.code; if(e.altKey&&{KeyT:'trend',KeyH:'hline',KeyV:'vline',KeyF:'fib'}[k]){e.preventDefault();setTool({KeyT:'trend',KeyH:'hline',KeyV:'vline',KeyF:'fib'}[k]);}
 else if(k==='Escape')setTool('cursor'); else if((k==='Delete'||k==='Backspace')&&sel>=0){remove();} else if(e.ctrlKey&&k==='KeyZ'){e.preventDefault();doUndo();} else if(e.ctrlKey&&k==='KeyY'){e.preventDefault();doRedo();} else if(e.shiftKey&&k==='KeyF')full(); sync();});
function sync(){for(const k in main)main[k].applyOptions({visible:k===S.type}); for(const k in ind)lines[k].forEach(s=>s.applyOptions({visible:S[k]})); vol.applyOptions({visible:S.vol}); cmp.applyOptions({visible:S.cmp});
 $('rsi').style.display=S.rsi?'block':'none'; $('macd').style.display=S.macd?'block':'none'; $('tools').style.display=S.tools?'flex':'none';
 document.body.classList.toggle('dark',S.dark); const g=S.dark?'#1f2330':'#f3f4f8', bd=S.dark?'#2a2e39':'#eaecf2';
 [ch,rc,mc].forEach(c=>c.applyOptions({layout:{background:{color:S.dark?'#131722':'#fff'},textColor:S.dark?'#8b91a3':'#6b7385',fontFamily:'Geist, system-ui'},grid:{vertLines:{color:g,visible:S.grid},horzLines:{color:g,visible:S.grid}},rightPriceScale:{borderColor:bd},timeScale:{borderColor:bd}}));
 ch.priceScale('right').applyOptions({mode:S.log?1:(S.pct?2:0)}); pl.style.display=nx.style.display=replay===null?'none':'inline-flex';
 btns.forEach(([b,on])=>{if(on)b.classList.toggle('on',!!on());}); legend((replay??N)-1); store.set('vola_chart2',S);}
feed(); sync(); loop(); requestAnimationFrame(()=>range(S.range));
})();
</script></body></html>
"""

INTERVALS = {"15м": ("15m", 20, None, ["1Д", "1Н", "Всё"], "1Д"), "1ч": ("1h", 120, None, ["1Н", "1М", "3М", "Всё"], "1М"),
             "4ч": ("1h", 700, "4h", ["1М", "3М", "6М", "1Г", "Всё"], "3М"), "1д": ("1d", 1355, None, ["5Д", "1М", "3М", "6М", "YTD", "1Г", "3Г"], "3Г"),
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
    btc = None
    if t != "BTC-USD":
        b = candles("BTC-USD", interval, fetch_days, rule)
        if b is not None:
            bi = pd.DatetimeIndex(b["Date"])
            bi = bi.tz_convert("UTC").tz_localize(None) if bi.tz is not None else bi
            serie = pd.Series(b["Close"].to_numpy(), index=bi)
            btc = clean(serie[~serie.index.duplicated()].reindex(when))
    data["btc"] = btc
    st.iframe(TERMINAL.replace("__DATA__", json.dumps(data)), height=832)


def big_moves(daily):
    """Дни, когда цена двигалась сильнее всего: ориентир, какие новости искать."""
    st.markdown("**Самые резкие дни за 3 месяца**")
    d = daily.tail(120).copy()
    d["ch"] = d["Close"].pct_change() * 100
    d["x"] = d["Volume"] / d["Volume"].rolling(30).mean()
    d = d.tail(90).dropna(subset=["ch"])
    top = d.loc[d["ch"].abs().sort_values(ascending=False).index[:6]]
    md = "".join(
        f'<div class="row"><span>{pd.Timestamp(r.Date):%d.%m.%Y}</span>'
        f'<span>объём {"—" if pd.isna(r.x) else f"×{r.x:.1f}"} от обычного</span>'
        f'<b class="{"up" if r.ch >= 0 else "down"}">{r.ch:+.1f}%</b></div>'
        for r in top.itertuples())
    st.markdown(md, unsafe_allow_html=True)
    st.caption("Именно такие дни сильнее всего повышают волатильность. Сопоставь даты с новостями внизу страницы.")


NEWS = """<div class="tradingview-widget-container"><div class="tradingview-widget-container__widget"></div>
<script type="text/javascript" src="https://s3.tradingview.com/external-embedding/embed-widget-timeline.js" async>
__CFG__
</script></div>"""


def news_block(sym):
    st.subheader(f"Новости по {sym}")
    cfg = {"feedMode": "symbol", "symbol": f"CRYPTO:{sym}USD", "colorTheme": "light", "isTransparent": False,
           "displayMode": "regular", "width": "100%", "height": 600, "locale": "ru"}
    st.iframe(NEWS.replace("__CFG__", json.dumps(cfg)), height=610)
    st.caption(f"Лента TradingView обновляется сама. Она показывает все новости о монете и не отбирает только те, "
               f"что повлияли на цену. Если лента пуста, открой [новости {sym} на сайте TradingView]"
               f"(https://www.tradingview.com/symbols/{sym}USD/news/).")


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
    terminal(t)
    left, right = st.columns([1, 1.15])
    with left:
        with st.container(border=True):
            risk_panel(t, daily)
    with right:
        with st.container(border=True):
            big_moves(daily)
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


    news_block(r["sym"])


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
