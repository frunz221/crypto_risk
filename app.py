import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import yfinance as yf
from plotly.subplots import make_subplots
from datetime import datetime, timezone
from pathlib import Path

st.set_page_config(page_title="Индикатор волатильности", page_icon="📊", layout="wide")

st.markdown("""
<style>
div[data-testid="stMetric"] {
    background: #1a1f2b; border: 1px solid #2a3142;
    border-radius: 12px; padding: 14px 16px;
}
.hero {
    font-size: 2.1rem; font-weight: 800; line-height: 1.2; margin-bottom: 0.2rem;
    background: linear-gradient(90deg, #00d4aa, #5b8def);
    -webkit-background-clip: text; -webkit-text-fill-color: transparent;
}
.sub { color: #8b93a7; margin-bottom: 1rem; }
.badge {
    display: inline-block; padding: 6px 16px; border-radius: 999px;
    font-weight: 700; font-size: 1.1rem; margin-bottom: 0.6rem;
}
</style>
""", unsafe_allow_html=True)

BASE = Path(__file__).parent
df = pd.read_csv(BASE / "crypto_data.csv", index_col=0)
hist = pd.read_csv(BASE / "vol_history.csv", index_col=0, parse_dates=True)
ohlc_saved = pd.read_csv(BASE / "ohlc.csv", parse_dates=["Date"])

RISK_COLORS = {"Низкий": "#2ecc71", "Средний": "#f1c40f",
               "Высокий": "#e67e22", "Очень высокий": "#e74c3c"}
TRANSPARENT = "rgba(0,0,0,0)"


def fmt_price(p):
    if p >= 1:
        return f"{p:,.2f}"
    if p >= 0.01:
        return f"{p:.4f}"
    return f"{p:.8f}"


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
                   f"Последний запрос: {now} UTC. Данные могут идти с задержкой.")
    else:
        st.caption("🟠 Живые данные недоступны, показаны сохранённые данные "
                   "на 12.12.2026.")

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


st.markdown('<div class="hero">Индикатор волатильности криптовалют</div>',
            unsafe_allow_html=True)
st.markdown('<div class="sub">Как размер и возраст монеты связаны с риском</div>',
            unsafe_allow_html=True)

tab1, tab2, tab3 = st.tabs(["Монета", "Рынок", "Как это работает"])

with tab1:
    coin = st.selectbox("Выбери монету", df.index)
    row = df.loc[coin]
    color = RISK_COLORS.get(row["risk"], "#999999")

    left, right = st.columns([1, 1])
    with left:
        q1, q2, q3 = (df["volatility"].quantile([0.25, 0.5, 0.75]) * 100).tolist()
        vmax = max(df["volatility"].max(), row["volatility"]) * 100 * 1.1
        gauge = go.Figure(go.Indicator(
            mode="gauge+number",
            value=row["volatility"] * 100,
            number={"suffix": "%", "font": {"size": 44}},
            title={"text": "Годовая волатильность"},
            gauge={
                "axis": {"range": [0, vmax]},
                "bar": {"color": color},
                "steps": [
                    {"range": [0, q1], "color": "rgba(46,204,113,0.30)"},
                    {"range": [q1, q2], "color": "rgba(241,196,15,0.30)"},
                    {"range": [q2, q3], "color": "rgba(230,126,34,0.30)"},
                    {"range": [q3, vmax], "color": "rgba(231,76,60,0.30)"},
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
        st.write(f"Капитализация: около {row['market_cap'] / 1e9:.1f} млрд $. "
                 f"**{coin}** рискованнее, чем {pct:.0%} монет выборки.")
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
    fig_s = go.Figure()
    fig_s.add_trace(go.Scatter(
        x=others["log_cap"], y=others["volatility"] * 100, mode="markers",
        text=others.index, name="Другие монеты",
        marker=dict(size=9, color="#5b8def", opacity=0.7),
        hovertemplate="%{text}<br>Волатильность: %{y:.0f}%<extra></extra>"))
    fig_s.add_trace(go.Scatter(
        x=[row["log_cap"]], y=[row["volatility"] * 100], mode="markers+text",
        text=[coin], textposition="top center", name=coin,
        marker=dict(size=16, color=color, line=dict(width=2, color="white"))))
    fig_s.update_layout(template="plotly_dark", height=420,
                        paper_bgcolor=TRANSPARENT, plot_bgcolor=TRANSPARENT,
                        xaxis_title="log10 рыночной капитализации",
                        yaxis_title="Годовая волатильность, %",
                        margin=dict(l=10, r=10, t=10, b=10),
                        legend=dict(orientation="h", y=1.08))
    st.plotly_chart(fig_s)

    st.subheader("Как менялась волатильность")
    if coin in hist.columns:
        show_btc = st.checkbox("Сравнить с BTC", value=(coin != "BTC-USD"))
        fig_h = go.Figure()
        fig_h.add_trace(go.Scatter(x=hist.index, y=hist[coin] * 100, mode="lines",
                                   line=dict(color=color, width=2), name=coin))
        if show_btc and coin != "BTC-USD" and "BTC-USD" in hist.columns:
            fig_h.add_trace(go.Scatter(x=hist.index, y=hist["BTC-USD"] * 100,
                                       mode="lines", opacity=0.6,
                                       line=dict(color="#8b93a7", width=1.5),
                                       name="BTC-USD"))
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

with tab2:
    st.subheader("Кто рискованнее и спокойнее своей нормы")
    st.caption("Отклонение фактической волатильности от ожидаемой для размера и "
               "возраста. Красное: рискованнее нормы, зелёное: спокойнее.")
    s = (df["vs_norm"] * 100).sort_values()
    fig_b = go.Figure(go.Bar(
        x=s.values, y=s.index, orientation="h",
        marker_color=np.where(s.values > 0, "#e74c3c", "#2ecc71").tolist(),
        hovertemplate="%{y}: %{x:+.0f} п.п.<extra></extra>"))
    fig_b.update_layout(template="plotly_dark", height=max(400, 22 * len(s) + 100),
                        paper_bgcolor=TRANSPARENT, plot_bgcolor=TRANSPARENT,
                        xaxis_title="Отклонение от нормы, п.п.",
                        margin=dict(l=10, r=10, t=10, b=10))
    st.plotly_chart(fig_b)

with tab3:
    st.header("Как это работает")
    st.write("Приложение основано на исследовании связи рыночной капитализации, "
             "возраста и волатильности криптовалют (28 монет, данные 2023-2026).")
    st.markdown("""
**Главный результат:** чем крупнее и старше монета, тем в среднем ниже её волатильность.
При том же возрасте рост капитализации в 10 раз связан со снижением годовой
волатильности примерно на 7 процентных пунктов, а каждый дополнительный год
истории связан со снижением ещё примерно на 4 п.п. (p < 0,01 для обоих факторов, R² = 0,60).

**Формула модели:** ожидаемая волатильность ≈ 1,80 − 0,071 × log10(капитализация) − 0,039 × возраст (лет).

**Как считается волатильность:** стандартное отклонение дневных логарифмических
доходностей, умноженное на корень из 365 (крипторынок работает каждый день).

**Что живое, а что нет:** цена, свечи и 30-дневная волатильность обновляются
каждую минуту по данным Yahoo Finance. Модель и рейтинг риска посчитаны по
выборке 2023-2026 и не пересчитываются.

**Устойчивость:** эффект размера сохраняется в бычьей и медвежьей фазах рынка
и в двух подпериодах, а итоговая модель почти не меняется при исключении BTC.

**Ограничения:**
- Использована сегодняшняя капитализация, а не капитализация на начало периода.
- В выборке только существующие сегодня монеты (ошибка выжившего).
- Возраст это дата первых данных в Yahoo Finance, а не дата запуска монеты.
- Размер и возраст вместе объясняют около 60% различий, остальное зависит от других факторов.
- Результаты описывают прошлое и не предсказывают будущее.
""")

st.caption("Не является инвестиционной рекомендацией. Данные: Yahoo Finance.")
