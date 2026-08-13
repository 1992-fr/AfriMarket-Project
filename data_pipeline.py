# -*- coding: utf-8 -*-
"""
data_pipeline.py
=================
Module partagé de nettoyage et de feature engineering pour le projet AfriMarket.

Ce module est importé à la fois par le notebook d'analyse (notebook_analyse_afrimarket.ipynb)
et par le dashboard Streamlit (dashboard.py), afin de garantir que les deux livrables
utilisent EXACTEMENT la même logique de nettoyage et les mêmes définitions d'indicateurs.

Auteur : Analyse AfriMarket
"""

import re
import pandas as pd
import numpy as np

RAW_FILE = "afrimarket_dataset_senior - afrimarket_dataset_senior.csv (3).csv"

# ---------------------------------------------------------------------------
# Hypothèses de marge par catégorie (marge brute avant coûts logistique/marketing)
# À défaut de coût d'achat réel dans le dataset, on applique un taux de marge
# brute estimé par catégorie, cohérent avec les pratiques du e-commerce Afrique
# de l'Ouest/Centrale (l'électronique a la marge la plus faible, la mode/beauté
# les marges les plus élevées).
# ---------------------------------------------------------------------------
TAUX_MARGE_BRUTE = {
    "Mode": 0.45,
    "Beauté": 0.50,
    "Maison": 0.35,
    "Électronique": 0.18,
}


def charger_donnees_brutes(path: str = RAW_FILE) -> pd.DataFrame:
    """Charge le CSV brut tel quel (aucun nettoyage)."""
    df = pd.read_csv(path, encoding="utf-8")
    return df


def nettoyer_donnees(df_raw: pd.DataFrame) -> pd.DataFrame:
    """
    Applique le pipeline de nettoyage complet et retourne df_clean.

    Étapes (dans l'ordre) :
      1. Nettoyage des chaînes (espaces superflus)
      2. Suppression des doublons stricts
      3. Standardisation des dates
      4. Reconstruction fiable de la catégorie à partir du nom de produit
      5. Correction des villes mal orthographiées
      6. Uniformisation des statuts de commande
      7. Traitement des remises négatives (sentinelle d'erreur)
      8. Traitement des prix aberrants (sentinelle d'erreur -50)
      9. Traitement des quantités nulles
    """
    df = df_raw.copy()

    # 1. Nettoyage des espaces superflus sur les colonnes texte
    col_texte = df.select_dtypes(include=["object", "str"]).columns
    for c in col_texte:
        df[c] = df[c].astype(str).str.strip()

    # 2. Doublons stricts : 100 commandes sont dupliquées à l'identique
    #    (mêmes 14 colonnes, y compris id_commande) -> on ne garde que la 1ère occurrence.
    nb_avant = len(df)
    df = df.drop_duplicates(keep="first")
    df = df.drop_duplicates(subset="id_commande", keep="first")
    nb_apres = len(df)
    df.attrs["doublons_supprimes"] = nb_avant - nb_apres

    # 3. Dates : déjà au format ISO AAAA-MM-JJ -> conversion en datetime
    df["date_commande"] = pd.to_datetime(df["date_commande"], format="%Y-%m-%d", errors="coerce")

    # 4. Catégorie : la colonne brute contient une valeur corrompue "electronique"
    #    (minuscule, sans accent) qui NE correspond PAS uniquement à des produits
    #    électroniques (vérifié par croisement avec nom_produit : elle se répartit sur
    #    les 4 vraies familles). On reconstruit donc la catégorie à partir du nom du
    #    produit (source fiable à 100%) plutôt que de simplement corriger l'orthographe.
    df["categorie"] = df["nom_produit"].str.extract(r"^Produit_([A-Za-zÀ-ÿ]+)_")[0]

    # 5. Villes mal orthographiées
    correction_villes = {
        "Kinshassa": "Kinshasa",
    }
    df["ville"] = df["ville"].replace(correction_villes)

    # 6. Statuts de commande : casse incohérente (Livrée / livrée / retournée / Annulée)
    df["statut_commande"] = df["statut_commande"].str.lower().str.capitalize()
    # normalise "Retounée"/variantes accentuées éventuelles -> garder mapping explicite
    statut_map = {"Livrée": "Livrée", "Retournée": "Retournée", "Annulée": "Annulée"}
    df["statut_commande"] = df["statut_commande"].map(statut_map).fillna(df["statut_commande"])

    # 7. Remises négatives : 614 lignes valent exactement -0.10 (sentinelle d'erreur,
    #    pas un signe inversé exploitable). On les traite comme des valeurs manquantes
    #    et on les impute par la médiane de remise de la même catégorie (préserve le
    #    fait que "Mode" a des remises structurellement plus élevées que les autres familles).
    med_remise_categorie = df.loc[df["remise"] >= 0].groupby("categorie")["remise"].median()
    mask_remise_invalide = df["remise"] < 0
    df.loc[mask_remise_invalide, "remise"] = df.loc[mask_remise_invalide, "categorie"].map(med_remise_categorie)
    df.attrs["remises_negatives_corrigees"] = int(mask_remise_invalide.sum())

    # 8. Prix aberrants : 632 prix négatifs, dont 610 valent exactement -50.00.
    #    Il s'agit d'une sentinelle d'erreur injectée (pas un vrai prix inversé : sa valeur
    #    absolue ne correspond pas à la gamme de prix réelle de la catégorie, ex. Électronique
    #    ~400 en moyenne vs 50 après abs()). On impute donc par la médiane de prix de la
    #    même catégorie plutôt que de prendre la valeur absolue.
    med_prix_categorie = df.loc[df["prix_unitaire"] > 0].groupby("categorie")["prix_unitaire"].median()
    mask_prix_invalide = df["prix_unitaire"] <= 0
    df.loc[mask_prix_invalide, "prix_unitaire"] = df.loc[mask_prix_invalide, "categorie"].map(med_prix_categorie)
    df.attrs["prix_aberrants_corriges"] = int(mask_prix_invalide.sum())

    # 9. Quantités nulles : 608 commandes affichent quantite=0, impossible pour une commande
    #    passée. Ce n'est pas corrélé au statut (proportion Livrée/Retournée/Annulée similaire
    #    au reste du dataset) -> traité comme donnée manquante, imputée par la médiane globale
    #    (constante = 2 quelle que soit la catégorie).
    mediane_quantite = df.loc[df["quantite"] > 0, "quantite"].median()
    mask_qte_invalide = df["quantite"] <= 0
    df.loc[mask_qte_invalide, "quantite"] = mediane_quantite
    df.attrs["quantites_nulles_corrigees"] = int(mask_qte_invalide.sum())

    df = df.reset_index(drop=True)
    return df


def ajouter_features(df_clean: pd.DataFrame) -> pd.DataFrame:
    """
    Ajoute les colonnes dérivées (feature engineering) à df_clean :
      chiffre_affaires, marge_brute, profit_net, mois, indicateur_retour,
      nombre_commandes_par_client, valeur_vie_client (CLV simplifiée).
    """
    df = df_clean.copy()

    # --- Indicateurs de commande ---
    # Chiffre d'affaires net de la commande (remise appliquée), avant coûts.
    df["chiffre_affaires"] = df["prix_unitaire"] * df["quantite"] * (1 - df["remise"])

    # Marge brute estimée = CA x taux de marge brute de la catégorie
    df["taux_marge_categorie"] = df["categorie"].map(TAUX_MARGE_BRUTE)
    df["marge_brute"] = df["chiffre_affaires"] * df["taux_marge_categorie"]

    # Profit net estimé = marge brute - coût de livraison - coût marketing
    df["profit_net"] = df["marge_brute"] - df["cout_livraison"] - df["cout_marketing"]

    # Composantes temporelles
    df["mois"] = df["date_commande"].dt.to_period("M").astype(str)
    df["mois_num"] = df["date_commande"].dt.month
    df["annee"] = df["date_commande"].dt.year

    # Indicateur de retour (1 si commande retournée, 0 sinon)
    df["indicateur_retour"] = (df["statut_commande"] == "Retournée").astype(int)
    df["indicateur_annulation"] = (df["statut_commande"] == "Annulée").astype(int)
    df["indicateur_livree"] = (df["statut_commande"] == "Livrée").astype(int)

    # Nombre de commandes par client (répété sur chaque ligne du client)
    df["nombre_commandes_par_client"] = df.groupby("id_client")["id_commande"].transform("count")

    # Valeur vie client (CLV simplifiée) = somme du profit net généré par le client
    # sur toute la période observée (proxy de la valeur totale déjà captée par client).
    clv = df.groupby("id_client")["profit_net"].transform("sum")
    df["valeur_vie_client"] = clv

    return df


def pipeline_complet(path: str = RAW_FILE):
    """Exécute le pipeline complet et retourne (df_raw, df_clean, rapport_audit)."""
    df_raw = charger_donnees_brutes(path)
    df_clean = nettoyer_donnees(df_raw)
    df_clean = ajouter_features(df_clean)

    rapport = {
        "lignes_brutes": len(df_raw),
        "lignes_propres": len(df_clean),
        "doublons_supprimes": df_clean.attrs.get("doublons_supprimes", 0),
        "remises_negatives_corrigees": df_clean.attrs.get("remises_negatives_corrigees", 0),
        "prix_aberrants_corriges": df_clean.attrs.get("prix_aberrants_corriges", 0),
        "quantites_nulles_corrigees": df_clean.attrs.get("quantites_nulles_corrigees", 0),
    }
    return df_raw, df_clean, rapport


if __name__ == "__main__":
    df_raw, df_clean, rapport = pipeline_complet()
    print("Rapport de nettoyage :", rapport)
    print(df_clean.head())
    print(df_clean.dtypes)
