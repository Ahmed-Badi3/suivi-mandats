# Suivi de mandats de gestion obligataire

Projet pédagogique sur données publiques ou simulées. Ce n'est pas un conseil en investissement,
et il ne reproduit les outils d'aucune institution.

**Site en ligne : https://suivi-mandats-nine.vercel.app**

## Aperçu

![Tableau de bord : performance et alertes](docs/tableau_de_bord.png)

*Référence synthétique et mandat fictif.*

## Ce que fait le projet
1. Compare chaque fonds à sa référence, par mois, trimestre et année.
2. Mesure la tracking error et le ratio d'information.
3. Enregistre les alertes du mandat (tracking error, duration).
4. Calcule les commissions et les compare à une facture simulée.
5. Portefeuille **simulé** : duration, key durations et scénarios de taux.
6. PNL expliqué : portage, roll-down, effet taux, résiduel.
7. Rapport mensuel et tableau de bord Power BI (première page).
8. Site web : vue d'ensemble, performance (1 an, 3 ans, tout), risque et alertes, commissions,
   scénarios de taux, méthode, et un assistant IA qui répond aux questions sur les chiffres affichés.

## Technologies
Python (pandas, SQLAlchemy), PostgreSQL, Power BI, pytest. Site en HTML et JavaScript, hébergé sur Vercel.
Les indicateurs sont calculés en Python ou en SQL ; Power BI et le site les affichent.

Documents : [rapport du projet (PDF)](docs/rapport_projet.pdf), [rapport mensuel](docs/rapport_2026-12.md),
[fiches par indicateur](fiches/).

## Limites
- La duration n'est publiée qu'en fourchette ; la concentration par émetteur n'est pas contrôlée.
- Quelques dates de courbe des taux manquent.

## Données
- VL et actif net de 4 OPCVM : ASFIM (hebdomadaire, depuis fin 2021).
- Courbe des taux de référence : Bank Al-Maghrib.
- Mandat, encours, factures et portefeuille de bons du Trésor : **fictifs ou simulés**.

## Hypothèses
- Benchmark **synthétique** (ce n'est pas le MBI) : taux à 5 ans et duration 4,5 (obligataire),
  taux à 3 mois en portage seul (monétaire).
- Encours **simulé** de 100 millions MAD par fonds, qui évolue comme la VL.
- Commission variable nulle si l'excès ou la performance du fonds est négative.
- Factures **simulées**, avec deux erreurs placées volontairement pour démontrer le contrôle.

## Lancer le projet
Copier `.env.example` en `.env`, créer la base `suivi_mandats`, exécuter `sql/01_schema.sql`, puis :

    pip install -r requirements.txt
    python -m src.collecte.asfim
    python -m src.collecte.bkam
    # exécuter sql/03_mandat.sql
    python -m src.calculs.benchmark
    python -m src.calculs.performance
    python -m src.calculs.risque
    python -m src.controles.mandat
    python -m src.calculs.commissions
    # exécuter sql/02_vues.sql (vues pour Power BI)
    python -m src.calculs.portefeuille
    python -m src.calculs.pnl
    python -m src.rapport
    python -m src.rapport_projet   # PDF, demande Chrome
    python -m src.export_web       # met à jour web/data.json, lu par le site
    pytest
