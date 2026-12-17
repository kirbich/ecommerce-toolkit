import os
import subprocess
import sys

import pandas as pd
import plotly.express as px
import streamlit as st

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(ROOT, "data")
METRICS_PATH = os.path.join(DATA_DIR, "metrics_by_sku.csv")
CHECKS_PATH = os.path.join(DATA_DIR, "checks.json")

st.set_page_config(page_title="E-commerce Analytics", layout="wide")


# ------------------------------------------------------------
# Утилиты
# ------------------------------------------------------------

def run_script(script_path):
    result = subprocess.run(
        [sys.executable, os.path.join(ROOT, script_path)],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    return result.returncode == 0, result.stdout + result.stderr


def ensure_data():
    if not os.path.exists(METRICS_PATH):
        with st.spinner("Генерирую данные и считаю метрики..."):
            ok1, log1 = run_script("python/generate_data.py")
            ok2, log2 = run_script("python/load_orders.py")
        if not (ok1 and ok2):
            st.error("Не удалось подготовить данные")
            st.code(log1 + "\n" + log2)
            st.stop()


# ------------------------------------------------------------
# Заголовок и кнопки
# ------------------------------------------------------------

st.title("E-commerce Analytics: юнит-экономика и выкуп")

ensure_data()

col_a, col_b = st.columns([1, 1])
with col_a:
    if st.button("Пересчитать данные"):
        with st.spinner("Пересчитываю..."):
            ok1, log1 = run_script("python/generate_data.py")
            ok2, log2 = run_script("python/load_orders.py")
        if ok1 and ok2:
            st.success("Данные пересчитаны")
        else:
            st.error("Ошибка пересчёта")
            st.code(log1 + "\n" + log2)
with col_b:
    if st.button("Обновить SQLite"):
        with st.spinner("Загружаю в SQLite..."):
            ok, log = run_script("sql/init_db.py")
        if ok:
            st.success("SQLite обновлён: data/ecommerce.db")
        else:
            st.error("Ошибка загрузки в SQLite")
            st.code(log)

df = pd.read_csv(METRICS_PATH)

# ------------------------------------------------------------
# Боковая панель
# ------------------------------------------------------------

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

only_loss = st.sidebar.checkbox("Только убыточные SKU")
if only_loss:
    df = df[df["profit"] < 0]

# ------------------------------------------------------------
# KPI
# ------------------------------------------------------------

total_revenue = df["revenue"].sum()
total_profit = df["profit"].sum()
avg_margin = df["margin"].mean() if len(df) else 0
loss_count = int((df["profit"] < 0).sum())

c1, c2, c3, c4 = st.columns(4)
c1.metric("Выручка, ₽", f"{total_revenue:,.0f}")
c2.metric("Прибыль, ₽", f"{total_profit:,.0f}")
c3.metric("Средняя маржа", f"{avg_margin:.1%}")
c4.metric("Убыточных SKU", loss_count)

# ------------------------------------------------------------
# Вкладки
# ------------------------------------------------------------

tab_overview, tab_sku, tab_categories, tab_checks, tab_data = st.tabs(
    ["Обзор", "SKU", "Категории", "Проверки", "Данные"]
)

# --- Обзор ---
with tab_overview:
    st.subheader("Топ-10 убыточных SKU")
    top_loss = df.sort_values("profit").head(10)
    if len(top_loss):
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
    if len(df):
        fig_scatter = px.scatter(
            df,
            x="revenue",
            y="profit",
            size="orders",
            color="category",
            hover_name="sku",
        )
        st.plotly_chart(fig_scatter, width="stretch")

# --- SKU ---
with tab_sku:
    st.subheader("Метрики по SKU")
    st.dataframe(df.sort_values("profit"), width="stretch")

    st.download_button(
        "Скачать отфильтрованные метрики CSV",
        df.to_csv(index=False).encode("utf-8"),
        "metrics_filtered.csv",
        "text/csv",
    )

# --- Категории ---
with tab_categories:
    st.subheader("Выручка и прибыль по категориям")
    if len(df):
        cat_stats = df.groupby("category", as_index=False).agg(
            revenue=("revenue", "sum"),
            profit=("profit", "sum"),
            skus=("sku", "nunique"),
            orders=("orders", "sum"),
            purchased=("purchased", "sum"),
        )
        cat_stats["conversion"] = cat_stats["purchased"] / cat_stats["orders"]

        fig_cat = px.bar(
            cat_stats,
            x="category",
            y=["revenue", "profit"],
            barmode="group",
            title="Выручка и прибыль по категориям",
            text_auto=".0f",
        )
        st.plotly_chart(fig_cat, width="stretch")

        st.dataframe(cat_stats, width="stretch")

# --- Проверки ---
with tab_checks:
    st.subheader("Контрольные проверки")
    if os.path.exists(CHECKS_PATH):
        import json

        with open(CHECKS_PATH, encoding="utf-8") as f:
            checks = json.load(f)

        rows = []
        for key, value in checks.items():
            ok = value if isinstance(value, bool) else value in (0, True)
            if key in ("total_orders", "status_sum", "revenue_total", "revenue_by_sku"):
                ok = True
            rows.append({"Проверка": key, "Значение": value, "OK": ok})

        st.dataframe(pd.DataFrame(rows), width="stretch")

        failed = [r for r in rows if not r["OK"]]
        if failed:
            st.error(f"Не пройдено проверок: {len(failed)}")
        else:
            st.success("Все проверки пройдены")
    else:
        st.info("Файл checks.json ещё не создан")

# --- Данные ---
with tab_data:
    st.subheader("Сырые данные")
    orders_path = os.path.join(DATA_DIR, "orders.csv")
    ads_path = os.path.join(DATA_DIR, "ads.csv")

    if os.path.exists(orders_path):
        st.write("orders.csv (первые 20 строк)")
        st.dataframe(pd.read_csv(orders_path).head(20), width="stretch")

    if os.path.exists(ads_path):
        st.write("ads.csv (первые 20 строк)")
        st.dataframe(pd.read_csv(ads_path).head(20), width="stretch")

    st.subheader("Подсказки по SQL")
    st.code(
        "SQLite: data/ecommerce.db\n"
        "Открыть в Letos / DB Browser и выполнить sql/queries.sql",
        language="text",
    )