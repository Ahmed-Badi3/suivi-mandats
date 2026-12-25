"""Module 5 : portefeuille SIMULE de bons du Tresor, valorise avec la courbe de Bank Al-Maghrib.

Lancer depuis la racine du projet : python -m src.calculs.portefeuille
Simplification : chaque flux est actualise au taux de la courbe a sa maturite
(la courbe publiee n'est pas une courbe zero-coupon).
"""
from src.calculs.benchmark import taux_interpole
from src.db import connexion

# (nom, montant nominal en MAD, coupon annuel, maturite en annees) : titres inventes
SIMULE_PORTEFEUILLE = [
    ("simule_BDT_2ans", 40_000_000, 0.025, 2),
    ("simule_BDT_5ans", 40_000_000, 0.030, 5),
    ("simule_BDT_10ans", 20_000_000, 0.035, 10),
]
POINT_DE_BASE = 0.0001
POINTS_CLES = [2, 5, 10]  # annees

# Scenarios : choc de taux aux points cles (en decimal)
SCENARIOS = {
    "hausse parallele +1 pt": {2: 0.01, 5: 0.01, 10: 0.01},
    "pentification (long monte plus)": {2: 0.0, 5: 0.005, 10: 0.01},
    "aplatissement (court monte plus)": {2: 0.01, 5: 0.005, 10: 0.0},
}


def prix(nominal, coupon, annees, courbe, choc=0.0, anciennete=0.0):
    """Somme des flux futurs actualises.

    choc : un nombre ajoute a tous les taux, ou {annees: choc} interpole entre ces points.
    anciennete : annees ecoulees depuis l'achat (chaque flux s'est rapproche d'autant).
    """
    total = 0.0
    for t in range(1, annees + 1):
        flux = nominal * coupon + (nominal if t == annees else 0)
        reste = t - anciennete
        ajout = taux_interpole(choc, reste) if isinstance(choc, dict) else choc
        taux = taux_interpole(courbe, reste * 365) + ajout
        total += flux / (1 + taux) ** reste
    return total


def duration_modifiee(nominal, coupon, annees, courbe):
    """Variation relative du prix pour une variation de taux, mesuree avec +/- 1 point de base."""
    p = prix(nominal, coupon, annees, courbe)
    hausse = prix(nominal, coupon, annees, courbe, POINT_DE_BASE)
    baisse = prix(nominal, coupon, annees, courbe, -POINT_DE_BASE)
    return (baisse - hausse) / (2 * p * POINT_DE_BASE)


def key_duration(nominal, coupon, annees, courbe, point):
    """Sensibilite quand seul le taux du point cle bouge (les voisins restent fixes)."""
    p = prix(nominal, coupon, annees, courbe)
    hausse = prix(nominal, coupon, annees, courbe, {k: POINT_DE_BASE * (k == point) for k in POINTS_CLES})
    baisse = prix(nominal, coupon, annees, courbe, {k: -POINT_DE_BASE * (k == point) for k in POINTS_CLES})
    return (baisse - hausse) / (2 * p * POINT_DE_BASE)


def valeur_portefeuille(courbe, choc=0.0):
    return sum(prix(n, c, a, courbe, choc) for _, n, c, a in SIMULE_PORTEFEUILLE)


def main():
    with connexion() as base:
        jour = base.execute("SELECT max(date_courbe) FROM courbe_taux").fetchone()[0]
        courbe = {m: float(t) for m, t in base.execute(
            "SELECT maturite_jours, taux FROM courbe_taux WHERE date_courbe = %s", (jour,))}
    lignes = [(nom, prix(n, c, a, courbe), duration_modifiee(n, c, a, courbe))
              for nom, n, c, a in SIMULE_PORTEFEUILLE]
    total = sum(v for _, v, _ in lignes)
    print(f"Courbe du {jour}")
    for nom, valeur, duration in lignes:
        print(f"{nom:18} valeur {valeur:>13,.0f} MAD | poids {valeur / total:5.1%} | duration {duration:.2f}")
    d = sum(v * d for _, v, d in lignes) / total
    print(f"Portefeuille       valeur {total:>13,.0f} MAD | duration {d:.2f}")

    print("\nKey durations du portefeuille")
    for point in POINTS_CLES:
        kd = sum(prix(n, c, a, courbe) * key_duration(n, c, a, courbe, point)
                 for _, n, c, a in SIMULE_PORTEFEUILLE) / total
        print(f"  {point:>2} ans : {kd:.2f}")

    print("\nScenarios")
    for nom, choc in SCENARIOS.items():
        effet = valeur_portefeuille(courbe, choc) - total
        print(f"  {nom:34} {effet:>13,.0f} MAD ({effet / total:+.2%})")


if __name__ == "__main__":
    main()
