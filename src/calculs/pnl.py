"""Module 6 : PNL explique (simplifie) du portefeuille SIMULE entre deux dates.

Lancer depuis la racine du projet : python -m src.calculs.pnl
Hypotheses : portefeuille achete a la date de debut, aucun coupon verse sur la periode (< 1 an),
effet spread nul (bons du Tresor uniquement). Le residuel regroupe ce que les deux effets
n'expliquent pas (convexite, courbe resumee a trois points).
"""
from datetime import date

from src.calculs.benchmark import taux_interpole
from src.calculs.portefeuille import POINTS_CLES, SIMULE_PORTEFEUILLE, key_duration, prix
from src.db import connexion

DEBUT, FIN = date(2026, 9, 11), date(2026, 12, 18)


def portage(valeur, taux, jours):
    """Ce que rapporte le temps qui passe, a taux inchanges."""
    return valeur * taux * jours / 365


def effet_taux(valeur, key_durations, variations):
    """- somme des key durations x variations de taux, en MAD."""
    return -valeur * sum(key_durations[k] * variations[k] for k in key_durations)


def expliquer(courbe_debut, courbe_fin, jours):
    total = {"pnl": 0.0, "portage": 0.0, "roll_down": 0.0, "effet_taux": 0.0}
    variations = {k: taux_interpole(courbe_fin, k * 365) - taux_interpole(courbe_debut, k * 365)
                  for k in POINTS_CLES}
    for _, nominal, coupon, annees in SIMULE_PORTEFEUILLE:
        avant = prix(nominal, coupon, annees, courbe_debut)
        apres = prix(nominal, coupon, annees, courbe_fin, anciennete=jours / 365)
        kd = {k: key_duration(nominal, coupon, annees, courbe_debut, k) for k in POINTS_CLES}
        total["pnl"] += apres - avant
        carry = portage(avant, taux_interpole(courbe_debut, annees * 365), jours)
        total["portage"] += carry
        # roll-down : effet du temps a courbe inchangee, au-dela du portage
        total["roll_down"] += prix(nominal, coupon, annees, courbe_debut, anciennete=jours / 365) - avant - carry
        total["effet_taux"] += effet_taux(avant, kd, variations)
    total["residuel"] = total["pnl"] - total["portage"] - total["roll_down"] - total["effet_taux"]
    return total, variations


def main():
    with connexion() as base:
        courbes = []
        for jour in (DEBUT, FIN):
            courbe = {m: float(t) for m, t in base.execute(
                "SELECT maturite_jours, taux FROM courbe_taux WHERE date_courbe = %s", (jour,))}
            if not courbe:
                raise ValueError(f"pas de courbe au {jour}")
            courbes.append(courbe)
    resultat, variations = expliquer(*courbes, (FIN - DEBUT).days)
    print(f"Du {DEBUT} au {FIN}")
    for k, v in variations.items():
        print(f"  taux {k:>2} ans : {v * 10000:+.0f} points de base")
    for nom, montant in resultat.items():
        print(f"{nom:11} {montant:>+13,.0f} MAD")


if __name__ == "__main__":
    main()
