import os
import pandas as pd
import plotly.express as px
from plotly.subplots import make_subplots

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(SCRIPT_DIR)
DATA_DIR = os.path.join(PROJECT_DIR, "data")

METRICS_PATH = os.path.join(DATA_DIR, "metrics_by_sku.csv")
OUTPUT_HTML = os.path.join(DATA_DIR, "dashboard.html")

df = pd.read_csv(METRICS_PATH)

top_loss = df.sort_values("profit").head(10)

fig_loss = px.bar(
    top_loss,
    x="sku",
    y="profit",
    title="Топ-10 убыточных SKU",
    color="profit",
    color_continuous_scale=["red", "yellow", "green"],
    text="profit",
)
fig_loss.update_traces(texttemplate="%{text:.0f}", textposition="outside")
fig_loss.update_yaxes(title_text="Прибыль, ₽")

fig_scatter = px.scatter(
    df,
    x="revenue",
    y="profit",
    size="orders",
    color="category",
    hover_name="sku",
    title="Выручка vs Прибыль по SKU (цвет — категория)",
)
fig_scatter.update_xaxes(title_text="Выручка, ₽")
fig_scatter.update_yaxes(title_text="Прибыль, ₽")

fig_drr = px.bar(
    df.sort_values("drr", ascending=False),
    x="sku",
    y="drr",
    title="DRR по SKU (цвет — категория)",
    color="category",
)
fig_drr.update_yaxes(title_text="DRR")

category_stats = df.groupby("category", as_index=False).agg(
    revenue=("revenue", "sum"),
    profit=("profit", "sum"),
)

fig_cat = px.bar(
    category_stats,
    x="category",
    y=["revenue", "profit"],
    barmode="group",
    title="Выручка и прибыль по категориям",
)

fig = make_subplots(
    rows=2,
    cols=2,
    subplot_titles=(
        "Топ-10 убыточных SKU",
        "Выручка vs Прибыль",
        "DRR по SKU",
        "Выручка и прибыль по категориям",
    ),
)

for trace in fig_loss.data:
    fig.add_trace(trace, row=1, col=1)
for trace in fig_scatter.data:
    fig.add_trace(trace, row=1, col=2)
for trace in fig_drr.data:
    fig.add_trace(trace, row=2, col=1)
for trace in fig_cat.data:
    fig.add_trace(trace, row=2, col=2)

fig.update_layout(
    title_text="Дашборд юнит-экономики e-commerce",
    height=900,
    width=1600,
    showlegend=False,
)

fig.write_html(OUTPUT_HTML)
print(f"Дашборд сохранён: {OUTPUT_HTML}")