import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import plotly.graph_objects as go  # НОВОЕ
from pathlib import Path

st.set_page_config(page_title="Индикатор волатильности", page_icon="📊")

BASE = Path(__file__).parent
df = pd.read_csv(BASE / "crypto_data.csv", index_col=0)
hist = pd.read_csv(BASE / "vol_history.csv", index_col=0, parse_dates=True)
ohlc = pd.read_csv(BASE / "ohlc.csv", parse_dates=["Date"])  # НОВОЕ

st.title("Индикатор волатильности криптовалют")

tab1, tab2 = st.tabs(["Монета", "Как это работает"])

with tab1:
    coin = st.selectbox("Выбери монету", df.index)
    row = df.loc[coin]

    st.subheader(f"Уровень риска: {row['risk']}")
    st.caption("Уровень относителен: монета сравнивается только с другими "
               "криптовалютами выборки, а не с акциями или облигациями.")

    col1, col2 = st.columns(2)
    col1.metric("Годовая волатильность", f"{row['volatility']:.0%}")
    col2.metric("Ожидаемая для размера и возраста", f"{row['expected_vol']:.0%}",
                delta=f"{row['vs_norm'] * 100:+.0f} п.п.", delta_color="inverse")

    st.write(f"Капитализация: около {row['market_cap'] / 1e9:.1f} млрд $.")

    pct = (df["volatility"] < row["volatility"]).mean()
    st.write(f"**{coin}** рискованнее, чем {pct:.0%} монет выборки.")

    if row["vs_norm"] > 0.05:
        st.info("Эта монета заметно рискованнее, чем обычно бывает "
                "при таком размере и возрасте.")
    elif row["vs_norm"] < -0.05:
        st.info("Эта монета спокойнее, чем обычно бывает "
                "при таком размере и возрасте.")
    else:
        st.info("Риск этой монеты близок к норме для её размера и возраста.")

    # НОВОЕ: свечной график
    st.subheader("Свечной график")
    days = st.radio("Период, дней", [30, 90, 180], index=1, horizontal=True)
    d = ohlc[ohlc["Ticker"] == coin].tail(days)

    if len(d) > 0:
        fig_c = go.Figure(go.Candlestick(
            x=d["Date"], open=d["Open"], high=d["High"],
            low=d["Low"], close=d["Close"],
            increasing_line_color="#2ecc71", increasing_fillcolor="#2ecc71",
            decreasing_line_color="#e74c3c", decreasing_fillcolor="#e74c3c",
        ))
        fig_c.update_layout(
            xaxis_rangeslider_visible=False,
            template="plotly_dark",
            height=400,
            margin=dict(l=10, r=10, t=10, b=10),
            yaxis_title="Цена, $",
        )
        st.plotly_chart(fig_c)
        st.caption("Зелёная свеча: цена за день выросла, красная: упала. "
                   "Тонкие линии показывают минимум и максимум дня: "
                   "чем длиннее свеча, тем выше волатильность в этот день.")
    else:
        st.warning("Для этой монеты нет данных свечей.")

    fig, ax = plt.subplots()
    ax.scatter(df["log_cap"], df["volatility"], alpha=0.5, label="Все монеты")
    ax.scatter(row["log_cap"], row["volatility"], color="red", s=120, label=coin)
    ax.set_xlabel("log10 рыночной капитализации")
    ax.set_ylabel("Годовая волатильность")
    ax.legend()
    st.pyplot(fig)

    st.subheader("Как менялась волатильность")
    if coin in hist.columns:
        show_btc = st.checkbox("Сравнить с BTC", value=(coin != "BTC-USD"))

        fig2, ax2 = plt.subplots()
        ax2.plot(hist.index, hist[coin], color="red", label=coin)
        if show_btc and coin != "BTC-USD" and "BTC-USD" in hist.columns:
            ax2.plot(hist.index, hist["BTC-USD"], alpha=0.6, label="BTC-USD")
        ax2.axhline(row["expected_vol"], linestyle="--", color="gray",
                    label="Норма для размера и возраста")
        ax2.set_ylabel("Годовая волатильность (окно 30 дней)")
        ax2.legend()
        fig2.autofmt_xdate()
        st.pyplot(fig2)
        st.caption("Каждая точка показывает волатильность за предыдущие 30 дней.")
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
