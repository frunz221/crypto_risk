import streamlit as st
import pandas as pd

df = pd.read_csv("crypto_data.csv", index_col=0)

st.title("Индикатор волатильности криптовалют")
coin = st.selectbox("Выбери монету", df.index)
row = df.loc[coin]

st.subheader(f"Уровень риска: {row['risk']}")
st.caption("Уровень относителен: сравнение только с другими криптовалютами выборки.")

col1, col2 = st.columns(2)
col1.metric("Годовая волатильность", f"{row['volatility']:.0%}")
col2.metric("Ожидаемая для её размера", f"{row['expected_vol']:.0%}",
            delta=f"{row['vs_norm'] * 100:+.0f} п.п.", delta_color="inverse")

monthly = row["volatility"] / (12 ** 0.5)
amount = st.number_input("Сумма вложения, €", min_value=10, max_value=10000, value=100)
st.write(f"Типичное месячное колебание: около ±{monthly:.0%}. "
         f"Для {amount} € это примерно от {amount * (1 - monthly):.0f} до {amount * (1 + monthly):.0f} €.")

st.caption("Расчёт основан на данных за 2023-2026 и не является инвестиционной рекомендацией.")

import matplotlib.pyplot as plt

pct = (df["volatility"] < row["volatility"]).mean()
st.write(f"**{coin}** рискованнее, чем {pct:.0%} монет выборки.")

fig, ax = plt.subplots()
ax.scatter(df["log_cap"], df["volatility"], alpha=0.5, label="Все монеты")
ax.scatter(row["log_cap"], row["volatility"], color="red", s=120, label=coin)
ax.set_xlabel("log10 рыночной капитализации")
ax.set_ylabel("Годовая волатильность")
ax.legend()
st.pyplot(fig)
