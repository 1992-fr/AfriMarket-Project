# -*- coding: utf-8 -*-
"""
dashboard.py
============
Dashboard interactif Streamlit — Analyse stratégique AfriMarket.

Lancement :
    streamlit run dashboard.py

Ce dashboard réutilise le module data_pipeline.py (mêmes règles de nettoyage et
mêmes définitions d'indicateurs que le notebook d'analyse), afin que les chiffres
affichés ici soient strictement cohérents avec le notebook et le résumé exécutif.
"""

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from data_pipeline import pipeline_complet

# ---------------------------------------------------------------------------
# Configuration générale & palette (cohérente avec le notebook)
# ---------------------------------------------------------------------------
st.set_page_config(page_title="AfriMarket — Dashboard Stratégique", page_icon="📊", layout="wide")

PALETTE = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#4a3aa7", "#e34948"]
COULEURS_STATUT = {"Livrée": "#0ca30c", "Retournée": "#fab219", "Annulée": "#d03b3b"}
SEQ_BLEU = px.colors.sequential.Blues

px.defaults.color_discrete_sequence = PALETTE
px.defaults.template = "plotly_white"


@st.cache_data(show_spinner="Chargement et nettoyage des données...")
def get_data():
    df_raw, df_clean, rapport = pipeline_complet()
    return df_raw, df_clean, rapport


df_raw, df, rapport = get_data()

# ---------------------------------------------------------------------------
# Sidebar — filtres
# ---------------------------------------------------------------------------
st.sidebar.title("🔎 Filtres")

date_min, date_max = df["date_commande"].min(), df["date_commande"].max()
plage_dates = st.sidebar.date_input(
    "Période", value=(date_min, date_max), min_value=date_min, max_value=date_max
)
if isinstance(plage_dates, (tuple, list)) and len(plage_dates) == 2:
    date_debut, date_fin = plage_dates
else:
    date_debut, date_fin = date_min, date_max

villes_sel = st.sidebar.multiselect("Ville", sorted(df["ville"].unique()), default=sorted(df["ville"].unique()))
categories_sel = st.sidebar.multiselect("Catégorie", sorted(df["categorie"].unique()), default=sorted(df["categorie"].unique()))
canaux_sel = st.sidebar.multiselect("Canal marketing", sorted(df["canal_marketing"].unique()), default=sorted(df["canal_marketing"].unique()))
statuts_sel = st.sidebar.multiselect("Statut de commande", sorted(df["statut_commande"].unique()), default=sorted(df["statut_commande"].unique()))

st.sidebar.markdown("---")
with st.sidebar.expander("ℹ️ Rapport de nettoyage des données"):
    st.write(f"Lignes brutes : **{rapport['lignes_brutes']:,}**")
    st.write(f"Lignes propres : **{rapport['lignes_propres']:,}**")
    st.write(f"Doublons supprimés : **{rapport['doublons_supprimes']}**")
    st.write(f"Remises négatives corrigées : **{rapport['remises_negatives_corrigees']}**")
    st.write(f"Prix aberrants corrigés : **{rapport['prix_aberrants_corriges']}**")
    st.write(f"Quantités nulles corrigées : **{rapport['quantites_nulles_corrigees']}**")

# Application des filtres
mask = (
    (df["date_commande"] >= pd.Timestamp(date_debut))
    & (df["date_commande"] <= pd.Timestamp(date_fin))
    & (df["ville"].isin(villes_sel))
    & (df["categorie"].isin(categories_sel))
    & (df["canal_marketing"].isin(canaux_sel))
    & (df["statut_commande"].isin(statuts_sel))
)
dff = df.loc[mask].copy()

# ---------------------------------------------------------------------------
# Titre & KPI globaux
# ---------------------------------------------------------------------------
st.title("📊 AfriMarket — Dashboard Stratégique")
st.caption("Analyse des commandes juillet–décembre 2025 · données nettoyées (`df_clean`)")

if dff.empty:
    st.warning("Aucune donnée pour les filtres sélectionnés.")
    st.stop()

ca_total = dff["chiffre_affaires"].sum()
profit_total = dff["profit_net"].sum()
panier_moyen = dff["chiffre_affaires"].mean()
taux_annulation = dff["indicateur_annulation"].mean()
taux_retour = dff["indicateur_retour"].mean()
nb_commandes = len(dff)
nb_clients = dff["id_client"].nunique()

c1, c2, c3, c4, c5, c6 = st.columns(6)
c1.metric("CA total", f"{ca_total:,.0f}")
c2.metric("Profit net estimé", f"{profit_total:,.0f}", f"{profit_total/ca_total:.1%} marge")
c3.metric("Panier moyen", f"{panier_moyen:,.1f}")
c4.metric("Commandes", f"{nb_commandes:,}")
c5.metric("Taux d'annulation", f"{taux_annulation:.1%}")
c6.metric("Taux de retour", f"{taux_retour:.1%}")

st.markdown("---")

# ---------------------------------------------------------------------------
# Onglets d'analyse
# ---------------------------------------------------------------------------
tab_global, tab_cat, tab_geo, tab_mkt, tab_clients = st.tabs(
    ["🏁 Performance globale", "🏷️ Catégories", "🌍 Géographie", "📣 Marketing", "👥 Clients"]
)

# === Onglet Performance globale ===================================
with tab_global:
    col1, col2 = st.columns(2)

    with col1:
        statut_counts = dff["statut_commande"].value_counts().reset_index()
        statut_counts.columns = ["statut_commande", "nb"]
        fig = px.bar(
            statut_counts, x="statut_commande", y="nb", color="statut_commande",
            color_discrete_map=COULEURS_STATUT, title="Répartition des commandes par statut",
            labels={"nb": "Nombre de commandes", "statut_commande": ""},
        )
        fig.update_layout(showlegend=False)
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        fig = px.histogram(
            dff, x="chiffre_affaires", nbins=50, title="Distribution du panier (CA par commande)",
            color_discrete_sequence=[PALETTE[0]],
        )
        fig.add_vline(x=panier_moyen, line_dash="dash", line_color=PALETTE[7],
                       annotation_text=f"Moyenne = {panier_moyen:,.0f}")
        st.plotly_chart(fig, use_container_width=True)

    evo_globale = dff.groupby("mois").agg(CA=("chiffre_affaires", "sum"), profit=("profit_net", "sum")).reset_index()
    fig = go.Figure()
    fig.add_bar(x=evo_globale["mois"], y=evo_globale["CA"], name="CA", marker_color=PALETTE[0])
    fig.add_scatter(x=evo_globale["mois"], y=evo_globale["profit"], name="Profit net", mode="lines+markers",
                     marker_color=PALETTE[7], yaxis="y")
    fig.update_layout(title="Évolution mensuelle du CA et du profit net", barmode="group")
    st.plotly_chart(fig, use_container_width=True)

# === Onglet Catégories ==============================================
with tab_cat:
    cat_stats = dff.groupby("categorie").agg(
        CA=("chiffre_affaires", "sum"), marge_brute=("marge_brute", "sum"), profit_net=("profit_net", "sum"),
        nb_commandes=("id_commande", "count"), taux_retour=("indicateur_retour", "mean"),
        taux_annulation=("indicateur_annulation", "mean"), panier_moyen=("chiffre_affaires", "mean"),
    ).sort_values("CA", ascending=False)
    cat_stats["marge_pct"] = cat_stats["marge_brute"] / cat_stats["CA"]

    col1, col2 = st.columns(2)
    with col1:
        fig = px.bar(cat_stats.reset_index(), x="CA", y="categorie", orientation="h", color="categorie",
                     title="Chiffre d'affaires par catégorie")
        fig.update_layout(showlegend=False, yaxis={"categoryorder": "total ascending"})
        st.plotly_chart(fig, use_container_width=True)
    with col2:
        fig = px.bar(cat_stats.reset_index(), x="taux_retour", y="categorie", orientation="h", color="categorie",
                     title="Taux de retour par catégorie")
        fig.update_layout(showlegend=False, xaxis_tickformat=".0%", yaxis={"categoryorder": "total ascending"})
        st.plotly_chart(fig, use_container_width=True)

    evo_cat = dff.pivot_table(index="mois", columns="categorie", values="chiffre_affaires", aggfunc="sum").reset_index()
    fig = px.line(evo_cat, x="mois", y=[c for c in evo_cat.columns if c != "mois"], markers=True,
                  title="Évolution mensuelle du CA par catégorie", labels={"value": "CA", "variable": "Catégorie"})
    st.plotly_chart(fig, use_container_width=True)

    st.dataframe(cat_stats.style.format({"CA": "{:,.0f}", "marge_brute": "{:,.0f}", "profit_net": "{:,.0f}",
                                          "taux_retour": "{:.1%}", "taux_annulation": "{:.1%}",
                                          "panier_moyen": "{:,.1f}", "marge_pct": "{:.1%}"}),
                 use_container_width=True)

    st.info(
        "**Question stratégique — quelle catégorie prioriser ?** Électronique pèse 73% du CA mais "
        "a la marge la plus faible et le taux de retour le plus élevé → à optimiser (retours, marges "
        "fournisseurs). Maison est en forte croissance à marge correcte → à prioriser pour la "
        "croissance. Beauté a la meilleure marge mais un faible volume → potentiel de scale."
    )

# === Onglet Géographie ===============================================
with tab_geo:
    geo_stats = dff.groupby("ville").agg(
        CA=("chiffre_affaires", "sum"), profit_net=("profit_net", "sum"), nb_commandes=("id_commande", "count"),
        taux_annulation=("indicateur_annulation", "mean"), taux_retour=("indicateur_retour", "mean"),
    ).sort_values("CA", ascending=False)

    col1, col2 = st.columns(2)
    with col1:
        fig = px.bar(geo_stats.reset_index(), x="CA", y="ville", orientation="h", color="ville",
                     title="Chiffre d'affaires par ville")
        fig.update_layout(showlegend=False, yaxis={"categoryorder": "total ascending"})
        st.plotly_chart(fig, use_container_width=True)
    with col2:
        fig = px.bar(geo_stats.reset_index(), x="taux_annulation", y="ville", orientation="h", color="ville",
                     title="Taux d'annulation par ville")
        fig.add_vline(x=dff["indicateur_annulation"].mean(), line_dash="dash", line_color="black",
                       annotation_text="Moyenne globale")
        fig.update_layout(showlegend=False, xaxis_tickformat=".0%", yaxis={"categoryorder": "total ascending"})
        st.plotly_chart(fig, use_container_width=True)

    fig = px.treemap(dff, path=["ville", "categorie"], values="chiffre_affaires", color="ville",
                      title="Répartition du CA par ville puis catégorie")
    st.plotly_chart(fig, use_container_width=True)

    st.dataframe(geo_stats.style.format({"CA": "{:,.0f}", "profit_net": "{:,.0f}", "taux_annulation": "{:.1%}",
                                          "taux_retour": "{:.1%}"}), use_container_width=True)

    st.warning(
        "**⚠️ Anomalie Douala :** taux d'annulation ~12,8%, très supérieur aux autres villes (quasi 0%), "
        "quel que soit le mode de paiement → problème opérationnel local à auditer avant d'investir "
        "davantage en marketing sur cette ville. **Kinshasa** reste le marché le plus sûr à consolider."
    )

# === Onglet Marketing =================================================
with tab_mkt:
    mkt_stats = dff.groupby("canal_marketing").agg(
        CA=("chiffre_affaires", "sum"), cout_marketing=("cout_marketing", "sum"), nb_commandes=("id_commande", "count"),
    ).sort_values("CA", ascending=False)
    mkt_stats["ROI"] = (mkt_stats["CA"] - mkt_stats["cout_marketing"]) / mkt_stats["cout_marketing"]

    premier_canal = dff.sort_values("date_commande").groupby("id_client")["canal_marketing"].first()
    nb_cmd_client = dff.groupby("id_client")["id_commande"].nunique()
    retention = pd.DataFrame({"canal_acquisition": premier_canal, "nb_commandes": nb_cmd_client}) \
        .groupby("canal_acquisition").apply(lambda g: (g["nb_commandes"] > 1).mean())
    mkt_stats["taux_retention"] = retention

    col1, col2, col3 = st.columns(3)
    with col1:
        fig = px.bar(mkt_stats.reset_index(), x="CA", y="canal_marketing", orientation="h", color="canal_marketing",
                     title="CA par canal")
        fig.update_layout(showlegend=False, yaxis={"categoryorder": "total ascending"})
        st.plotly_chart(fig, use_container_width=True)
    with col2:
        fig = px.bar(mkt_stats.reset_index(), x="ROI", y="canal_marketing", orientation="h", color="canal_marketing",
                     title="ROI par canal (x fois le coût investi)")
        fig.update_layout(showlegend=False, yaxis={"categoryorder": "total ascending"})
        st.plotly_chart(fig, use_container_width=True)
    with col3:
        fig = px.bar(mkt_stats.reset_index(), x="taux_retention", y="canal_marketing", orientation="h",
                     color="canal_marketing", title="Taux de rétention par canal d'acquisition")
        fig.update_layout(showlegend=False, xaxis_tickformat=".0%", yaxis={"categoryorder": "total ascending"})
        st.plotly_chart(fig, use_container_width=True)

    st.dataframe(mkt_stats.style.format({"CA": "{:,.0f}", "cout_marketing": "{:,.0f}", "ROI": "{:,.1f}",
                                          "taux_retention": "{:.1%}"}), use_container_width=True)

    st.info(
        "**Question stratégique — quel canal financer ?** Email (ROI x232) et Google Ads (ROI x50, "
        "meilleure rétention) sont sous-financés au regard de leur rentabilité → à renforcer. "
        "Influenceur (ROI le plus faible) est candidat à une réduction de budget."
    )

# === Onglet Clients ====================================================
with tab_clients:
    nb_clients_total = dff["id_client"].nunique()
    pct_recurrents = (nb_cmd_client > 1).mean()
    ca_client = dff.groupby("id_client")["chiffre_affaires"].sum().sort_values(ascending=False)
    cum_pct = ca_client.cumsum() / ca_client.sum()
    nb_80 = (cum_pct <= 0.8).sum() + 1

    c1, c2, c3 = st.columns(3)
    c1.metric("Nombre total de clients", f"{nb_clients_total:,}")
    c2.metric("% clients récurrents", f"{pct_recurrents:.1%}")
    c3.metric("Clients générant 80% du CA", f"{nb_80} ({nb_80/nb_clients_total:.1%})")

    col1, col2 = st.columns(2)
    with col1:
        pareto_df = pd.DataFrame({
            "pct_clients": np.arange(1, len(cum_pct) + 1) / len(cum_pct) * 100,
            "pct_ca_cumule": cum_pct.values * 100,
        })
        fig = px.line(pareto_df, x="pct_clients", y="pct_ca_cumule", title="Courbe de Pareto — CA cumulé par client")
        fig.add_hline(y=80, line_dash="dash", line_color=PALETTE[7])
        fig.update_traces(line_color=PALETTE[0])
        fig.update_layout(xaxis_title="% de clients (triés par CA décroissant)", yaxis_title="% du CA cumulé")
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        def segmenter(n):
            if n == 1:
                return "Nouveau (1 commande)"
            elif n <= 3:
                return "Occasionnel (2-3)"
            elif n <= 7:
                return "Régulier (4-7)"
            return "Fidèle (8+)"

        segment_client = nb_cmd_client.apply(segmenter)
        dff["segment_client"] = dff["id_client"].map(segment_client)
        seg_summary = dff.groupby("segment_client").agg(
            nb_clients=("id_client", "nunique"), CA=("chiffre_affaires", "sum")
        ).reindex(["Nouveau (1 commande)", "Occasionnel (2-3)", "Régulier (4-7)", "Fidèle (8+)"]).dropna()
        fig = px.bar(seg_summary.reset_index(), x="segment_client", y="CA", color="segment_client",
                     title="Chiffre d'affaires par segment client")
        fig.update_layout(showlegend=False)
        st.plotly_chart(fig, use_container_width=True)

    st.subheader("Top 10 clients par chiffre d'affaires")
    st.dataframe(ca_client.head(10).reset_index().rename(columns={0: "chiffre_affaires"}).style.format({"chiffre_affaires": "{:,.0f}"}),
                 use_container_width=True)

    st.info(
        "**Question stratégique — comment améliorer la rétention ?** Le segment « Fidèle » (23% des "
        "clients) génère 68% du CA → programme VIP prioritaire. Le segment « Occasionnel » (39% des "
        "clients, 16% du CA) est le plus gros gisement de croissance → campagne de réactivation ciblée."
    )

st.markdown("---")
st.caption("Dashboard généré à partir de data_pipeline.py — cohérent avec le notebook d'analyse et le résumé exécutif.")
