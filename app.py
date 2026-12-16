import html as _html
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
TEXT, MUTED, ACCENT = "#f1f2f6", "#8a8fa3", "#7c5cff"
UP, DOWN, WARN, VIOLET, CYAN = "#19e68c", "#ff3b6b", "#ffb020", "#a78bfa", "#22d3ee"
GRID = "rgba(255,255,255,0.07)"
TRANSPARENT = "rgba(0,0,0,0)"
FONT = "Geist, system-ui, sans-serif"
RISK_ORDER = ["Низкий", "Средний", "Высокий", "Очень высокий"]
RISK_COLORS = {"Низкий": "#19e68c", "Средний": "#ffd166",
               "Высокий": "#ff9f43", "Очень высокий": "#ff3b6b"}
ASSET_COLORS = ["#7c5cff", "#19e68c", "#ffb020", "#ff3b6b", "#a78bfa",
                "#22d3ee", "#f472b6", "#84cc16", "#fb923c", "#94a3b8"]
TONES = {"acc": ACCENT, "up": UP, "down": DOWN, "warn": WARN, "cyan": CYAN}

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Geist:wght@400;500;600;700&display=swap');
:root {
  --bg:#050507; --glass:rgba(255,255,255,.045); --glass2:rgba(255,255,255,.075);
  --bd:rgba(255,255,255,.09); --bd2:rgba(255,255,255,.17); --text:#f1f2f6; --muted:#8a8fa3;
  --acc:#7c5cff; --acc2:#a78bfa; --up:#19e68c; --down:#ff3b6b; --warn:#ffb020;
}
.stApp {
  background:
    radial-gradient(650px 440px at 16% 6%, rgba(124,92,255,.20), transparent 70%),
    radial-gradient(560px 400px at 88% 14%, rgba(255,59,107,.10), transparent 70%),
    radial-gradient(760px 520px at 62% 98%, rgba(34,211,238,.07), transparent 70%),
    #050507;
  background-attachment: fixed;
  font-family: 'Geist', system-ui, sans-serif; color: var(--text);
}
.block-container { padding-top: 1rem; max-width: 1260px; }
header[data-testid="stHeader"] { background: transparent; }
footer, #MainMenu { visibility: hidden; }
h1, h2, h3, h4 { font-family: 'Geist', sans-serif !important; letter-spacing: -0.025em; font-weight: 650; }
h3 { font-size: 1.12rem !important; margin-top: .5rem; }
div[data-testid="stCaptionContainer"], .stCaption { color: var(--muted); }

/* ---------- анимации ---------- */
@keyframes rise { from { opacity: 0; transform: translateY(12px); } to { opacity: 1; transform: none; } }
@keyframes blurIn { from { opacity: 0; filter: blur(10px); transform: translateY(8px); } to { opacity: 1; filter: blur(0); transform: none; } }
@keyframes slideIn { from { opacity: 0; transform: translateX(-16px); } to { opacity: 1; transform: none; } }
@keyframes popIn { from { opacity: 0; transform: scale(.8); } to { opacity: 1; transform: none; } }
@keyframes draw { to { stroke-dashoffset: 0; } }
@keyframes arcIn { from { stroke-dasharray: 0 100; } }
@keyframes fadeIn { to { opacity: 1; } }
@keyframes grow { from { opacity: 0; transform: scaleY(.15); } to { opacity: 1; transform: none; } }
@keyframes growX { from { transform: scaleX(0); } to { transform: none; } }
@keyframes float { from { transform: translate3d(0,0,0) scale(1); } to { transform: translate3d(30px,-20px,0) scale(1.12); } }
@keyframes dust { 0% { transform: translateY(0); opacity: 0; } 20% { opacity: .8; } 100% { transform: translateY(-120px); opacity: 0; } }
@keyframes sweep { from { transform: translateX(-130%); } to { transform: translateX(130%); } }
@keyframes pulse { 0% { box-shadow: 0 0 0 0 rgba(25,230,140,.55); } 70% { box-shadow: 0 0 0 8px rgba(25,230,140,0); } 100% { box-shadow: 0 0 0 0 rgba(25,230,140,0); } }
@keyframes glow { 0%,100% { box-shadow: 0 0 0 rgba(255,59,107,0); } 50% { box-shadow: 0 0 18px rgba(255,59,107,.5); } }
@keyframes marker { 0%,100% { opacity: 1; } 50% { opacity: .45; } }
@keyframes tape { from { transform: translateX(0); } to { transform: translateX(-50%); } }
@keyframes flashUp { from { background: rgba(25,230,140,.40); } to { background: transparent; } }
@keyframes flashDown { from { background: rgba(255,59,107,.40); } to { background: transparent; } }
@keyframes panelIn { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: none; } }
@keyframes pop { from { opacity: 0; transform: scale(.97) translateY(-4px); } to { opacity: 1; transform: none; } }
.draw { stroke-dasharray: 1; stroke-dashoffset: 1; animation: draw 1.5s cubic-bezier(.3,.7,.2,1) .15s forwards; }
.arc { animation: arcIn 1.4s cubic-bezier(.2,.7,.2,1) .15s both; }
.fade { opacity: 0; animation: fadeIn 1.1s ease .6s forwards; }
.dotpop { transform-box: fill-box; transform-origin: center; animation: popIn .5s cubic-bezier(.2,.8,.2,1.4) 1.1s both; }

/* ---------- стекло ---------- */
div[data-testid="stMetric"], div[data-testid="stPlotlyChart"], [data-testid="stExpander"],
div[data-testid="stDataFrame"], .panel {
  background: var(--glass); border: 1px solid var(--bd); border-radius: 18px;
  -webkit-backdrop-filter: blur(16px) saturate(140%); backdrop-filter: blur(16px) saturate(140%);
  box-shadow: 0 10px 36px rgba(0,0,0,.35), inset 0 1px 0 rgba(255,255,255,.05);
}
div[data-testid="stMetric"] { padding: 12px 16px; transition: transform .25s cubic-bezier(.2,.7,.2,1), border-color .25s, box-shadow .25s; }
div[data-testid="stMetric"]:hover { transform: translateY(-3px); border-color: rgba(124,92,255,.55); box-shadow: 0 16px 40px rgba(124,92,255,.18); }
div[data-testid="stMetricLabel"] { color: var(--muted); }
div[data-testid="stMetricValue"] { font-weight: 650; font-variant-numeric: tabular-nums; letter-spacing: -0.03em; }
div[data-testid="stPlotlyChart"] { padding: 8px 8px 0; animation: rise .6s cubic-bezier(.2,.7,.2,1) both; }
div[data-testid="stDataFrame"] { overflow: hidden; }
[data-testid="stExpander"] details[open] > div { animation: rise .35s ease-out; }
div[data-testid="stToast"] { border: 1px solid var(--bd2); border-radius: 14px; background: rgba(20,20,28,.85); -webkit-backdrop-filter: blur(14px); backdrop-filter: blur(14px); }
.panel { padding: 16px 18px; animation: rise .6s cubic-bezier(.2,.7,.2,1) both; }

/* ---------- шапка и лента ---------- */
.topbar { display:flex; align-items:center; justify-content:space-between; padding: 4px 0 10px; }
.brand { display:flex; align-items:center; gap:10px; font-weight:700; font-size:1.55rem; letter-spacing:-.04em; }
.brand-sub { color:var(--muted); font-size:.82rem; font-weight:500; letter-spacing:0; margin-left:6px; }
.topnote { color:var(--muted); font-size:.85rem; }
.tape { overflow:hidden; border:1px solid var(--bd); border-radius:14px; margin: 2px 0 6px; background: var(--glass);
  -webkit-mask-image: linear-gradient(90deg, transparent, #000 4%, #000 96%, transparent);
  mask-image: linear-gradient(90deg, transparent, #000 4%, #000 96%, transparent); }
.tape-track { display:inline-flex; white-space:nowrap; animation: tape 70s linear infinite; will-change: transform; padding: 9px 0; }
.tape:hover .tape-track { animation-play-state: paused; }
.tape-half { display:inline-flex; gap:30px; padding-right:30px; }
.tape-item { display:inline-flex; gap:8px; align-items:baseline; font-variant-numeric: tabular-nums; padding: 1px 6px; border-radius:6px; }
.tape-sym { font-weight:600; } .tape-price { color:#b9bccb; }
.up { color: var(--up); } .down { color: var(--down); }
.flash-up { animation: flashUp 1.3s ease-out; } .flash-down { animation: flashDown 1.3s ease-out; }
.status { color: var(--muted); font-size:.85rem; display:flex; align-items:center; margin-bottom:.4rem; }
.live-dot { display:inline-block; width:8px; height:8px; border-radius:50%; background:var(--up); margin-right:8px; animation: pulse 1.8s infinite; }
.live-dot.off { background: var(--warn); animation: none; }

/* ---------- главный блок ---------- */
.hero { position:relative; overflow:hidden; border-radius:26px; border:1px solid var(--bd); min-height:380px; margin: 4px 0 14px;
  background: linear-gradient(180deg, rgba(124,92,255,.10), rgba(0,0,0,0) 55%), #06060a;
  box-shadow: 0 20px 60px rgba(0,0,0,.5), inset 0 1px 0 rgba(255,255,255,.06); animation: rise .8s cubic-bezier(.2,.7,.2,1) both; }
.hero svg.ridge { position:absolute; inset:0; width:100%; height:100%; }
.ridge .far, .ridge .mid, .ridge .near { transform-box: fill-box; transform-origin: bottom; animation: grow 1.4s cubic-bezier(.2,.7,.2,1) both; }
.ridge .mid { animation-delay: .12s; } .ridge .near { animation-delay: .24s; }
.ridge .glowline { filter: drop-shadow(0 0 7px rgba(124,92,255,.9)); }
.hero-orb { position:absolute; border-radius:50%; filter: blur(70px); opacity:.45; animation: float 15s ease-in-out infinite alternate; }
.dust { position:absolute; width:3px; height:3px; border-radius:50%; background: rgba(255,255,255,.7); animation: dust 9s linear infinite; }
.hero-center { position:absolute; left:0; right:0; top:15%; text-align:center; padding: 0 12px; }
.hero-lab { color: var(--muted); font-size:.95rem; letter-spacing:.01em; animation: blurIn .9s ease both; }
.hero-num { font-size: clamp(3.8rem, 11vw, 7.4rem); font-weight:600; letter-spacing:-.055em; line-height:1;
  text-shadow: 0 0 48px rgba(124,92,255,.55); animation: blurIn 1.1s .1s ease both; }
.hero-sub { color: var(--muted); font-size:.9rem; margin-top:6px; animation: blurIn 1.1s .25s ease both; }
.hero-foot { position:absolute; left:20px; right:20px; bottom:14px; display:flex; justify-content:space-between; gap:8px; flex-wrap:wrap; }
.chip { display:inline-flex; align-items:center; gap:6px; padding:5px 12px; border-radius:999px; font-size:.82rem; font-weight:600;
  background: rgba(255,255,255,.06); border:1px solid var(--bd); -webkit-backdrop-filter: blur(10px); backdrop-filter: blur(10px);
  animation: popIn .6s cubic-bezier(.2,.8,.2,1.2) both; }
.chip.muted { color: var(--muted); font-weight:500; }

/* ---------- карточки показателей ---------- */
.kpi-grid { display:grid; grid-template-columns: repeat(auto-fit, minmax(235px, 1fr)); gap:14px; margin: 6px 0 14px; }
.kpi { position:relative; overflow:hidden; padding:14px 16px; border-radius:18px; background: var(--glass); border:1px solid var(--bd);
  -webkit-backdrop-filter: blur(16px) saturate(140%); backdrop-filter: blur(16px) saturate(140%);
  box-shadow: 0 10px 36px rgba(0,0,0,.35), inset 0 1px 0 rgba(255,255,255,.05);
  transition: transform .28s cubic-bezier(.2,.7,.2,1), border-color .28s, box-shadow .28s; animation: rise .7s cubic-bezier(.2,.7,.2,1) both; }
.kpi:nth-child(2) { animation-delay:.07s; } .kpi:nth-child(3) { animation-delay:.14s; }
.kpi:nth-child(4) { animation-delay:.21s; } .kpi:nth-child(5) { animation-delay:.28s; } .kpi:nth-child(6) { animation-delay:.35s; }
.kpi:hover { transform: translateY(-4px); border-color: rgba(124,92,255,.6); box-shadow: 0 18px 44px rgba(124,92,255,.2); }
.kpi::after { content:""; position:absolute; inset:0; pointer-events:none; transform: translateX(-130%);
  background: linear-gradient(115deg, transparent 35%, rgba(255,255,255,.08) 48%, transparent 60%); }
.kpi:hover::after { animation: sweep .9s ease; }
.kpi-l { display:flex; align-items:center; gap:8px; color: var(--muted); font-size:.86rem; }
.kpi-l i { width:7px; height:7px; border-radius:50%; display:inline-block; }
.kpi-i { margin-left:auto; opacity:.5; cursor:help; }
.kpi-main { display:flex; align-items:center; justify-content:space-between; gap:12px; margin-top:8px; }
.kpi-v { font-size:1.95rem; font-weight:650; letter-spacing:-.035em; line-height:1.05; font-variant-numeric: tabular-nums; animation: blurIn .9s ease both; }
.kpi-s { color: var(--muted); font-size:.85rem; margin-top:5px; }
.kpi-vis { width:112px; flex:none; }
.payoff { height:8px; border-radius:6px; background: rgba(255,255,255,.10); overflow:hidden; margin-top:6px; }
.payoff i { display:block; height:100%; border-radius:6px; background: linear-gradient(90deg, #7c5cff, #a78bfa); transform-origin:left; animation: growX 1.2s cubic-bezier(.2,.7,.2,1) .2s both; }

/* ---------- баннеры ---------- */
.banners { display:grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap:12px; margin: 6px 0 14px; }
.banner { position:relative; overflow:hidden; display:flex; gap:12px; align-items:flex-start; padding:14px 16px 14px 18px; border-radius:16px;
  background: linear-gradient(135deg, rgba(255,255,255,.07), rgba(255,255,255,.025)); border:1px solid var(--bd);
  -webkit-backdrop-filter: blur(18px) saturate(150%); backdrop-filter: blur(18px) saturate(150%);
  box-shadow: 0 8px 30px rgba(0,0,0,.3); animation: slideIn .7s cubic-bezier(.2,.7,.2,1) both; transition: transform .25s ease, border-color .25s ease; }
.banner:nth-child(2) { animation-delay:.1s; } .banner:nth-child(3) { animation-delay:.2s; } .banner:nth-child(4) { animation-delay:.3s; }
.banner:hover { transform: translateY(-2px); border-color: var(--bd2); }
.banner::before { content:""; position:absolute; left:0; top:0; bottom:0; width:3px; }
.banner::after { content:""; position:absolute; inset:0; pointer-events:none; transform: translateX(-130%);
  background: linear-gradient(115deg, transparent 38%, rgba(255,255,255,.07) 50%, transparent 62%); animation: sweep 2.2s ease .6s 1 both; }
.banner-ic { flex:none; width:34px; height:34px; border-radius:11px; display:grid; place-items:center; font-size:1rem; font-weight:700; }
.banner-t { font-weight:600; font-size:.98rem; margin-bottom:2px; }
.banner-x { color:#b4b8c8; font-size:.9rem; line-height:1.45; }

/* ---------- блоки ---------- */
.panel-t { display:flex; align-items:center; gap:8px; color: var(--muted); font-size:.88rem; margin-bottom:8px; }
.panel-t i { width:7px; height:7px; border-radius:50%; display:inline-block; }
.dial { position:relative; width:100%; max-width:260px; margin: 0 auto; }
.dial-c { position:absolute; left:0; right:0; bottom:4%; text-align:center; }
.dial-v { font-size:2.6rem; font-weight:650; letter-spacing:-.04em; line-height:1; animation: blurIn 1s .2s ease both; }
.dial-l { color: var(--muted); font-size:.88rem; margin-top:2px; }
.row2 { display:flex; justify-content:space-between; align-items:baseline; gap:10px; padding: 8px 0 0; font-size:.9rem; color: var(--muted); }
.row2 b { color: var(--text); font-weight:600; font-variant-numeric: tabular-nums; }
.seg8 { display:grid; grid-template-columns: repeat(8, 1fr); gap:5px; margin: 7px 0 4px; }
.seg8 i { height:9px; border-radius:5px; background: rgba(255,255,255,.09); }
.seg8 i.on { animation: popIn .5s cubic-bezier(.2,.8,.2,1.3) both; }
.tiles { display:grid; grid-template-columns: repeat(auto-fit, minmax(96px, 1fr)); gap:10px; margin: 6px 0 12px; }
.tile { padding:10px 12px; border-radius:14px; border:1px solid var(--bd); animation: popIn .55s cubic-bezier(.2,.8,.2,1.2) both; transition: transform .2s ease; }
.tile:hover { transform: translateY(-3px) scale(1.03); }
.tile-d { color: var(--muted); font-size:.8rem; } .tile-v { font-weight:650; font-size:1.1rem; font-variant-numeric: tabular-nums; margin-top:2px; }
.tile.g { background: rgba(25,230,140,.09); border-color: rgba(25,230,140,.28); } .tile.g .tile-v { color: var(--up); }
.tile.r { background: rgba(255,59,107,.09); border-color: rgba(255,59,107,.28); } .tile.r .tile-v { color: var(--down); }
.stack { display:flex; height:30px; border-radius:10px; overflow:hidden; gap:3px; margin: 8px 0 4px; }
.stack div { display:flex; align-items:center; justify-content:center; font-size:.78rem; font-weight:600; color:#0a0a10; min-width:0;
  transform-origin:left; animation: growX 1.1s cubic-bezier(.2,.7,.2,1) both; overflow:hidden; white-space:nowrap; }

/* ---------- карта суток ---------- */
.sess { position:relative; padding: 14px 18px 12px; }
.sess-grid { display:grid; grid-template-columns: 96px 1fr; gap:8px 12px; align-items:center; position:relative; }
.sess-name { color: var(--muted); font-size:.85rem; }
.sess-track { position:relative; height:30px; border-radius:8px; overflow:hidden; background: rgba(255,255,255,.03); }
.sess-heat { display:grid; grid-template-columns: repeat(24, 1fr); height:100%; }
.sess-heat i { display:block; border-right:1px solid rgba(0,0,0,.25); transition: transform .2s ease; }
.sess-heat i:hover { transform: scaleY(1.2); }
.band { position:absolute; top:0; bottom:0; transform-origin:left; animation: growX 1.1s cubic-bezier(.2,.7,.2,1) both; border-radius:6px;
  background-image: radial-gradient(rgba(255,255,255,.55) 1.1px, transparent 1.4px); background-size: 6px 6px; }
.axis { position:relative; height:16px; font-size:.75rem; color: var(--muted); }
.axis span { position:absolute; transform: translateX(-50%); }
.nowline { position:absolute; top:0; bottom:0; width:2px; background: var(--acc); box-shadow: 0 0 10px var(--acc); animation: marker 1.8s ease-in-out infinite; z-index:2; }
.nowtag { position:absolute; top:-2px; transform: translateX(-50%); padding:2px 7px; border-radius:6px; font-size:.72rem; font-weight:700; background: var(--acc); color:#fff; z-index:3; white-space:nowrap; }

/* ---------- вкладки и поля ---------- */
button[data-baseweb="tab"] { font-size:1rem; font-weight:600; color: var(--muted); transition: color .2s ease; }
button[data-baseweb="tab"]:hover, button[data-baseweb="tab"][aria-selected="true"] { color:#fff; }
div[data-baseweb="tab-highlight"] { transition: all .32s cubic-bezier(.3,.7,.2,1); background: var(--acc) !important; }
div[data-baseweb="tab-panel"] { animation: panelIn .4s cubic-bezier(.2,.7,.2,1); }
div[data-baseweb="select"] > div, div[data-baseweb="input"] > div, div[data-testid="stNumberInputContainer"] {
  border-radius: 12px; border-color: var(--bd2); background-color: rgba(255,255,255,.04);
  transition: border-color .15s ease, box-shadow .15s ease;
}
div[data-baseweb="select"] > div:hover, div[data-baseweb="input"] > div:hover { border-color: rgba(255,255,255,.3); }
div[data-baseweb="select"] > div:focus-within, div[data-baseweb="input"] > div:focus-within { border-color: var(--acc); box-shadow: 0 0 0 3px rgba(124,92,255,.22); }
div[data-baseweb="popover"] { animation: pop .16s ease-out; transform-origin: top center; }
button[data-testid^="stBaseButton-pills"], button[data-testid^="stBaseButton-segmented_control"] {
  border-radius: 999px; border: 1px solid var(--bd2); background: rgba(255,255,255,.04);
  transition: transform .12s ease, background-color .18s ease, border-color .18s ease, box-shadow .18s ease;
}
button[data-testid^="stBaseButton-pills"]:hover, button[data-testid^="stBaseButton-segmented_control"]:hover { border-color: var(--acc); transform: translateY(-1px); }
button[data-testid="stBaseButton-pillsActive"], button[data-testid="stBaseButton-segmented_controlActive"] {
  background: rgba(124,92,255,.24); border-color: var(--acc); color:#fff; box-shadow: 0 0 16px rgba(124,92,255,.35);
}

/* ---------- кнопки ---------- */
button { transition: transform .14s cubic-bezier(.3,.7,.4,1), background-color .18s ease, border-color .18s ease, box-shadow .18s ease; }
button:active { transform: scale(.95); }
button[data-baseweb="tab"]:active { transform: scale(.98); }
.stButton > button, .stDownloadButton > button {
  background: rgba(255,255,255,.05); color: var(--text); border: 1px solid var(--bd2); border-radius: 12px; background-position: center;
  -webkit-backdrop-filter: blur(10px); backdrop-filter: blur(10px);
}
.stButton > button:hover, .stDownloadButton > button:hover {
  border-color: var(--acc); color:#fff; transform: translateY(-1px); box-shadow: 0 8px 22px rgba(124,92,255,.25);
  background: rgba(124,92,255,.12) radial-gradient(circle, transparent 1%, rgba(124,92,255,.12) 1%) center/15000%;
}
.stButton > button:active, .stDownloadButton > button:active {
  background-color: rgba(124,92,255,.42); background-size: 100%; transform: scale(.95);
  box-shadow: 0 0 0 4px rgba(124,92,255,.22); transition: background 0s, transform .12s;
}
.st-key-cv_swap button { transition: transform .3s cubic-bezier(.3,.7,.4,1); }
.st-key-cv_swap button:active { transform: rotate(180deg) scale(.92); }
.st-key-star button:active { transform: scale(.9) rotate(-8deg); }
[class*="st-key-mv_"] button, [class*="st-key-wl_"] button, [class*="st-key-sv_"] button {
  width: 100%; justify-content: flex-start; text-align: left; padding: .55rem .85rem; border-radius: 14px;
}
[class*="st-key-mv_"] button:hover, [class*="st-key-wl_"] button:hover, [class*="st-key-sv_"] button:hover { transform: translateX(5px); }
[class*="st-key-mv_"] button:active, [class*="st-key-wl_"] button:active, [class*="st-key-sv_"] button:active { transform: translateX(5px) scale(.98); }

/* ---------- значки ---------- */
.badge { display:inline-block; padding:4px 14px; border-radius:999px; font-weight:600; font-size:1rem; margin-bottom:.5rem; animation: rise .4s ease-out; }
.badge.vh { animation: rise .4s ease-out, glow 2.4s ease-in-out infinite; }
.conv-line { color: var(--muted); font-size:1.05rem; margin-top:.5rem; }
.conv-big { font-weight:700; font-size: clamp(2rem, 5vw, 3.1rem); line-height:1.1; letter-spacing:-.03em; font-variant-numeric: tabular-nums; animation: blurIn .5s ease both; }
.sub { color: var(--muted); max-width: 70ch; line-height:1.5; margin-bottom:.6rem; }

@media (prefers-reduced-motion: reduce) {
  * { animation: none !important; transition: none !important; }
  .draw { stroke-dashoffset: 0; } .fade { opacity: 1; }
}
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
def esc(x):
    """Экранирование для HTML внутри markdown ($ заменяем, чтобы не включилась формула)."""
    return _html.escape(str(x), quote=True).replace("$", "&#36;")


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


def md(htm):
    st.markdown(htm, unsafe_allow_html=True)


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


# ---------- HTML-компоненты (стекло, показатели, баннеры) ----------
_uid = [0]


def svg_spark(vals, color, h=46, area=True):
    v = np.asarray([x for x in vals if x is not None and np.isfinite(x)], dtype=float)
    if len(v) < 3:
        return ""
    if len(v) > 60:
        v = v[np.linspace(0, len(v) - 1, 60).astype(int)]
    w = 112
    lo, hi = float(v.min()), float(v.max())
    span = (hi - lo) or 1.0
    xs = np.linspace(2, w - 2, len(v))
    ys = h - 5 - (v - lo) / span * (h - 10)
    line = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in zip(xs, ys))
    _uid[0] += 1
    gid = f"sg{_uid[0]}"
    area_p = (f'<path d="{line} L{w - 2},{h} L2,{h} Z" fill="url(#{gid})" class="fade"/>' if area else "")
    return (f'<svg viewBox="0 0 {w} {h}" width="100%" height="{h}" preserveAspectRatio="none">'
            f'<defs><linearGradient id="{gid}" x1="0" y1="0" x2="0" y2="1">'
            f'<stop offset="0" stop-color="{color}" stop-opacity=".38"/>'
            f'<stop offset="1" stop-color="{color}" stop-opacity="0"/></linearGradient></defs>'
            f'{area_p}<path d="{line}" fill="none" stroke="{color}" stroke-width="2" '
            f'stroke-linecap="round" stroke-linejoin="round" pathLength="1" '
            f'vector-effect="non-scaling-stroke" class="draw"/></svg>')


def svg_gauge(p, color):
    p = float(np.clip(p, 0, 1))
    arc = "M12 62 A48 48 0 0 1 108 62"
    return (f'<svg viewBox="0 0 120 70" width="100%">'
            f'<path d="{arc}" fill="none" stroke="rgba(255,255,255,.10)" stroke-width="9" '
            f'stroke-linecap="round" pathLength="100"/>'
            f'<path d="{arc}" fill="none" stroke="{color}" stroke-width="9" stroke-linecap="round" '
            f'pathLength="100" stroke-dasharray="{p * 100:.1f} 100" class="arc"/></svg>')


def svg_dial(p, color):
    p = float(np.clip(p, 0, 1))
    arc = "M30 130 A90 90 0 0 1 210 130"
    ang = np.pi * p
    cx, cy = 120 - 90 * np.cos(ang), 130 - 90 * np.sin(ang)
    return (f'<svg viewBox="0 0 240 140" width="100%">'
            f'<defs><linearGradient id="dialg" x1="0" y1="0" x2="1" y2="0">'
            f'<stop offset="0" stop-color="#19e68c"/><stop offset=".55" stop-color="#7c5cff"/>'
            f'<stop offset="1" stop-color="#ff3b6b"/></linearGradient></defs>'
            f'<path d="{arc}" fill="none" stroke="rgba(255,255,255,.08)" stroke-width="16" '
            f'stroke-linecap="round" pathLength="100"/>'
            f'<path d="{arc}" fill="none" stroke="url(#dialg)" stroke-width="16" stroke-linecap="round" '
            f'pathLength="100" stroke-dasharray="{p * 100:.1f} 100" class="arc"/>'
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="7" fill="#fff" class="dotpop"/>'
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="13" fill="none" stroke="{color}" '
            f'stroke-width="2" opacity=".6" class="dotpop"/></svg>')


def kpi(label_, value, sub, visual="", tone="acc", info=""):
    c = TONES.get(tone, ACCENT)
    i = f'<span class="kpi-i" title="{esc(info)}">ⓘ</span>' if info else ""
    vis = f'<div class="kpi-vis">{visual}</div>' if visual else ""
    return (f'<div class="kpi"><div class="kpi-l"><i style="background:{c}"></i>{esc(label_)}{i}</div>'
            f'<div class="kpi-main"><div><div class="kpi-v">{esc(value)}</div>'
            f'<div class="kpi-s">{sub}</div></div>{vis}</div></div>')


def kpi_grid(cards):
    md('<div class="kpi-grid">' + "".join(cards) + "</div>")


def banner(title, text, tone="acc", icon="●"):
    c = TONES.get(tone, ACCENT)
    return (f'<div class="banner"><div style="position:absolute;left:0;top:0;bottom:0;width:3px;background:{c}"></div>'
            f'<div class="banner-ic" style="background:{c}26;color:{c}">{esc(icon)}</div>'
            f'<div><div class="banner-t">{esc(title)}</div><div class="banner-x">{text}</div></div></div>')


def banners(items):
    md('<div class="banners">' + "".join(items) + "</div>")


def segbar(filled, total=8, color=ACCENT):
    cells = "".join(
        f'<i class="on" style="background:{color};animation-delay:{.9 + k * .08:.2f}s"></i>' if k < filled
        else "<i></i>" for k in range(total))
    return f'<div class="seg8">{cells}</div>'


def day_tiles(items):
    cells = "".join(
        f'<div class="tile {"g" if v >= 0 else "r"}" style="animation-delay:{k * .05:.2f}s">'
        f'<div class="tile-d">{esc(d)}</div><div class="tile-v">{v:+.1f}%</div></div>'
        for k, (d, v) in enumerate(items))
    md(f'<div class="tiles">{cells}</div>')


def _norm(a):
    a = np.asarray(a, dtype=float)
    lo, hi = float(np.min(a)), float(np.max(a))
    return (a - lo) / ((hi - lo) or 1.0)


def hero_html(series, pct, regime, color, per_label):
    W, H = 1000, 380
    s = series.dropna()
    if len(s) < 5:
        return ""
    if len(s) > 240:
        s = s.iloc[np.linspace(0, len(s) - 1, 240).astype(int)]
    y = s.rolling(3, min_periods=1, center=True).mean().to_numpy()
    n = len(y)
    X = np.linspace(0, W, n)

    def pts(arr, base, amp):
        ys = H - (base * H + _norm(arr) * amp * H)
        return " ".join(f"{x:.1f},{v:.1f}" for x, v in zip(X, ys))

    ys_ = pd.Series(y)
    far = ys_.rolling(max(5, n // 8), min_periods=1, center=True).mean().to_numpy()[::-1]
    mid = np.roll(ys_.rolling(max(3, n // 22), min_periods=1, center=True).mean().to_numpy(), n // 7)
    p_far, p_mid, p_near = pts(far, .34, .24), pts(mid, .22, .32), pts(y, .10, .50)
    rs = np.random.RandomState(7)
    dust = "".join(
        f'<i class="dust" style="left:{rs.uniform(4, 96):.0f}%;top:{rs.uniform(45, 92):.0f}%;'
        f'animation-duration:{rs.uniform(7, 13):.0f}s;animation-delay:-{rs.uniform(0, 9):.0f}s"></i>'
        for _ in range(16))
    mx, mn, av = float(s.max()), float(s.min()), float(s.mean())
    return (
        '<div class="hero">'
        '<div class="hero-orb" style="width:320px;height:320px;left:8%;top:-10%;background:#7c5cff"></div>'
        '<div class="hero-orb" style="width:260px;height:260px;right:6%;top:6%;background:#ff3b6b;animation-delay:-6s"></div>'
        f'<svg class="ridge" viewBox="0 0 {W} {H}" preserveAspectRatio="none">'
        '<defs>'
        '<linearGradient id="hg1" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffffff" stop-opacity=".13"/>'
        '<stop offset="1" stop-color="#ffffff" stop-opacity="0"/></linearGradient>'
        '<linearGradient id="hg2" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#c9c4ff" stop-opacity=".20"/>'
        '<stop offset="1" stop-color="#050507" stop-opacity=".1"/></linearGradient>'
        '<linearGradient id="hg3" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#7c5cff" stop-opacity=".55"/>'
        '<stop offset=".6" stop-color="#2a1f66" stop-opacity=".35"/><stop offset="1" stop-color="#050507" stop-opacity=".6"/></linearGradient>'
        '</defs>'
        f'<polygon class="far" points="0,{H} {p_far} {W},{H}" fill="url(#hg1)"/>'
        f'<polygon class="mid" points="0,{H} {p_mid} {W},{H}" fill="url(#hg2)"/>'
        f'<polygon class="near" points="0,{H} {p_near} {W},{H}" fill="url(#hg3)"/>'
        f'<polyline class="glowline draw" points="{p_near}" fill="none" stroke="#a78bfa" stroke-width="2.4" '
        'stroke-linejoin="round" stroke-linecap="round" pathLength="1" vector-effect="non-scaling-stroke"/>'
        '</svg>'
        f'{dust}'
        '<div class="hero-center">'
        '<div class="hero-lab">Индекс волатильности рынка</div>'
        f'<div class="hero-num">{pct * 100:.0f}</div>'
        f'<div class="hero-sub">из 100 · <span style="color:{color};font-weight:600">{esc(regime)}</span></div>'
        '</div>'
        '<div class="hero-foot">'
        f'<span class="chip muted">период: {esc(per_label)}</span>'
        f'<span style="display:flex;gap:8px;flex-wrap:wrap">'
        f'<span class="chip">пик {mx:.0f}%</span><span class="chip">минимум {mn:.0f}%</span>'
        f'<span class="chip">средняя {av:.0f}%</span></span>'
        '</div></div>')


SESSIONS = [("Азия", 0, 9, "#7c5cff"), ("Европа", 7, 16, "#a78bfa"), ("США", 13, 22, "#22d3ee")]


def hourly_profile(ticker):
    d = fetch(ticker, "1mo", "1h")
    if d is None or len(d) < 100:
        return None
    idx = pd.DatetimeIndex(d["Date"])
    if idx.tz is not None:
        idx = idx.tz_convert("UTC")
    r = np.log(d["Close"] / d["Close"].shift(1)).abs().to_numpy()
    act = pd.Series(r).groupby(np.asarray(idx.hour)).mean().reindex(range(24))
    if act.isna().all() or act.mean() == 0:
        return None
    act = act.fillna(act.mean())
    return (act / act.mean()).to_numpy()


def session_html(rel):
    now = datetime.now(timezone.utc)
    frac = (now.hour + now.minute / 60) / 24
    heat = ""
    if rel is not None:
        cells = []
        for h, v in enumerate(rel):
            a = float(np.clip((v - 0.35) / 1.5, 0.10, 1.0))
            rgb = "255,59,107" if v >= 1.3 else "124,92,255"
            cells.append(f'<i style="background:rgba({rgb},{a:.2f})" title="{h:02d}:00 UTC · {v:.2f}× от среднего"></i>')
        heat = f'<div class="sess-name">Активность</div><div class="sess-track"><div class="sess-heat">{"".join(cells)}</div></div>'
    rows = ""
    for k, (name, s0, e0, col) in enumerate(SESSIONS):
        rows += (f'<div class="sess-name">{name}</div><div class="sess-track"><div class="band" '
                 f'style="left:{s0 / 24 * 100:.2f}%;width:{(e0 - s0) / 24 * 100:.2f}%;background-color:{col}33;'
                 f'animation-delay:{.15 * k:.2f}s"></div></div>')
    ov = ""
    for i in range(len(SESSIONS)):
        for j in range(i + 1, len(SESSIONS)):
            a, b = max(SESSIONS[i][1], SESSIONS[j][1]), min(SESSIONS[i][2], SESSIONS[j][2])
            if b > a:
                ov += (f'<div class="band" style="left:{a / 24 * 100:.2f}%;width:{(b - a) / 24 * 100:.2f}%;'
                       f'background-color:rgba(124,92,255,.55);animation-delay:.6s"></div>')
    rows += f'<div class="sess-name">Пересечения</div><div class="sess-track">{ov}</div>'
    axis = "".join(f'<span style="left:{h / 24 * 100:.2f}%">{h:02d}</span>' for h in range(0, 24, 3))
    left = f"calc(96px + 12px + (100% - 108px) * {frac:.4f})"
    return (f'<div class="panel sess"><div class="panel-t"><i style="background:{ACCENT}"></i>Карта суток (UTC)</div>'
            f'<div class="sess-grid">{heat}{rows}<div></div><div class="axis">{axis}</div>'
            f'<div class="nowline" style="left:{left};top:0;bottom:22px"></div>'
            f'<div class="nowtag" style="left:{left}">сейчас {now.hour:02d}:{now.minute:02d}</div></div></div>')


def session_block(ticker, name):
    rel = hourly_profile(ticker)
    md(session_html(rel))
    now_h = datetime.now(timezone.utc).hour
    active = [n for n, s, e, _ in SESSIONS if s <= now_h < e]
    txt = "Сейчас идёт: " + (", ".join(active) if active else "затишье между сессиями") + ". "
    if rel is not None:
        hi, lo = int(np.argmax(rel)), int(np.argmin(rel))
        txt += (f"{name}: самый активный час {hi:02d}:00 UTC ({(rel[hi] - 1) * 100:+.0f}% к среднему), "
                f"самый тихий {lo:02d}:00 UTC ({(rel[lo] - 1) * 100:+.0f}%).")
    else:
        txt += "Часовые данные недоступны, поэтому показаны только условные границы сессий."
    st.caption(txt + " Рынок криптовалют работает круглосуточно: сессии условные, по часам основной "
                     "торговой активности бирж региона.")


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
def market_index():
    piv = saved_pivot()
    return (piv / piv.bfill().iloc[0]).mean(axis=1)


@st.cache_data
def market_days(n=8):
    r = saved_pivot().pct_change().mean(axis=1).dropna().tail(n)
    return [(f"{d.day} {MONTHS[d.month - 1]}", float(v) * 100) for d, v in r.items()]


MONTHS = ["янв", "фев", "мар", "апр", "мая", "июн", "июл", "авг", "сен", "окт", "ноя", "дек"]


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


@st.cache_data
def vol_spark():
    h = hist.tail(60)
    out = {}
    for t in h.columns:
        s = h[t].dropna()
        if len(s) > 5:
            lo, hi = float(s.min()), float(s.max())
            out[t] = ((s - lo) / (hi - lo + 1e-12)).round(3).tolist()
    return out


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
                                 fillcolor="rgba(124,92,255,0.16)"), row=1, col=1)
        if not log_y:
            lo, hi = float(c.min()), float(c.max())
            pad = (hi - lo) * 0.08 or hi * 0.02
            fig.update_yaxes(range=[lo - pad, hi + pad], row=1, col=1)

    def line(y, name, color, width=1.4):
        fig.add_trace(go.Scatter(x=x, y=y, mode="lines", name=name,
                                 line=dict(color=color, width=width)), row=1, col=1)

    if "SMA 20" in inds:
        line(c.rolling(20).mean(), "SMA 20", "#b9a8ff")
    if "SMA 50" in inds:
        line(c.rolling(50).mean(), "SMA 50", CYAN)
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
                          line=dict(color="rgba(255,176,32,0.45)", width=1, dash="dot"),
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
                                     line=dict(color="#b9a8ff", width=1.4)), row=i, col=1)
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
                                     line=dict(color="#b9a8ff", width=1.5)), row=i, col=1)
        else:
            _, park, _ = vol_estimators(d, 30, ppy)
            fig.add_trace(go.Scatter(x=x, y=park * 100, mode="lines",
                                     name="Парк. волатильность, %",
                                     line=dict(color=CYAN, width=1.5)), row=i, col=1)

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
                             fill="tonexty", fillcolor="rgba(255,255,255,0.08)",
                             name="Мин–макс"))
    fig.add_trace(go.Scatter(x=lab, y=cone["q75"], mode="lines", line=dict(width=0),
                             showlegend=False, hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=lab, y=cone["q25"], mode="lines", line=dict(width=0),
                             fill="tonexty", fillcolor="rgba(255,255,255,0.18)",
                             name="25–75% дней"))
    fig.add_trace(go.Scatter(x=lab, y=cone["med"], mode="lines",
                             line=dict(color=MUTED, dash="dash", width=1.5), name="Медиана"))
    fig.add_trace(go.Scatter(x=lab, y=cone["now"], mode="lines+markers",
                             line=dict(color=ACCENT, width=2.5, shape="spline"),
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
                               marker_color=ACCENT, opacity=0.7, name="Факт"))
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
                               fillcolor="rgba(255,59,107,0.20)",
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
    for s, name, col in ((cc, "По закрытиям", ACCENT), (park, "Паркинсон", CYAN),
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
    price = float(s_last.iloc[-1]) if len(s_last) else 1.0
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
                             fillcolor="rgba(124,92,255,0.12)", name="95% диапазон"))
    fig.add_trace(go.Scatter(x=t, y=u1, mode="lines", line=dict(width=0),
                             showlegend=False, hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=t, y=l1, mode="lines", line=dict(width=0), fill="tonexty",
                             fillcolor="rgba(124,92,255,0.28)", name="68% диапазон"))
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

    pnl_col = UP if (pnl or 0) >= 0 else DOWN
    day_cls = "up" if day_pnl >= 0 else "down"
    kpi_grid([
        kpi("Стоимость портфеля", f"${fmt_money(total)}",
            f'<span class="{day_cls}">{"+" if day_pnl >= 0 else "−"}&#36;{fmt_money(abs(day_pnl))} за день</span>',
            tone="acc"),
        kpi("Прибыль / убыток", "н/д" if pnl is None else f"${fmt_money(pnl)}",
            "не указана цена покупки" if pnl_pct is None else
            f'<span class="{"up" if pnl_pct >= 0 else "down"}">{pnl_pct:+.1%}</span>',
            tone="up" if pnl_col == UP else "down",
            info="Считается только по позициям, где указана цена покупки."),
        kpi("Волатильность портфеля", "н/д" if sig_p is None else f"{sig_p:.0%}",
            "годовая, по ковариациям доходностей",
            svg_gauge(min((sig_p or 0) / 1.5, 1), WARN) if sig_p is not None else "", tone="warn"),
        kpi("Эффект диверсификации", "н/д" if div_ratio is None else f"{div_ratio:.2f}×",
            "чем больше, тем сильнее риск «гасится»", tone="cyan",
            info="Сумма взвешенных волатильностей монет, делённая на волатильность портфеля."),
    ])
    st.caption("Цены живые (Yahoo Finance)." if live else
               f"Живые цены недоступны, использованы сохранённые на {M['built']}.")

    colors = {t: ASSET_COLORS[i % len(ASSET_COLORS)] for i, t in enumerate(agg["t"])}
    syms = [df.loc[t, "symbol_up"] for t in agg["t"]]
    g1, g2 = st.columns(2)
    with g1:
        fig_a = go.Figure(go.Pie(labels=syms, values=agg["value"], hole=0.62, sort=False,
                                 marker=dict(colors=[colors[t] for t in agg["t"]],
                                             line=dict(color="#050507", width=2)),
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
        banners([banner("Вклад в риск не равен доле капитала",
                        f"<b>{esc(df.loc[top['t'], 'symbol_up'])}</b> занимает {top['w']:.0%} капитала, "
                        f"но даёт {top['rs']:.0%} риска портфеля.",
                        "warn" if top["rs"] > top["w"] else "up", "⚖")])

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
        items.append(f'<span class="tape-item{flash}"><span class="tape-sym">{esc(df.loc[t, "symbol_up"])}</span>'
                     f'<span class="tape-price">&#36;{fmt_price(price)}</span>'
                     f'<span class="{cls}">{chg:+.2%}</span></span>')
    if items:
        half = f'<span class="tape-half">{"".join(items)}</span>'
        delay = -(time.time() % 70)
        md(f'<div class="tape"><div class="tape-track" style="animation-delay:{delay:.1f}s">{half}{half}</div></div>')
    now = datetime.now(timezone.utc).strftime("%H:%M:%S")
    dot = "" if live else " off"
    txt = (f"Живые курсы Yahoo Finance, обновление раз в минуту · {now} UTC" if live
           else f"Живые курсы недоступны, показаны данные на {M['built']}")
    md(f'<div class="status"><span class="live-dot{dot}"></span>{txt}</div>')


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
    last, prev = float(last_row["Close"]), float(daily["Close"].iloc[-2])
    chg = last / prev - 1
    vol30 = None
    if len(daily) > 30:
        r = np.log(daily["Close"] / daily["Close"].shift(1)).dropna()
        vol30 = float(r.tail(30).std() * np.sqrt(365))
    rng_ = float((last_row["High"] - last_row["Low"]) / last_row["Close"])
    rng_series = ((daily["High"] - daily["Low"]) / daily["Close"]).tail(30)
    col = UP if chg >= 0 else DOWN
    cards = [kpi("Цена", f"${fmt_price(last)}",
                 f'<span class="{"up" if chg >= 0 else "down"}">{chg:+.2%} за день</span>',
                 svg_spark(daily["Close"].tail(30), col), "up" if chg >= 0 else "down")]
    if vol30 is not None:
        d_pp = (vol30 - expected_vol) * 100
        cards.append(kpi("Волатильность, 30 дн.", f"{vol30:.0%}",
                         f'<span class="{"down" if d_pp > 0 else "up"}">{d_pp:+.0f} п.п. к норме</span>',
                         svg_gauge(min(vol30 / max(expected_vol * 2, 0.01), 1), WARN), "warn",
                         info="Норма: ожидаемая волатильность для размера и возраста монеты."))
    cards.append(kpi("Размах последней свечи", f"{rng_:.1%}", "от минимума до максимума",
                     svg_spark(rng_series, CYAN), "cyan"))
    kpi_grid(cards)

    now = datetime.now(timezone.utc).strftime("%H:%M:%S")
    dot = "" if is_live else " off"
    txt = (f"Живые данные Yahoo Finance · {now} UTC, возможна задержка" if is_live
           else f"Живые данные недоступны, показаны сохранённые на {M['built']}")
    md(f'<div class="status"><span class="live-dot{dot}"></span>{txt}</div>')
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
    md(f'<div class="conv-line">{esc(fmt_amount(amount))} {esc(code(frm))} =</div>'
       f'<div class="conv-big">{esc(fmt_amount(result))} {esc(code(to))}</div>')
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
        name, col = "Нормально", "#ffd166"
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


def vol_rows(items, prefix):
    for t, v, dev in items:
        colr = "red" if dev > 0 else "green"
        st.button(f"**{df.loc[t, 'symbol_up']}**  {df.loc[t, 'name']} · {v:.0f}% · :{colr}[{dev:+.0f} п.п. к норме]",
                  key=f"{prefix}_{t}", on_click=set_coin, args=(t,), **BTN_KW)


def handle_table_selection(event, order, sig_key="_scr_sig"):
    try:
        rows = list(event.selection.rows)
    except Exception:
        return
    sig = (tuple(rows), tuple(order))
    if rows and st.session_state.get(sig_key) != sig:
        st.session_state[sig_key] = sig
        if rows[0] < len(order):
            st.session_state["coin_request"] = order[rows[0]]
            st.toast(f"Открыта монета: {df.loc[order[rows[0]], 'name']}", icon="📈")
            st.rerun()
    elif not rows:
        st.session_state[sig_key] = None


def render_overview():
    full, now, pct, vname, vcol = vol_index()
    p1, p2 = st.columns([1, 2])
    with p1:
        per = seg("Период на графике", ["3 мес.", "6 мес.", "1 год", "Всё"], "hero_per", default="Всё")
    days = {"3 мес.": 92, "6 мес.": 183, "1 год": 365, "Всё": None}[per]
    series = full if days is None else full[full.index >= full.index.max() - pd.Timedelta(days=days)]
    if len(series) < 5:
        series = full
    md(hero_html(series, pct, vname, vcol, per))

    c, live = get_all_close()
    c = c.ffill()
    last, prevp = c.iloc[-1], c.iloc[-2]
    chg = (last / prevp - 1).dropna()
    chg = chg[chg.index.isin(df.index)]
    up_n = int((chg > 0).sum())
    mkt = float(chg.median()) if len(chg) else 0.0
    idx = market_index()
    dd = idx / idx.cummax() - 1
    cur30 = (hist.iloc[-1]).reindex(df.index)
    over = int((cur30 > df["volatility"]).sum())
    calm = int((cur30 <= df["volatility"]).sum())

    kpi_grid([
        kpi("Индекс волатильности", f"{pct * 100:.0f}", f"{esc(vname)} · выше, чем в {pct:.0%} дней",
            svg_gauge(pct, vcol), "acc", info="Процентиль текущей медианной 30-дневной волатильности монет в истории выборки."),
        kpi("Рынок за день", f"{mkt:+.2%}", f"растут {up_n} из {len(chg)} монет",
            svg_gauge(up_n / max(len(chg), 1), UP if mkt >= 0 else DOWN), "up" if mkt >= 0 else "down",
            info="Медианное изменение цены за день по монетам выборки."),
        kpi("Медианная волатильность", f"{df['volatility'].median():.0%}", "за весь период выборки",
            svg_spark(full.tail(120), ACCENT), "acc"),
        kpi("Капитализация ×10", f"{M['b_cap'] * 100:+.1f} п.п.", f"R² {M['r2']:.0%} · {M['n']} монет",
            f'<div class="payoff" style="margin-top:14px"><i style="width:{M["r2"] * 100:.0f}%"></i></div>',
            "cyan", info="Среднее изменение годовой волатильности при росте капитализации в 10 раз и том же возрасте."),
        kpi("Рынок под максимумом", f"{dd.iloc[-1]:.1%}", f"глубже всего {dd.min():.0%}",
            svg_spark(dd.tail(120), DOWN), "down",
            info="Равновзвешенный индекс монет по сохранённым данным."),
    ])

    top_dev = (df["vs_norm"] * 100).nlargest(1)
    low_dev = (df["vs_norm"] * 100).nsmallest(1)
    items = [banner("Состояние рынка: " + vname.lower(),
                    f"Медианная 30-дневная волатильность сейчас <b>{now * 100:.0f}%</b> и выше, чем в "
                    f"<b>{pct:.0%}</b> дней выборки. Волатильнее своей нормы сейчас {over} монет из {len(df)}.",
                    "warn" if pct >= 0.6 else "up", "⚡"),
             banner("День на рынке",
                    f"Растут <b>{up_n}</b> из {len(chg)} монет, медианное изменение <b>{mkt:+.2%}</b>."
                    + ("" if live else " Показаны сохранённые данные."),
                    "up" if mkt >= 0 else "down", "↗" if mkt >= 0 else "↘")]
    if len(top_dev) and len(low_dev):
        t_hi, t_lo = top_dev.index[0], low_dev.index[0]
        items.append(banner("Что выбивается из модели",
                            f"Рискованнее всего для своего размера <b>{esc(df.loc[t_hi, 'symbol_up'])}</b> "
                            f"({top_dev.iloc[0]:+.0f} п.п.), спокойнее всего <b>{esc(df.loc[t_lo, 'symbol_up'])}</b> "
                            f"({low_dev.iloc[0]:+.0f} п.п.).", "acc", "◎"))
    banners(items)

    left, right = st.columns([2, 1], gap="medium")
    with left:
        win = seg("Окно графика рынка", ["30 дн.", "90 дн.", "Всё"], "idx_per", default="Всё")
        sub = idx if win == "Всё" else idx.tail(30 if win == "30 дн." else 90)
        v = sub * 100
        rm = v.cummax()
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=v.index, y=v, mode="lines", line=dict(width=0, shape="spline"),
                                 fill="tozeroy", fillcolor="rgba(124,92,255,0.10)", showlegend=False,
                                 hoverinfo="skip"))
        fig.add_trace(go.Scatter(x=rm.index, y=rm, mode="lines", line=dict(width=0), showlegend=False,
                                 hoverinfo="skip"))
        fig.add_trace(go.Scatter(x=v.index, y=v, mode="lines", line=dict(color="#9b83ff", width=2.6, shape="spline"),
                                 fill="tonexty", fillcolor="rgba(255,59,107,0.22)", name="Индекс рынка",
                                 hovertemplate="%{x|%d.%m.%Y}<br>%{y:.1f}<extra></extra>"))
        style(fig, 330, "Рынок и его максимумы (равновзвешенный индекс монет, старт = 100)")
        fig.update_yaxes(range=[float(v.min()) * 0.96, float(rm.max()) * 1.03])
        show(fig, key="idx_chart")
        st.caption("Красная заливка показывает, насколько рынок ниже своего прежнего максимума. "
                   f"Сохранённые данные на {M['built']}.")
    with right:
        filled = int(round(pct * 8))
        worst = cur30.dropna().nlargest(1)
        wtxt = (f"{esc(df.loc[worst.index[0], 'symbol_up'])} · {worst.iloc[0] * 100:.0f}%" if len(worst) else "н/д")
        md('<div class="panel"><div class="panel-t"><i style="background:' + ACCENT + '"></i>Состояние рынка</div>'
           f'<div class="dial">{svg_dial(pct, vcol)}<div class="dial-c"><div class="dial-v">{pct * 100:.0f}</div>'
           f'<div class="dial-l">{esc(vname)}</div></div></div>'
           f'<div class="row2"><span>Накал волатильности</span><b>{filled} из 8</b></div>{segbar(filled, 8, vcol)}'
           f'<div class="row2"><span>Волатильнее своей нормы</span><b>{over}</b></div>'
           f'<div class="row2"><span>Спокойнее своей нормы</span><b>{calm}</b></div>'
           f'<div class="row2"><span>Самая неспокойная сейчас</span><b>{wtxt}</b></div></div>')

    st.subheader("Последние дни рынка")
    day_tiles(market_days(8))
    st.caption("Среднее изменение цены по всем монетам выборки за день (сохранённые данные).")

    session_block("BTC-USD", "BTC")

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
    handle_table_selection(event, order, "_scr_sig")


# ---------- сводка волатильности ----------
def render_summary():
    vol = df["volatility"] * 100
    n = len(df)
    cur30 = (hist.iloc[-1] * 100).reindex(df.index)
    cap_b = pd.qcut(df["market_cap"].rank(method="first"), 4,
                    labels=["Мелкие", "Средние", "Крупные", "Крупнейшие"])
    age_b = pd.qcut(df["age_years"].rank(method="first"), 3, labels=["Молодые", "Средние", "Зрелые"])
    med_cap = vol.groupby(cap_b, observed=True).median()
    gap = float(med_cap["Мелкие"] - med_cap["Крупнейшие"])
    top3 = vol.nlargest(3)
    bot3 = vol.nsmallest(3)

    banners([
        banner("Главный результат выборки",
               f"Медианная волатильность у <b>крупнейших</b> монет <b>{med_cap['Крупнейшие']:.0f}%</b>, у "
               f"<b>мелких</b> {med_cap['Мелкие']:.0f}%: разница <b>{gap:+.0f} п.п.</b>"
               + (" в пользу крупных." if gap > 0 else "."), "acc" if gap > 0 else "warn", "◆"),
        banner("Самые неспокойные",
               ", ".join(f"<b>{esc(df.loc[t, 'symbol_up'])}</b> {v:.0f}%" for t, v in top3.items()), "down", "▲"),
        banner("Самые спокойные",
               ", ".join(f"<b>{esc(df.loc[t, 'symbol_up'])}</b> {v:.0f}%" for t, v in bot3.items()), "up", "▼"),
    ])

    q1, q3 = float(vol.quantile(.25)), float(vol.quantile(.75))
    hi_share = float(df["risk"].isin(["Высокий", "Очень высокий"]).mean())
    kpi_grid([
        kpi("Монет в выборке", str(n), f"период {esc(M['period_start'])} — {esc(M['period_end'])}", tone="acc"),
        kpi("Медиана", f"{vol.median():.0f}%", f"среднее {vol.mean():.0f}%",
            svg_spark(hist.median(axis=1).tail(120) * 100, ACCENT), "acc"),
        kpi("Разброс", f"{vol.min():.0f}–{vol.max():.0f}%", f"межквартильный размах {q3 - q1:.0f} п.п.", tone="cyan"),
        kpi("Доля рискованных", f"{hi_share:.0%}", "классы «высокий» и «очень высокий»",
            svg_gauge(hi_share, DOWN), "down"),
    ])

    counts = df["risk"].value_counts().reindex(RISK_ORDER).fillna(0).astype(int)
    stack = "".join(
        f'<div style="width:{max(cnt / n * 100, 3):.1f}%;background:{RISK_COLORS[r]};animation-delay:{.12 * k:.2f}s">'
        f'{cnt}</div>' for k, (r, cnt) in enumerate(counts.items()) if cnt > 0)
    legend = "".join(f'<span class="chip muted"><i style="width:8px;height:8px;border-radius:50%;display:inline-block;'
                     f'background:{RISK_COLORS[r]}"></i>{esc(r)}</span> ' for r in RISK_ORDER)
    md(f'<div class="panel"><div class="panel-t"><i style="background:{ACCENT}"></i>Монеты по классам риска</div>'
       f'<div class="stack">{stack}</div><div style="margin-top:8px;display:flex;gap:8px;flex-wrap:wrap">{legend}</div></div>')

    g1, g2 = st.columns(2)
    with g1:
        fig = go.Figure(go.Histogram(x=vol, nbinsx=24, marker_color=ACCENT, opacity=0.85,
                                     hovertemplate="%{x:.0f}%: %{y} монет<extra></extra>"))
        for val, nm, col in ((vol.median(), "медиана", WARN), (q1, "25%", MUTED), (q3, "75%", MUTED)):
            fig.add_vline(x=float(val), line_dash="dot", line_color=col,
                          annotation_text=nm, annotation_font_color=col)
        style(fig, 340, "Распределение волатильности монет")
        fig.update_layout(xaxis_title="Годовая волатильность, %", yaxis_title="Монет", bargap=0.06)
        show(fig, key="sum_hist")
    with g2:
        bx = pd.DataFrame({"v": vol, "g": cap_b.astype(str)})
        fig2 = px.box(bx, x="g", y="v", points="all",
                      category_orders={"g": ["Мелкие", "Средние", "Крупные", "Крупнейшие"]},
                      color_discrete_sequence=[ACCENT])
        style(fig2, 340, "Волатильность по группам капитализации")
        fig2.update_layout(xaxis_title="", yaxis_title="Годовая волатильность, %")
        show(fig2, key="sum_box_cap")

    g3, g4 = st.columns(2)
    with g3:
        bx2 = pd.DataFrame({"v": vol, "g": age_b.astype(str)})
        fig3 = px.box(bx2, x="g", y="v", points="all",
                      category_orders={"g": ["Молодые", "Средние", "Зрелые"]},
                      color_discrete_sequence=[CYAN])
        style(fig3, 320, "Волатильность по возрасту монеты")
        fig3.update_layout(xaxis_title="", yaxis_title="Годовая волатильность, %")
        show(fig3, key="sum_box_age")
    with g4:
        mc = vol.groupby(cap_b, observed=True).median().reindex(["Мелкие", "Средние", "Крупные", "Крупнейшие"])
        fig4 = go.Figure(go.Bar(x=list(mc.index), y=mc.values, marker_color=[RISK_COLORS["Очень высокий"],
                                RISK_COLORS["Высокий"], RISK_COLORS["Средний"], RISK_COLORS["Низкий"]],
                                hovertemplate="%{x}: %{y:.0f}%<extra></extra>"))
        style(fig4, 320, "Медианная волатильность по группам капитализации")
        fig4.update_layout(yaxis_title="%")
        show(fig4, key="sum_bar_cap")

    st.subheader("Тепловая карта волатильности по месяцам")
    h1, h2 = st.columns(2)
    n_show = h1.select_slider("Сколько крупнейших монет показывать", options=sorted({min(20, n), min(40, n), n}),
                              value=min(40, n), key="sum_heat_n")
    with h2:
        sort_by = seg("Сортировка", ["По капитализации", "По волатильности"], "sum_heat_sort")
    mon = (hist * 100).resample("MS").mean()
    tick = list(df.head(n_show).index)
    tick = [t for t in tick if t in mon.columns]
    if sort_by == "По волатильности":
        tick = sorted(tick, key=lambda t: -float(df.loc[t, "volatility"]))
    z = mon[tick].T
    fig5 = go.Figure(go.Heatmap(
        z=z.values, x=[f"{MONTHS[d.month - 1]} {d.year}" for d in z.columns],
        y=[df.loc[t, "symbol_up"] for t in tick],
        colorscale=[[0, "#0c0a1a"], [0.35, "#3a2a8f"], [0.7, "#7c5cff"], [1, "#ff3b6b"]],
        colorbar=dict(title="%"), hovertemplate="%{y} · %{x}: %{z:.0f}%<extra></extra>"))
    style(fig5, int(min(900, 22 * len(tick) + 130)))
    fig5.update_yaxes(autorange="reversed")
    show(fig5, key="sum_heat")
    st.caption("Каждая клетка: средняя 30-дневная волатильность монеты за месяц. Тёмные клетки спокойнее, "
               "красные неспокойнее. Хорошо видны общие всплески рынка, когда краснеют все строки сразу.")

    st.subheader("Рейтинг всех монет по волатильности")
    r1, r2 = st.columns([2, 3])
    qtxt = r1.text_input("Поиск", placeholder="Название или тикер", key="sum_q", label_visibility="collapsed")
    levels = r2.pills("Риск", RISK_ORDER, selection_mode="multi", default=RISK_ORDER,
                      key="sum_lv", label_visibility="collapsed") if hasattr(st, "pills") else RISK_ORDER
    rd = df.assign(vol_pct=vol, cur=cur30).sort_values("vol_pct", ascending=False)
    rd = rd[rd["risk"].isin(levels or RISK_ORDER)]
    if qtxt:
        qq = qtxt.strip().lower()
        rd = rd[rd["name"].str.lower().str.contains(qq) | rd["symbol_up"].str.lower().str.contains(qq)]
    if rd.empty:
        st.info("Ничего не найдено. Измени поиск или фильтры.")
    else:
        vs = vol_spark()
        rank_all = vol.rank(ascending=False, method="min").astype(int)
        table = pd.DataFrame({
            "Лого": rd["image"].where(rd["image"].astype(str).str.startswith("http"), None),
            "#": rank_all.reindex(rd.index),
            "Монета": rd["name"] + " · " + rd["symbol_up"],
            "Волатильность, %": rd["vol_pct"].round(0),
            "Ожидаемая, %": (rd["expected_vol"] * 100).round(0),
            "Отклонение, п.п.": (rd["vs_norm"] * 100).round(0),
            "Сейчас (30 дн.), %": rd["cur"].round(0),
            "Сейчас к норме, %": ((rd["cur"] / rd["vol_pct"] - 1) * 100).round(0),
            "60 дней": [vs.get(t) for t in rd.index],
            "Риск": rd["risk"],
            "Капитализация, млрд $": (rd["market_cap"] / 1e9).round(2),
        })
        order = list(rd.index)
        vmax = float(max(150, table["Волатильность, %"].max()))
        event = st.dataframe(
            table, hide_index=True, height=560, on_select="rerun", selection_mode="single-row",
            key="sum_table",
            column_config={
                "Лого": st.column_config.ImageColumn(" ", width="small"),
                "Волатильность, %": st.column_config.ProgressColumn(
                    "Волатильность, %", min_value=0, max_value=vmax, format="%.0f"),
                "60 дней": st.column_config.LineChartColumn("Волатильность, 60 дн.", y_min=0, y_max=1),
            })
        st.caption("Кликни по строке, чтобы открыть монету. «Сейчас к норме» показывает, насколько текущая "
                   "30-дневная волатильность выше или ниже средней за весь период.")
        handle_table_selection(event, order, "_sum_sig")
        st.download_button("Скачать рейтинг (CSV)", table.drop(columns=["Лого", "60 дней"]).to_csv(index=False)
                           .encode("utf-8-sig"), "volatility_ranking.csv", "text/csv", key="sum_dl")

    b1, b2 = st.columns(2, gap="medium")
    with b1:
        st.subheader("Самые неспокойные")
        vol_rows([(t, float(vol[t]), float(df.loc[t, "vs_norm"] * 100)) for t in vol.nlargest(5).index], "sv_hi")
    with b2:
        st.subheader("Самые спокойные")
        vol_rows([(t, float(vol[t]), float(df.loc[t, "vs_norm"] * 100)) for t in vol.nsmallest(5).index], "sv_lo")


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
md('<div class="topbar"><div class="brand">'
   '<svg width="28" height="28" viewBox="0 0 26 26"><rect width="26" height="26" rx="8" fill="#7c5cff"/>'
   '<polyline points="4,15 8,15 11,7 14,20 17,11 19,15 22,15" fill="none" stroke="#fff" '
   'stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>'
   'vola<span class="brand-sub">crypto risk terminal</span></div>'
   f'<div class="topnote">{M["n"]} монет · {M["period_start"][:4]}–{M["period_end"][:4]}</div></div>')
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

tab1, tab2, tab3, tab4, tab5, tab6, tab7, tab8, tab9 = st.tabs(
    ["Обзор", "Сводка", "Монета", "Графики", "Риск", "Портфель", "Рынок", "Конвертер",
     "Как это работает"])

with tab1:
    render_overview()

with tab2:
    render_summary()

# ---------- Монета ----------
with tab3:
    head_logo, head_text = st.columns([1, 9])
    img = row.get("image")
    if isinstance(img, str) and img.startswith("http"):
        head_logo.image(img, width=56)
    head_text.markdown(f"### {row['name']} ({row['symbol_up']})")
    head_text.caption(f"Место по капитализации: #{int(row['market_cap_rank'])}, "
                      f"около {row['market_cap'] / 1e9:.1f} млрд $, "
                      f"возраст данных {row['age_years']:.1f} лет")

    pct_rank = float((df["volatility"] < row["volatility"]).mean())
    dev = float(row["vs_norm"] * 100)
    if dev > 5:
        banners([banner("Рискованнее нормы", f"<b>{esc(row['symbol_up'])}</b> волатильнее, чем обычно бывает при таком "
                        f"размере и возрасте: <b>{dev:+.0f} п.п.</b> к модели. Рискованнее {pct_rank:.0%} монет выборки.",
                        "down", "▲")])
    elif dev < -5:
        banners([banner("Спокойнее нормы", f"<b>{esc(row['symbol_up'])}</b> спокойнее, чем обычно бывает при таком "
                        f"размере и возрасте: <b>{dev:+.0f} п.п.</b> к модели. Рискованнее {pct_rank:.0%} монет выборки.",
                        "up", "▼")])
    else:
        banners([banner("Риск близок к норме", f"<b>{esc(row['symbol_up'])}</b> ведёт себя так, как модель ожидает для "
                        f"размера и возраста ({dev:+.0f} п.п.). Рискованнее {pct_rank:.0%} монет выборки.", "acc", "◎")])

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
                    {"range": [0, q1], "color": "rgba(25,230,140,0.16)"},
                    {"range": [q1, q2], "color": "rgba(255,209,102,0.16)"},
                    {"range": [q2, q3], "color": "rgba(255,159,67,0.16)"},
                    {"range": [q3, vmax_g], "color": "rgba(255,59,107,0.16)"},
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
        md(f'<span class="badge{vh}" style="background:{color}22;color:{color};'
           f'border:1px solid {color}">Риск: {esc(row["risk"])}</span>')
        st.caption("Уровень относителен: монета сравнивается только с другими "
                   "криптовалютами выборки, а не с акциями или облигациями.")
        st.metric("Ожидаемая для размера и возраста", f"{row['expected_vol']:.0%}",
                  delta=f"{row['vs_norm'] * 100:+.0f} п.п. к норме", delta_color="inverse")

    st.subheader("Сейчас на рынке")
    live_panel(coin, float(row["expected_vol"]))

    st.subheader("Активность по часам суток")
    session_block(coin, row["symbol_up"])

    with st.expander("Где монета среди остальных"):
        others = df.drop(coin)
        fig_p = go.Figure()
        fig_p.add_trace(go.Scatter(
            x=others["log_cap"], y=others["volatility"] * 100, mode="markers",
            text=others["name"], name="Другие монеты",
            marker=dict(size=8, color="#6a58c9", opacity=0.6),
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
                                       line=dict(color=color, width=2, shape="spline"), name=row["symbol_up"]))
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
with tab4:
    t_head, t_auto = st.columns([3, 1])
    t_head.subheader(f"{row['name']}: графики и инструменты")
    auto = t_auto.toggle("Автообновление", key="st_auto", help="Перерисовывать график раз в минуту")
    studio(coin, auto)

# ---------- Риск ----------
with tab5:
    st.subheader(f"{row['name']}: волатильность и риск")
    risk_tools(coin)

# ---------- Портфель ----------
with tab6:
    st.subheader("Портфель")
    portfolio_tab()

# ---------- Рынок ----------
with tab7:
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
with tab8:
    st.subheader("Конвертер валют и криптовалют")
    st.caption("Курсы обновляются раз в минуту. Можно переводить монеты в валюты, "
               "валюты в монеты и монеты друг в друга.")
    converter()

# ---------- Как это работает ----------
with tab9:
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

**Что живое, а что нет:** цены, лента, свечи, графики, инструменты риска, портфель, карта
суток и конвертер обновляются по данным Yahoo Finance. Модель, рейтинг риска, индекс
волатильности рынка, сводка и вкладка «Рынок» посчитаны по сохранённым данным на {M['built']}.

**Индекс волатильности рынка:** процентиль текущей медианной 30-дневной волатильности
монет выборки относительно всей её истории (0 это самый спокойный период, 100 самый
беспокойный).

**Сводка:** рейтинг всех монет по волатильности, распределение, сравнение групп по
капитализации и возрасту, тепловая карта по месяцам.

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
