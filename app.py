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

st.set_page_config(page_title="Crypto Risk", page_icon="📊", layout="wide")

st.markdown("""
<style>
div[data-testid="stMetric"] {
    background: #1a1f2b; border: 1px solid #2a3142;
    border-radius: 12px; padding: 14px 16px;
}
.hero {
    font-size: 2.2rem; font-weight: 800; line-height: 1.2; margin-bottom: 0.2rem;
    background: linear-gradient(90deg, #00d4aa, #5b8def);
    -webkit-background-clip: text; -webkit-text-fill-color: transparent;
}
.sub { color: #8b93a7; margin-bottom: 1.2rem; }
.badge {
    display: inline-block; padding: 6px 16px; border-radius: 999px;
    font-weight: 700; font-size: 1.1rem; margin-bottom: 0.6rem;
}
</style>
""", unsafe_allow_html=True)

BASE = Path(__file__).parent
TRANSPARENT = "rgba(0,0,0,0)"
RISK_ORDER = ["Низкий", "Средний", "Высокий", "Очень высокий"]
RISK_COLORS = {"Низкий": "#2ecc71", "Средний": "#f1c40f",
               "Высокий": "#e67e22", "Очень высокий": "#e74c3c"}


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


def label(t):
    return f"{df.loc[t, 'name']} · {df.loc[t, 'symbol_up']}"


def fmt_price(p):
    if p >= 1:
        return f"{p:,.2f}"
    if p >= 0.01:
        return f"{p:.4f}"
    return f"{p:.8f}"


def fmt_p(p):
    return "p < 0,001" if p < 0.001 else f"p = {p:.3f}".replace(".", ",")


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
    rng = (last_row["High"] - last_row["Low"]) / last_row["Close"]
    c3.metric("Размах последней свечи", f"{rng:.1%}")

    now = datetime.now(timezone.utc).strftime("%H:%M:%S")
    if is_live:
        st.caption(f"🟢 Живые данные Yahoo Finance, обновление каждую минуту. "
                   f"Последний запрос: {now} UTC. Возможна задержка.")
    else:
        st.caption(f"🟠 Живые данные недоступны, показаны сохранённые "
                   f"на {M['built']}.")

    mode = st.radio("Свечи",
                    ["1 час · 7 дней", "1 день · 30 дней",
                     "1 день · 90 дней", "1 день · 180 дней"],
                    index=2, horizontal=True, key="candle_mode")
    if mode.startswith("1 час"):
        d = fetch(coin, "7d", "1h")
        if d is None:
            st.info("Часовые данные недоступны, показаны дневные.")
            d, n = daily, 30
        else:
            n = len(d)
    else:
        d = daily
        n = int(mode.split("·")[1].split()[0])

    d = d.copy()
    d["MA20"] = d["Close"].rolling(20).mean()
    d = d.tail(n)

    has_vol = ("Volume" in d.columns and d["Volume"].notna().any()
               and d["Volume"].sum() > 0)
    if has_vol:
        fig = make_subplots(rows=2, cols=1, shared_xaxes=True,
                            row_heights=[0.75, 0.25], vertical_spacing=0.03)
    else:
        fig = make_subplots(rows=1, cols=1)

    fig.add_trace(go.Candlestick(
        x=d["Date"], open=d["Open"], high=d["High"], low=d["Low"], close=d["Close"],
        increasing_line_color="#2ecc71", increasing_fillcolor="#2ecc71",
        decreasing_line_color="#e74c3c", decreasing_fillcolor="#e74c3c",
        name="Цена"), row=1, col=1)
    fig.add_trace(go.Scatter(x=d["Date"], y=d["MA20"], mode="lines",
                             line=dict(color="#5b8def", width=1.5),
                             name="Средняя (20 свечей)"), row=1, col=1)
    if has_vol:
        colors = np.where(d["Close"] >= d["Open"], "#2ecc71", "#e74c3c").tolist()
        fig.add_trace(go.Bar(x=d["Date"], y=d["Volume"], marker_color=colors,
                             opacity=0.5, name="Объём"), row=2, col=1)

    fig.update_xaxes(rangeslider_visible=False)
    fig.update_layout(template="plotly_dark", height=520,
                      paper_bgcolor=TRANSPARENT, plot_bgcolor=TRANSPARENT,
                      margin=dict(l=10, r=10, t=10, b=10),
                      legend=dict(orientation="h", y=1.05),
                      yaxis_title="Цена, $")
    st.plotly_chart(fig)
    st.caption("Зелёная свеча: цена за период выросла, красная: упала. "
               "Тонкие линии показывают минимум и максимум: чем длиннее свеча, "
               "тем выше волатильность. Синяя линия это скользящая средняя.")


def hbar(d, title, col):
    fig = go.Figure(go.Bar(
        x=d["vs_norm"] * 100, y=d["symbol_up"], orientation="h", marker_color=col,
        hovertemplate="%{y}: %{x:+.0f} п.п.<extra></extra>"))
    fig.update_layout(template="plotly_dark", height=380, title=title,
                      paper_bgcolor=TRANSPARENT, plot_bgcolor=TRANSPARENT,
                      yaxis=dict(autorange="reversed"),
                      xaxis_title="Отклонение от нормы, п.п.",
                      margin=dict(l=10, r=10, t=50, b=10))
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
    fig_t.update_layout(template="plotly_dark", height=480,
                        paper_bgcolor=TRANSPARENT,
                        margin=dict(l=0, r=0, t=10, b=0))
    st.plotly_chart(fig_t)

    st.subheader("Факт против ожидания модели")
    st.caption("Точка выше пунктирной линии: монета рискованнее, чем ожидается "
               "для её размера и возраста. Ниже: спокойнее.")
    sc = fdf.assign(exp=fdf["expected_vol"] * 100, act=fdf["volatility"] * 100)
    fig_s = px.scatter(sc, x="exp", y="act", color="risk",
                       category_orders={"risk": RISK_ORDER},
                       color_discrete_map=RISK_COLORS, hover_name="name",
                       hover_data={"exp": ":.0f", "act": ":.0f", "risk": False},
                       labels={"exp": "Ожидаемая волатильность, %",
                               "act": "Фактическая волатильность, %",
                               "risk": "Риск"})
    lo = float(min(sc["exp"].min(), sc["act"].min()))
    hi = float(max(sc["exp"].max(), sc["act"].max()))
    fig_s.add_shape(type="line", x0=lo, y0=lo, x1=hi, y1=hi,
                    line=dict(color="white", dash="dash"))
    fig_s.update_traces(marker=dict(size=10, opacity=0.85))
    fig_s.update_layout(template="plotly_dark", height=460,
                        paper_bgcolor=TRANSPARENT, plot_bgcolor=TRANSPARENT,
                        margin=dict(l=10, r=10, t=10, b=10))
    st.plotly_chart(fig_s)

    b1, b2 = st.columns(2)
    b1.plotly_chart(hbar(fdf.nlargest(10, "vs_norm"),
                         "Рискованнее нормы (топ-10)", "#e74c3c"))
    b2.plotly_chart(hbar(fdf.nsmallest(10, "vs_norm"),
                         "Спокойнее нормы (топ-10)", "#2ecc71"))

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
                       "crypto_risk.csv", "text/csv")


# ---------- шапка ----------
st.markdown('<div class="hero">Индикатор волатильности криптовалют</div>',
            unsafe_allow_html=True)
st.markdown(f'<div class="sub">Как размер и возраст монеты связаны с риском · '
            f'{M["n"]} монет · данные {M["period_start"]} — {M["period_end"]}</div>',
            unsafe_allow_html=True)

k1, k2, k3, k4 = st.columns(4)
k1.metric("Монет в выборке", len(df))
k2.metric("Медианная волатильность", f"{df['volatility'].median():.0%}")
k3.metric("Капитализация ×10", f"{M['b_cap'] * 100:+.1f} п.п.",
          help="Среднее изменение годовой волатильности при росте капитализации "
               "в 10 раз и том же возрасте (по модели).")
k4.metric("Объяснено моделью", f"{M['r2']:.0%}")

tab1, tab2, tab3, tab4 = st.tabs(["Монета", "Рынок", "Сравнение", "Как это работает"])

# ---------- вкладка «Монета» ----------
with tab1:
    coin = st.selectbox("Выбери монету (можно набирать название)",
                        list(df.index), format_func=label)
    row = df.loc[coin]
    color = RISK_COLORS.get(row["risk"], "#999999")

    head_logo, head_text = st.columns([1, 9])
    img = row.get("image")
    if isinstance(img, str) and img.startswith("http"):
        head_logo.image(img, width=60)
    head_text.markdown(f"### {row['name']} ({row['symbol_up']})")
    head_text.caption(f"Место по капитализации: #{int(row['market_cap_rank'])} · "
                      f"около {row['market_cap'] / 1e9:.1f} млрд $ · "
                      f"возраст данных: {row['age_years']:.1f} лет")

    left, right = st.columns(2)
    with left:
        q1, q2, q3 = (df["volatility"].quantile([0.25, 0.5, 0.75]) * 100).tolist()
        vmax_g = max(df["volatility"].max(), row["volatility"]) * 100 * 1.1
        gauge = go.Figure(go.Indicator(
            mode="gauge+number",
            value=row["volatility"] * 100,
            number={"suffix": "%", "font": {"size": 44}},
            title={"text": "Годовая волатильность"},
            gauge={
                "axis": {"range": [0, vmax_g]},
                "bar": {"color": color},
                "steps": [
                    {"range": [0, q1], "color": "rgba(46,204,113,0.30)"},
                    {"range": [q1, q2], "color": "rgba(241,196,15,0.30)"},
                    {"range": [q2, q3], "color": "rgba(230,126,34,0.30)"},
                    {"range": [q3, vmax_g], "color": "rgba(231,76,60,0.30)"},
                ],
                "threshold": {"line": {"color": "white", "width": 4},
                              "thickness": 0.85,
                              "value": row["expected_vol"] * 100},
            }))
        gauge.update_layout(template="plotly_dark", height=300,
                            paper_bgcolor=TRANSPARENT,
                            margin=dict(l=20, r=20, t=60, b=10))
        st.plotly_chart(gauge)
        st.caption("Белая черта: ожидаемая волатильность для размера и возраста монеты.")

    with right:
        st.markdown(
            f'<span class="badge" style="background:{color}22;color:{color};'
            f'border:1px solid {color}">Риск: {row["risk"]}</span>',
            unsafe_allow_html=True)
        st.caption("Уровень относителен: монета сравнивается только с другими "
                   "криптовалютами выборки, а не с акциями или облигациями.")
        st.metric("Ожидаемая для размера и возраста", f"{row['expected_vol']:.0%}",
                  delta=f"{row['vs_norm'] * 100:+.0f} п.п. к норме",
                  delta_color="inverse")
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

    st.subheader("Где монета среди остальных")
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
    fig_p.update_layout(template="plotly_dark", height=420,
                        paper_bgcolor=TRANSPARENT, plot_bgcolor=TRANSPARENT,
                        xaxis_title="log10 рыночной капитализации",
                        yaxis_title="Годовая волатильность, %",
                        margin=dict(l=10, r=10, t=10, b=10),
                        legend=dict(orientation="h", y=1.08))
    st.plotly_chart(fig_p)

    st.subheader("Как менялась волатильность")
    if coin in hist.columns:
        show_btc = st.checkbox("Сравнить с BTC", value=(coin != "BTC-USD"))
        fig_h = go.Figure()
        fig_h.add_trace(go.Scatter(x=hist.index, y=hist[coin] * 100, mode="lines",
                                   line=dict(color=color, width=2),
                                   name=row["symbol_up"]))
        if show_btc and coin != "BTC-USD" and "BTC-USD" in hist.columns:
            fig_h.add_trace(go.Scatter(x=hist.index, y=hist["BTC-USD"] * 100,
                                       mode="lines", opacity=0.6,
                                       line=dict(color="#8b93a7", width=1.5),
                                       name="BTC"))
        fig_h.add_hline(y=row["expected_vol"] * 100, line_dash="dash",
                        line_color="white",
                        annotation_text="Норма для размера и возраста")
        fig_h.update_layout(template="plotly_dark", height=380,
                            paper_bgcolor=TRANSPARENT, plot_bgcolor=TRANSPARENT,
                            yaxis_title="Волатильность, % (окно 30 дней)",
                            margin=dict(l=10, r=10, t=10, b=10),
                            legend=dict(orientation="h", y=1.1))
        st.plotly_chart(fig_h)
    else:
        st.warning("Для этой монеты нет истории волатильности.")

    st.markdown("---")
    monthly = row["volatility"] / (12 ** 0.5)
    amount = st.number_input("Сумма вложения, €", min_value=10,
                             max_value=10000, value=100)
    st.write(f"Типичное месячное колебание: около ±{monthly:.0%}. "
             f"Для {amount} € это примерно от {amount * (1 - monthly):.0f} "
             f"до {amount * (1 + monthly):.0f} €.")
    st.caption("Это типичный месяц (одно стандартное отклонение). "
               "Бывают месяцы с гораздо большими колебаниями.")

# ---------- вкладка «Рынок» ----------
with tab2:
    n_all = len(df)
    f1, f2 = st.columns(2)
    levels = f1.multiselect("Уровень риска", RISK_ORDER, default=RISK_ORDER)
    opts = sorted({min(10, n_all), min(25, n_all), min(50, n_all), n_all})
    top = f2.select_slider("Сколько крупнейших монет показывать",
                           options=opts, value=n_all)
    fdf = df.head(top)
    fdf = fdf[fdf["risk"].isin(levels)]
    if fdf.empty:
        st.warning("С такими фильтрами монет нет. Измени условия.")
    else:
        render_market(fdf)

# ---------- вкладка «Сравнение» ----------
with tab3:
    default = [t for t in ["BTC-USD", "ETH-USD", "SOL-USD"] if t in df.index]
    picks = st.multiselect("Выбери от 2 до 4 монет", list(df.index),
                           default=default, format_func=label, max_selections=4)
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

        days_cmp = st.radio("Период, дней", [30, 90, 180], index=1,
                            horizontal=True, key="cmp_days")
        prc = (ohlc_saved[ohlc_saved["Ticker"].isin(picks)]
               .pivot(index="Date", columns="Ticker", values="Close")
               .tail(days_cmp))
        norm = prc / prc.bfill().iloc[0] * 100
        fig_n = go.Figure()
        for t in picks:
            if t in norm.columns:
                fig_n.add_trace(go.Scatter(x=norm.index, y=norm[t], mode="lines",
                                           name=label(t)))
        fig_n.update_layout(template="plotly_dark", height=380,
                            paper_bgcolor=TRANSPARENT, plot_bgcolor=TRANSPARENT,
                            title="Цена, начало периода = 100",
                            margin=dict(l=10, r=10, t=50, b=10),
                            legend=dict(orientation="h", y=-0.15))
        st.plotly_chart(fig_n)
        st.caption(f"Сохранённые данные на {M['built']}.")

        fig_v = go.Figure()
        for t in picks:
            if t in hist.columns:
                fig_v.add_trace(go.Scatter(x=hist.index, y=hist[t] * 100,
                                           mode="lines", name=label(t)))
        fig_v.update_layout(template="plotly_dark", height=380,
                            paper_bgcolor=TRANSPARENT, plot_bgcolor=TRANSPARENT,
                            title="Волатильность, % (окно 30 дней)",
                            margin=dict(l=10, r=10, t=50, b=10),
                            legend=dict(orientation="h", y=-0.15))
        st.plotly_chart(fig_v)

# ---------- вкладка «Как это работает» ----------
with tab4:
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

**Что живое, а что нет:** цена, свечи и 30-дневная волатильность на вкладке
«Монета» обновляются каждую минуту по данным Yahoo Finance. Модель, рейтинг риска и
вкладки «Рынок» и «Сравнение» посчитаны по сохранённым данным на {M['built']}.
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
""")

st.caption("Не является инвестиционной рекомендацией. Данные: Yahoo Finance, "
           "[CoinGecko](https://www.coingecko.com).")
