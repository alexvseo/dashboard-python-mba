
# app.py
# -*- coding: utf-8 -*-
# Dashboard de Campanha Digital — pronto para publicar no Streamlit.
# Código comentado para facilitar debugging.

import os
import pandas as pd
import numpy as np
import streamlit as st
import plotly.express as px
from datetime import datetime

# ------------------------------
# CONFIGURAÇÃO BÁSICA DA PÁGINA
# ------------------------------
st.set_page_config(
    page_title="Dashboard de Campanha Digital",
    page_icon="📈",
    layout="wide"
)

# Título principal
st.title("📈 Dashboard de Campanha Digital")
st.caption("Use dados sintéticos (padrão) ou faça upload do seu CSV. Publicável direto no Streamlit Cloud.")

# ------------------------------
# FUNÇÕES DE APOIO
# ------------------------------
@st.cache_data(show_spinner=False)
def load_default_data() -> pd.DataFrame:
    """
    Carrega o dataset sintético padrão do diretório data/.
    O @st.cache_data evita reler o arquivo durante a interação no app.
    """
    path = os.path.join(os.path.dirname(__file__), "data", "synthetic_campaign.csv")
    df = pd.read_csv(path, parse_dates=["date"])
    return df

def normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    """
    Normaliza nomes de colunas para evitar dores de cabeça com CSVs variados.
    Tenta mapear aliases comuns em PT-BR para os nomes esperados.
    """
    mapper = {c: c.strip().lower() for c in df.columns}
    df = df.rename(columns=mapper)
    aliases = {
        "data": "date",
        "cidade": "city",
        "plataforma": "platform",
        "objetivo": "objective",
        "orcamento": "budget",
        "investimento": "budget",
        "impressoes": "impressions",
        "alcance": "reach",
        "cliques": "clicks",
        "taxa de cliques": "ctr",
        "leads": "leads",
        "conversoes": "conversions",
        "custo por lead": "cpl",
        "custo por clique": "cpc"
    }
    for k, v in aliases.items():
        if k in df.columns and v not in df.columns:
            df = df.rename(columns={k: v})
    return df

def kpi_card(label: str, value, help_text: str = None):
    """Componente simples de KPI."""
    st.metric(label, value=value, help=help_text)

def df_to_csv_download(df: pd.DataFrame, filename: str, label: str):
    """Gera botão de download para o DataFrame filtrado."""
    csv = df.to_csv(index=False).encode("utf-8")
    st.download_button(label, data=csv, file_name=filename, mime="text/csv")

# ------------------------------
# CARREGAMENTO DE DADOS + FILTROS
# ------------------------------
with st.sidebar:
    st.header("⚙️ Controles")
    uploaded = st.file_uploader(
        "Envie seu CSV (opcional)",
        type=["csv"],
        help="Colunas esperadas: date, city, platform, objective, budget, impressions, reach, clicks, leads, conversions"
    )
    if uploaded:
        # Tenta parsear a coluna de datas de forma robusta
        df = pd.read_csv(uploaded)
        df = normalize_columns(df)
        if "date" in df.columns:
            df["date"] = pd.to_datetime(df["date"], errors="coerce", dayfirst=True, infer_datetime_format=True)
        st.success("CSV carregado com sucesso!")
    else:
        df = load_default_data()

    # Garantir tipo datetime
    if "date" in df.columns and not np.issubdtype(df["date"].dtype, np.datetime64):
        df["date"] = pd.to_datetime(df["date"], errors="coerce")

    # Filtros
    min_date, max_date = df["date"].min(), df["date"].max()
    date_range = st.date_input("Período", (min_date, max_date), min_value=min_date, max_value=max_date)

    cities = sorted(df["city"].dropna().unique().tolist())
    sel_cities = st.multiselect("Cidades", options=cities, default=cities[:3] if len(cities) >= 3 else cities)

    platforms = sorted(df["platform"].dropna().unique().tolist())
    sel_platforms = st.multiselect("Plataformas", options=platforms, default=platforms)

    objectives = sorted(df["objective"].dropna().unique().tolist())
    sel_objectives = st.multiselect("Objetivos", options=objectives, default=objectives)

    # Aplicar filtros
    start, end = pd.to_datetime(date_range[0]), pd.to_datetime(date_range[1])
    mask = (
        (df["date"] >= start) & (df["date"] <= end) &
        (df["city"].isin(sel_cities)) &
        (df["platform"].isin(sel_platforms)) &
        (df["objective"].isin(sel_objectives))
    )
    dff = df.loc[mask].copy()

    # Sidebar quick summary
    st.subheader("📌 Resumo Rápido")
    st.write(f"Linhas filtradas: **{len(dff):,}**")
    st.write(f"Período: **{start.date()}** a **{end.date()}**")

# Calcular métricas derivadas caso não venham no CSV
if "ctr" not in dff.columns:
    dff["ctr"] = (dff["clicks"] / dff["impressions"]).replace([np.inf, -np.inf], np.nan) * 100
if "cpc" not in dff.columns:
    dff["cpc"] = (dff["budget"] / dff["clicks"]).replace([np.inf, -np.inf], np.nan)
if "cpl" not in dff.columns:
    dff["cpl"] = (dff["budget"] / dff["leads"]).replace([np.inf, -np.inf], np.nan)

# ------------------------------
# KPIs PRINCIPAIS
# ------------------------------
st.subheader("🔢 KPIs")
col1, col2, col3, col4, col5, col6 = st.columns(6)
with col1:
    kpi_card("Investimento (R$)", f"{dff['budget'].sum():,.2f}".replace(",", "X").replace(".", ",").replace("X","."), "Soma do budget filtrado")
with col2:
    kpi_card("Impressões", f"{dff['impressions'].sum():,}".replace(",", "."))
with col3:
    kpi_card("Alcance", f"{dff['reach'].sum():,}".replace(",", "."))
with col4:
    kpi_card("Cliques", f"{dff['clicks'].sum():,}".replace(",", "."))
with col5:
    kpi_card("Leads", f"{dff['leads'].sum():,}".replace(",", "."))
with col6:
    cpl = dff["cpl"].replace([np.inf, -np.inf], np.nan).dropna()
    kpi_card("CPL médio (R$)", f"{cpl.mean():,.2f}".replace(",", "X").replace(".", ",").replace("X","."))

st.divider()

# ------------------------------
# GRÁFICO 1 — Séries temporais
# ------------------------------
st.subheader("📅 Investimento x Leads ao longo do tempo")
ts = (dff.groupby("date")[["budget", "leads"]].sum().reset_index())
fig_ts = px.line(ts, x="date", y=["budget", "leads"], markers=True,
                 labels={"value": "Valor", "variable": "Métrica", "date": "Data"},
                 title="Tendência diária de Investimento e Leads")
st.plotly_chart(fig_ts, use_container_width=True)

# ------------------------------
# GRÁFICO 2 — Barras por cidade
# ------------------------------
st.subheader("🏙️ Leads por cidade")
city_leads = (dff.groupby("city")["leads"].sum().reset_index().sort_values("leads", ascending=False))
fig_city = px.bar(city_leads, x="city", y="leads", text="leads",
                  labels={"city": "Cidade", "leads": "Leads"},
                  title="Distribuição de Leads por Cidade")
fig_city.update_traces(textposition="outside")
st.plotly_chart(fig_city, use_container_width=True)

# ------------------------------
# GRÁFICO 3 — Barras por plataforma (CPL)
# ------------------------------
st.subheader("📱 CPL médio por plataforma")
platform_cpl = (dff.groupby("platform")["cpl"].mean().reset_index().sort_values("cpl"))
fig_platform = px.bar(platform_cpl, x="platform", y="cpl", text="cpl",
                      labels={"platform": "Plataforma", "cpl": "CPL médio (R$)"},
                      title="Custo por Lead médio por Plataforma")
fig_platform.update_traces(texttemplate="%{text:.2f}", textposition="outside")
st.plotly_chart(fig_platform, use_container_width=True)

# ------------------------------
# GRÁFICO 4 — Funil (Impressões → Cliques → Leads → Conversões)
# ------------------------------
st.subheader("🕳️ Funil de Conversão")
funnel_vals = {
    "Impressões": int(dff["impressions"].sum()),
    "Cliques": int(dff["clicks"].sum()),
    "Leads": int(dff["leads"].sum()),
    "Conversões": int(dff["conversions"].sum()),
}
funnel_df = pd.DataFrame({"etapa": list(funnel_vals.keys()), "valor": list(funnel_vals.values())})
fig_funnel = px.funnel(funnel_df, x="valor", y="etapa", title="Etapas do Funil Geral")
st.plotly_chart(fig_funnel, use_container_width=True)

# ------------------------------
# GRÁFICO 5 — Dispersão (Budget vs Leads) com cor por objetivo
# ------------------------------
st.subheader("💸 Relação Investimento vs Leads por Objetivo")
fig_scatter = px.scatter(
    dff, x="budget", y="leads", color="objective", size="clicks",
    hover_data=["city", "platform", "impressions", "ctr"],
    labels={"budget": "Investimento (R$)", "leads": "Leads", "objective": "Objetivo"},
    title="Como o investimento impulsiona Leads (por objetivo)"
)
st.plotly_chart(fig_scatter, use_container_width=True)

st.divider()

# ------------------------------
# TABELA + DOWNLOAD
# ------------------------------
st.subheader("📥 Exportar dados filtrados")
st.dataframe(dff.sort_values("date", ascending=False), use_container_width=True)
df_to_csv_download(dff, "dados_filtrados.csv", "Baixar CSV filtrado")

st.caption("Dica: publique no Streamlit Community Cloud conectando este repositório do GitHub.")
