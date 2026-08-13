# AfriMarket — Analyse Stratégique des Ventes

Analyse complète des commandes AfriMarket (juillet–décembre 2025) : audit et nettoyage des
données, feature engineering, analyses business (catégories, géographie, marketing, clients),
et livrables prêts pour la direction (notebook, dashboard interactif, rapport PDF, présentation
PowerPoint).

**Période couverte :** juillet – décembre 2025
**Volume analysé :** 10 000 commandes propres (sur 10 100 lignes brutes)
**Dernière mise à jour :** 13 août 2026

---

## Sommaire

- [Aperçu des livrables](#aperçu-des-livrables)
- [Structure du dépôt](#structure-du-dépôt)
- [Données](#données)
- [Installation](#installation)
- [Utilisation](#utilisation)
- [Méthodologie](#méthodologie)
- [Résultats clés](#résultats-clés)
- [Les 5 recommandations stratégiques](#les-5-recommandations-stratégiques)
- [Limites et hypothèses](#limites-et-hypothèses)
- [Prochaines étapes](#prochaines-étapes)

---

## Aperçu des livrables

| Livrable | Fichier | Description |
|---|---|---|
| 📓 Notebook d'analyse | `notebook_analyse_afrimarket.ipynb` | Audit, nettoyage, feature engineering et 5 analyses business, entièrement commenté et exécuté |
| 🧩 Module de nettoyage | `data_pipeline.py` | Logique de nettoyage/feature engineering partagée entre le notebook et le dashboard (source unique de vérité) |
| 📊 Dashboard interactif | `dashboard.py` | Application Streamlit avec filtres et 5 onglets d'analyse |
| 📄 Résumé exécutif (web) | `RESUME_EXECUTIF.html` | Version HTML autonome du résumé exécutif (5 pages) |
| 📕 Rapport PDF | `AfriMarket_Rapport_Strategique.pdf` | Version imprimable du résumé exécutif (1 couverture + 5 pages) |
| 📽️ Présentation direction | `AfriMarket_Presentation_Direction.pptx` | Diaporama PowerPoint (12 slides) prêt à présenter |
| 📦 Dépendances | `requirements.txt` / `requirements-dev.txt` | Dépendances de déploiement (Streamlit) et de développement local |

---

## Structure du dépôt

```
Projet AfriMarket/
├── afrimarket_dataset_senior - afrimarket_dataset_senior.csv (3).csv   # Données brutes (source)
├── data_pipeline.py                       # Nettoyage + feature engineering (module partagé)
├── notebook_analyse_afrimarket.ipynb       # Notebook d'analyse complet
├── dashboard.py                            # Dashboard Streamlit
├── RESUME_EXECUTIF.html                    # Résumé exécutif (HTML, 5 pages)
├── AfriMarket_Rapport_Strategique.pdf      # Résumé exécutif (PDF, 5 pages)
├── AfriMarket_Presentation_Direction.pptx  # Présentation PowerPoint (12 slides)
├── requirements.txt                        # Dépendances de déploiement (Streamlit Cloud)
├── requirements-dev.txt                    # Dépendances complètes (notebook, exports, dev local)
└── README.md                               # Ce fichier
```

---

## Données

### Source

Le fichier `afrimarket_dataset_senior - afrimarket_dataset_senior.csv (3).csv` contient
10 100 commandes e-commerce passées entre juillet et décembre 2025 sur huit villes d'Afrique de
l'Ouest et Centrale (Abidjan, Brazzaville, Cotonou, Dakar, Douala, Kinshasa, Libreville, Lomé).

### Schéma des colonnes

| Colonne | Type | Description |
|---|---|---|
| `id_commande` | str | Identifiant unique de commande |
| `date_commande` | date | Date de la commande |
| `id_client` | str | Identifiant client |
| `ville` | str | Ville de livraison |
| `categorie` | str | Catégorie produit (Mode, Beauté, Maison, Électronique) |
| `nom_produit` | str | Nom du produit |
| `prix_unitaire` | float | Prix unitaire |
| `quantite` | int | Quantité commandée |
| `remise` | float | Taux de remise appliqué |
| `cout_livraison` | float | Coût de livraison |
| `methode_paiement` | str | Mobile Money, Carte, Virement, Paiement à la livraison |
| `canal_marketing` | str | Instagram Ads, Google Ads, Email, Influenceur |
| `cout_marketing` | float | Coût marketing attribué à la commande |
| `statut_commande` | str | Livrée, Retournée, Annulée |

### Problèmes de qualité détectés & traitement

Le détail complet de l'audit (avec le raisonnement derrière chaque décision) est dans la
section 1 du notebook. Résumé :

| Problème détecté | Ampleur | Traitement appliqué |
|---|---|---|
| Commandes strictement dupliquées | 100 | Suppression (1ère occurrence conservée) |
| Catégorie corrompue (`"electronique"`, minuscule sans accent) | 606 lignes | Reconstruite depuis `nom_produit`, seule source fiable à 100% |
| Ville mal orthographiée (`"Kinshassa"`) | 605 lignes | Fusionnée avec `"Kinshasa"` |
| Prix négatifs (sentinelle d'erreur à -50,00) | 622 lignes | Imputés par la médiane de prix de la catégorie |
| Remises négatives (sentinelle d'erreur à -0,10) | 600 lignes | Imputées par la médiane de remise de la catégorie |
| Quantités nulles (commande à 0 article) | 600 lignes | Imputées par la médiane globale (2) |

> **Pourquoi imputer plutôt que supprimer ?** Les prix négatifs valent à 97% exactement -50,00 —
> une sentinelle d'erreur, pas un signe inversé exploitable (sa valeur absolue est très en dessous
> du prix réel moyen de l'Électronique). Supprimer ces lignes aurait éliminé ~18% des commandes,
> dont beaucoup livrées et payées ; l'imputation par médiane de catégorie préserve le volume sans
> fausser les montants.

Le nettoyage produit `df_clean` : **10 000 commandes** propres, prêtes pour l'analyse.

---

## Installation

Prérequis : Python 3.10+.

**Pour lancer uniquement le dashboard** (ou le déployer sur Streamlit Cloud) :

```bash
pip install -r requirements.txt
```

**Pour travailler sur le notebook, régénérer les graphiques, le PDF ou le PowerPoint** :

```bash
pip install -r requirements-dev.txt
python -m playwright install chromium   # nécessaire une seule fois, pour l'export PDF
```

---

## Utilisation

### 1. Notebook d'analyse

```bash
jupyter lab notebook_analyse_afrimarket.ipynb
```

Le notebook est autonome : il charge le CSV brut, applique le nettoyage via `data_pipeline.py`,
construit les indicateurs, puis déroule les 5 analyses business avec visualisations
(Matplotlib, Seaborn, Plotly) et réponses aux questions stratégiques.

### 2. Dashboard Streamlit (local)

```bash
streamlit run dashboard.py
```

Ouvre une application avec filtres (période, ville, catégorie, canal, statut) et 5 onglets :
Performance globale, Catégories, Géographie, Marketing, Clients.

### 3. Déploiement sur Streamlit Community Cloud

1. Pousser `dashboard.py`, `data_pipeline.py`, le CSV et `requirements.txt` à la racine d'un
   dépôt GitHub (public ou privé).
2. Sur [share.streamlit.io](https://share.streamlit.io), créer une nouvelle app en pointant vers
   ce dépôt, avec `dashboard.py` comme fichier principal.
3. Streamlit installe automatiquement les dépendances listées dans `requirements.txt`.

### 4. Régénérer le rapport PDF ou la présentation PowerPoint

Ces deux fichiers sont déjà générés dans le dépôt. Pour les reconstruire après une modification
du contenu :

- **PDF** : le fichier `RESUME_EXECUTIF.html` embarque une feuille de style d'impression dédiée
  (`@media print`) qui pagine le document en 5 pages A4. Il peut être réexporté en PDF avec
  n'importe quel moteur Chromium headless (ex. Playwright, `page.pdf()` avec
  `print_background=True` et `prefer_css_page_size=True`).
- **PowerPoint** : généré via `python-pptx`, à partir des mêmes chiffres que le notebook et le
  dashboard, avec des graphiques Matplotlib utilisant la palette de couleurs partagée.

---

## Méthodologie

### Feature engineering (`data_pipeline.ajouter_features`)

| Colonne créée | Définition |
|---|---|
| `chiffre_affaires` | `prix_unitaire × quantite × (1 - remise)` |
| `taux_marge_categorie` | Taux de marge brute estimé par catégorie (voir [Limites](#limites-et-hypothèses)) |
| `marge_brute` | `chiffre_affaires × taux_marge_categorie` |
| `profit_net` | `marge_brute - cout_livraison - cout_marketing` |
| `mois` | Mois de la commande (`AAAA-MM`) |
| `indicateur_retour` / `indicateur_annulation` / `indicateur_livree` | Indicateurs binaires dérivés de `statut_commande` |
| `nombre_commandes_par_client` | Nombre total de commandes du client |
| `valeur_vie_client` | CLV simplifiée = somme du profit net généré par le client |

### Palette graphique

Une palette catégorielle unique (bleu `#2a78d6`, orange `#eb6834`, aqua `#1baf7a`, jaune
`#eda100`…) est appliquée de façon cohérente sur le notebook, le dashboard, le rapport PDF et la
présentation PowerPoint — une même catégorie (ex. Électronique) garde toujours la même couleur
d'un support à l'autre.

---

## Résultats clés

| Indicateur | Valeur |
|---|---|
| CA total | 2,72M |
| Profit net estimé | 516K (18,9% de marge) |
| Panier moyen | 272 |
| Taux d'annulation | 1,9% |
| Taux de retour | 8,2% |
| Clients uniques | 1 772 (75,5% de récurrents) |
| Concentration du CA | 32% des clients génèrent 80% du CA |

**Points saillants :**
- **Électronique** pèse 73% du CA mais a la marge la plus faible (18%) et le taux de retour le
  plus élevé (15,5%).
- **Douala** affiche un taux d'annulation de 12,8% — 6 à 40× supérieur à toutes les autres villes
  — signe d'un problème opérationnel local, pas marketing.
- **Email** a un ROI marketing de ×232 pour un budget quasi nul, très sous-financé face à
  Instagram Ads (×25) et Influenceur (×22).
- Le segment **« Fidèle » (8+ commandes)** ne représente que 23% des clients mais génère 68% du
  CA total.

---

## Les 5 recommandations stratégiques

1. **Corriger en urgence l'anomalie opérationnelle de Douala** — audit logistique/paiement sous
   30 jours, gel du budget marketing sur la ville jusqu'à correction.
2. **Réallouer le budget marketing vers Email et Google Ads** — tripler Email, augmenter Google
   Ads de 30-50%, réduire Influenceur de 30%, à budget constant.
3. **Réduire le taux de retour d'Électronique** — audit qualité des 10 références les plus
   retournées, renforcement des fiches produit et du SAV.
4. **Lancer un programme VIP pour le segment « Fidèle »** — livraison prioritaire, offres
   exclusives, account manager dédié au top 50 clients.
5. **Réactiver le segment « Occasionnel »** — campagne de relance (Email + Google Ads) incitant
   à la 3e/4e commande, priorisée sur Maison et Beauté.

Le détail de chaque recommandation (chiffrage, plan d'action) figure dans la section 5 du
notebook, la dernière page du rapport PDF et la slide 10 de la présentation.

---

## Limites et hypothèses

- **Pas de coût d'achat réel dans le dataset** : la marge brute et le profit net reposent sur un
  taux de marge estimé par catégorie (Beauté 50%, Mode 45%, Maison 35%, Électronique 18%),
  documenté dans `data_pipeline.py` (`TAUX_MARGE_BRUTE`). **À recalibrer avec les taux comptables
  réels d'AfriMarket dès qu'ils sont disponibles** — cela changerait les montants de profit mais
  pas les conclusions qualitatives (Électronique reste la catégorie à plus faible marge relative).
- **Devise non précisée** dans le fichier source ; les montants sont exprimés en unités
  monétaires génériques.
- Les imputations (prix, remises, quantités) utilisent la médiane par catégorie — une approche
  robuste mais qui lisse la variance réelle de ces ~6% de lignes corrigées.

---

## Prochaines étapes

1. Partager les 5 recommandations avec les équipes Opérations (Douala, Électronique), Marketing
   (réallocation budget) et CRM (programme fidélité).
2. Valider ou recalibrer les hypothèses de marge avec la comptabilité.
3. Mettre en place un suivi mensuel des KPIs via le dashboard Streamlit (déployé en continu).
4. Revoir les 5 recommandations sous 30/60/90 jours pour mesurer leur impact.
