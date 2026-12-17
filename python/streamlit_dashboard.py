import os
import pandas as pd
import streamlit as st
import plotly.express as px

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(SCRIPT_DIR)
DATA_DIR = os.path.join(PROJECT_DIR, "data")
METRICS_PATH = os.path.join(DATA_DIR, "metrics_by_sku.csv")

st.set_page_config(page_title="E-commerce дашборд", layout="wide")
st.title("Дашборд юнит-экономики e-commerce")

df = pd.read_csv(METRICS_PATH)

st.sidebar.header("Фильтры")

categories = sorted(df["category"].dropna().unique().tolist())
selected_categories = st.sidebar.multiselect(
    "Категории",
    options=categories,
    default=categories,
)

if not selected_categories:
    st.warning("Выберите хотя бы одну категорию")
    st.stop()

df = df[df["category"].isin(selected_categories)]

min_revenue = st.sidebar.slider(
    "Минимальная выручка, ₽",
    int(df["revenue"].min()),
    int(df["revenue"].max()),
    int(df["revenue"].min()),
)
df = df[df["revenue"] >= min_revenue]

total_revenue = df["revenue"].sum()
total_profit = df["profit"].sum()
avg_margin = df["margin"].mean()
loss_count = int((df["profit"] < 0).sum())

col1, col2, col3, col4 = st.columns(4)
col1.metric("Выручка, ₽", f"{total_revenue:,.0f}")
col2.metric("Прибыль, ₽", f"{total_profit:,.0f}")
col3.metric("Средняя маржа", f"{avg_margin:.1%}")
col4.metric("Убыточных SKU", loss_count)

st.subheader("Топ-10 убыточных SKU")
top_loss = df.sort_values("profit").head(10)
fig_loss = px.bar(
    top_loss,
    x="sku",
    y="profit",
    color="profit",
    color_continuous_scale=["red", "yellow", "green"],
    text="profit",
)
fig_loss.update_traces(texttemplate="%{text:.0f}", textposition="outside")
st.plotly_chart(fig_loss, width="stretch")

st.subheader("Выручка vs Прибыль")
fig_scatter = px.scatter(
    df,
    x="revenue",
    y="profit",
    size="orders",
    color="category",
    hover_name="sku",
)
st.plotly_chart(fig_scatter, width="stretch")

st.subheader("Выручка и прибыль по категориям")
category_stats = df.groupby("category", as_index=False).agg(
    revenue=("revenue", "sum"),
    profit=("profit", "sum"),
    skus=("sku", "nunique"),
)
fig_cat = px.bar(
    category_stats,
    x="category",
    y=["revenue", "profit"],
    barmode="group",
    title="Выручка и прибыль по категориям",
    text_auto=".0f",
)
st.plotly_chart(fig_cat, width="stretch")

st.subheader("Метрики по SKU")
st.dataframe(df.sort_values("profit"), width="stretch")

st.download_button(
    "Скачать отфильтрованные метрики CSV",
    df.to_csv(index=False).encode("utf-8"),
    "metrics_filtered.csv",
    "text/csv",
)