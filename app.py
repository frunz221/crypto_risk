import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

st.set_page_config(page_title="Индикатор волатильности", page_icon="📊")

DATA_PATH = Path(__file__).parent / "crypto_data.csv"
df = pd.read_csv(DATA_PATH, index_col=0)

# НОВОЕ (место 1): загрузка истории волатильности
HIST_PATH = Path(__file__).parent / "vol_history.csv"
hist = pd.read_csv(HIST_PATH, index_col=0, parse_dates=True)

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
    col2.metric("Ожидаемая для её размера", f"{row['expected_vol']:.0%}",
                delta=f"{row['vs_norm'] * 100:+.0f} п.п.", delta_color="inverse")

    st.write(f"Капитализация: около {row['market_cap'] / 1e9:.1f} млрд $.")

    pct = (df["volatility"] < row["volatility"]).mean()
    st.write(f"**{coin}** рискованнее, чем {pct:.0%} монет выборки.")

    if row["vs_norm"] > 0.05:
        st.info("Эта монета заметно рискованнее, чем обычно бывает при таком размере.")
    elif row["vs_norm"] < -0.05:
        st.info("Эта монета спокойнее, чем обычно бывает при таком размере.")
    else:
        st.info("Риск этой монеты близок к норме для её размера.")

    fig, ax = plt.subplots()
    ax.scatter(df["log_cap"], df["volatility"], alpha=0.5, label="Все монеты")
    ax.scatter(row["log_cap"], row["volatility"], color="red", s=120, label=coin)
    ax.set_xlabel("log10 рыночной капитализации")
    ax.set_ylabel("Годовая волатильность")
    ax.legend()
    st.pyplot(fig)

    # НОВОЕ (место 2): график волатильности во времени
    st.subheader("Как менялась волатильность")
    if coin in hist.columns:
        show_btc = st.checkbox("Сравнить с BTC", value=(coin != "BTC-USD"))

        fig2, ax2 = plt.subplots()
        ax2.plot(hist.index, hist[coin], color="red", label=coin)
        if show_btc and coin != "BTC-USD":
            ax2.plot(hist.index, hist["BTC-USD"], alpha=0.6, label="BTC-USD")
        ax2.axhline(row["expected_vol"], linestyle="--", color="gray",
                    label="Норма для её размера")
        ax2.set_ylabel("Годовая волатильность (окно 30 дней)")
        ax2.legend()
        fig2.autofmt_xdate()
        st.pyplot(fig2)
        st.caption("Каждая точка показывает волатильность за предыдущие 30 дней.")
    else:
        st.warning("Для этой монеты нет истории волатильности.")

    st.markdown("---")
    monthly = row["volatility"] / (12 ** 0.5)
    amount = st.number_input("Сумма вложения, €", min_value=10, max_value=10000, value=100)
    st.write(f"Типичное месячное колебание: около ±{monthly:.0%}. "
             f"Для {amount} € это примерно от {amount * (1 - monthly):.0f} "
             f"до {amount * (1 + monthly):.0f} €.")
    st.caption("Это типичный месяц (одно стандартное отклонение). "
               "Бывают месяцы с гораздо большими колебаниями.")

with tab2:
    st.header("Как это работает")
    st.write("Приложение основано на исследовании связи рыночной капитализации "
             "и волатильности криптовалют (28 монет, данные 2023-2026).")
    st.markdown("""
**Главный результат:** чем крупнее монета, тем в среднем ниже её волатильность.
Рост капитализации в 10 раз связан со снижением годовой волатильности
примерно на 9 процентных пунктов (p < 0,001, R² = 0,43).

**Формула модели:** ожидаемая волатильность ≈ 1,68 − 0,094 × log10(капитализация).

**Как считается волатильность:** стандартное отклонение дневных логарифмических
доходностей, умноженное на корень из 365 (крипторынок работает каждый день).

**Ограничения:**
- Использована сегодняшняя капитализация, а не капитализация на начало периода.
- В выборке только существующие сегодня монеты (ошибка выжившего).
- Размер объясняет около 43% различий, остальное зависит от других факторов.
- Результаты описывают прошлое и не предсказывают будущее.
""")

st.caption("Не является инвестиционной рекомендацией. Данные: Yahoo Finance.")
