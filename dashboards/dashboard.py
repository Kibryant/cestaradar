"""
CestaRadar – Streamlit Dashboard.

Interactive visualisation of basic food basket prices in Brazil.
"""

import os
import sys

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import requests

# ── Configuration ────────────────────────────────────────────────────────────

API_URL = os.getenv("API_URL", "http://api:8000")

st.set_page_config(
    page_title="CestaRadar – Monitor de Preços",
    page_icon="🛒",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Helpers ──────────────────────────────────────────────────────────────────


def fetch(endpoint: str, params: dict | None = None) -> list[dict]:
    """Fetch data from the API."""
    try:
        resp = requests.get(f"{API_URL}{endpoint}", params=params, timeout=10)
        resp.raise_for_status()
        return resp.json()
    except Exception as e:
        st.error(f"Erro ao conectar com a API: {e}")
        return []


# ── Sidebar ──────────────────────────────────────────────────────────────────

st.sidebar.image(
    "https://img.icons8.com/emoji/96/shopping-cart-emoji.png",
    width=80,
)
st.sidebar.title("🛒 CestaRadar")
st.sidebar.markdown("**Monitor de Preços da Cesta Básica**")
st.sidebar.markdown("---")

page = st.sidebar.radio(
    "Navegação",
    [
        "📊 Visão Geral",
        "📈 Histórico de Preços",
        "🏙️ Preços por Cidade",
        "🏪 Ranking de Supermercados",
        "🔔 Alertas de Preço",
        "📉 Índice de Inflação",
    ],
)

st.sidebar.markdown("---")
st.sidebar.caption("CestaRadar v1.0 • Dados públicos")

# ── Page: Visão Geral ───────────────────────────────────────────────────────

if page == "📊 Visão Geral":
    st.title("📊 Visão Geral – Preços da Cesta Básica")
    st.markdown(
        "Acompanhe os preços médios dos itens da cesta básica em todo o Brasil."
    )

    # Fetch products and prices
    products = fetch("/products")
    prices = fetch("/prices", {"limit": 1000})

    if prices:
        df = pd.DataFrame(prices)

        # KPIs
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("🛍️ Produtos", len(products))
        col2.metric("💰 Preço Médio", f"R$ {df['price'].mean():.2f}")
        col3.metric("📉 Menor Preço", f"R$ {df['price'].min():.2f}")
        col4.metric("📈 Maior Preço", f"R$ {df['price'].max():.2f}")

        st.markdown("---")

        # Average price per product
        avg_by_product = (
            df.groupby("product_name")["price"]
            .mean()
            .sort_values(ascending=True)
            .reset_index()
        )
        avg_by_product["price"] = avg_by_product["price"].round(2)

        fig = px.bar(
            avg_by_product,
            x="price",
            y="product_name",
            orientation="h",
            title="Preço Médio por Produto",
            labels={"price": "Preço Médio (R$)", "product_name": "Produto"},
            color="price",
            color_continuous_scale="RdYlGn_r",
        )
        fig.update_layout(height=500, showlegend=False)
        st.plotly_chart(fig, use_container_width=True)

        # Price distribution
        st.subheader("Distribuição de Preços")
        fig2 = px.box(
            df,
            x="product_name",
            y="price",
            title="Distribuição de Preços por Produto",
            labels={"price": "Preço (R$)", "product_name": "Produto"},
            color="product_name",
        )
        fig2.update_layout(height=500, showlegend=False)
        fig2.update_xaxes(tickangle=45)
        st.plotly_chart(fig2, use_container_width=True)
    else:
        st.info("Nenhum dado disponível. Execute o scraper para coletar preços.")


# ── Page: Histórico de Preços ────────────────────────────────────────────────

elif page == "📈 Histórico de Preços":
    st.title("📈 Histórico de Preços")

    col1, col2 = st.columns(2)
    with col1:
        product_filter = st.text_input("Filtrar por produto", "")
    with col2:
        days = st.slider("Período (dias)", 7, 365, 30)

    params: dict = {"days": days}
    if product_filter:
        params["product"] = product_filter

    history = fetch("/price-history", params)

    if history:
        df = pd.DataFrame(history)
        df["collected_at"] = pd.to_datetime(df["collected_at"])

        fig = px.line(
            df,
            x="collected_at",
            y="avg_price",
            color="product_name",
            title="Evolução de Preços ao Longo do Tempo",
            labels={
                "collected_at": "Data",
                "avg_price": "Preço Médio (R$)",
                "product_name": "Produto",
            },
        )
        fig.update_layout(height=600)
        st.plotly_chart(fig, use_container_width=True)

        # Data table
        st.subheader("Dados Detalhados")
        st.dataframe(
            df.sort_values("collected_at", ascending=False),
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.info("Nenhum histórico disponível.")


# ── Page: Preços por Cidade ──────────────────────────────────────────────────

elif page == "🏙️ Preços por Cidade":
    st.title("🏙️ Preços por Cidade")

    prices = fetch("/prices", {"limit": 1000})

    if prices:
        df = pd.DataFrame(prices)

        avg_by_city = (
            df.groupby(["city", "state"])["price"]
            .mean()
            .reset_index()
            .sort_values("price")
        )
        avg_by_city["price"] = avg_by_city["price"].round(2)
        avg_by_city["location"] = avg_by_city["city"] + " – " + avg_by_city["state"]

        fig = px.bar(
            avg_by_city,
            x="location",
            y="price",
            title="Preço Médio da Cesta por Cidade",
            labels={"price": "Preço Médio (R$)", "location": "Cidade"},
            color="price",
            color_continuous_scale="RdYlGn_r",
        )
        fig.update_layout(height=500)
        fig.update_xaxes(tickangle=45)
        st.plotly_chart(fig, use_container_width=True)

        # Heatmap product x city
        st.subheader("Mapa de Preços: Produto × Cidade")
        pivot = df.pivot_table(
            values="price",
            index="product_name",
            columns="city",
            aggfunc="mean",
        ).round(2)

        fig2 = px.imshow(
            pivot,
            title="Preço Médio por Produto e Cidade",
            labels={"x": "Cidade", "y": "Produto", "color": "Preço (R$)"},
            color_continuous_scale="RdYlGn_r",
            aspect="auto",
        )
        fig2.update_layout(height=600)
        st.plotly_chart(fig2, use_container_width=True)
    else:
        st.info("Nenhum dado disponível.")


# ── Page: Ranking de Supermercados ───────────────────────────────────────────

elif page == "🏪 Ranking de Supermercados":
    st.title("🏪 Ranking de Supermercados Mais Baratos")

    top_n = st.slider("Exibir Top N", 5, 50, 10)
    cheapest = fetch("/analytics/cheapest", {"top": top_n})

    if cheapest:
        df = pd.DataFrame(cheapest)
        df["label"] = df["store_name"] + " (" + df["city"] + ")"

        fig = px.bar(
            df,
            x="avg_price",
            y="label",
            orientation="h",
            title=f"Top {top_n} Supermercados Mais Baratos",
            labels={"avg_price": "Preço Médio (R$)", "label": "Supermercado"},
            color="avg_price",
            color_continuous_scale="RdYlGn_r",
        )
        fig.update_layout(height=max(400, top_n * 35), yaxis={"categoryorder": "total ascending"})
        st.plotly_chart(fig, use_container_width=True)

        st.subheader("Detalhes")
        st.dataframe(df[["store_name", "city", "state", "avg_price"]], use_container_width=True, hide_index=True)
    else:
        st.info("Nenhum dado disponível.")


# ── Page: Alertas ────────────────────────────────────────────────────────────

elif page == "🔔 Alertas de Preço":
    st.title("🔔 Alertas de Variação de Preço")
    st.markdown("Produtos com variação significativa de preço na última semana.")

    threshold = st.slider("Limiar de variação (%)", 1.0, 50.0, 10.0, step=1.0)
    alerts = fetch("/analytics/alerts", {"threshold": threshold})

    if alerts:
        df = pd.DataFrame(alerts)

        # Colour-code increases vs. decreases
        df["status"] = df["change_pct"].apply(
            lambda x: "🔴 Aumento" if x > 0 else "🟢 Queda"
        )

        fig = px.bar(
            df,
            x="product_name",
            y="change_pct",
            color="status",
            title="Variação Semanal de Preços (%)",
            labels={"change_pct": "Variação (%)", "product_name": "Produto"},
            color_discrete_map={"🔴 Aumento": "#ef4444", "🟢 Queda": "#22c55e"},
        )
        fig.update_layout(height=500)
        st.plotly_chart(fig, use_container_width=True)

        st.dataframe(df, use_container_width=True, hide_index=True)
    else:
        st.success(f"Nenhum produto com variação acima de {threshold}%.")


# ── Page: Inflação ───────────────────────────────────────────────────────────

elif page == "📉 Índice de Inflação":
    st.title("📉 Índice de Inflação Local")
    st.markdown("Índice calculado com base no preço médio da cesta básica.")

    days = st.slider("Período (dias)", 30, 365, 90)
    inflation = fetch("/analytics/inflation", {"days": days})

    if inflation:
        df = pd.DataFrame(inflation)

        # Index line
        fig = go.Figure()
        fig.add_trace(
            go.Scatter(
                x=df["month"],
                y=df["index"],
                mode="lines+markers",
                name="Índice",
                line=dict(color="#3b82f6", width=3),
            )
        )
        fig.add_hline(y=100, line_dash="dash", line_color="gray", annotation_text="Base = 100")
        fig.update_layout(
            title="Índice de Inflação da Cesta Básica",
            xaxis_title="Mês",
            yaxis_title="Índice (base = 100)",
            height=500,
        )
        st.plotly_chart(fig, use_container_width=True)

        # Variation bar chart
        if "variation_pct" in df.columns:
            df_var = df.dropna(subset=["variation_pct"])
            if not df_var.empty:
                fig2 = px.bar(
                    df_var,
                    x="month",
                    y="variation_pct",
                    title="Variação Mensal (%)",
                    labels={"variation_pct": "Variação (%)", "month": "Mês"},
                    color="variation_pct",
                    color_continuous_scale="RdYlGn_r",
                )
                fig2.update_layout(height=400)
                st.plotly_chart(fig2, use_container_width=True)

        st.dataframe(df, use_container_width=True, hide_index=True)
    else:
        st.info("Dados insuficientes para calcular inflação.")
