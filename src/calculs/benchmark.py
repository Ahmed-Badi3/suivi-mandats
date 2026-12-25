"""Benchmark SYNTHETIQUE construit a partir de la courbe des taux (ce n'est pas le MBI).

Les taux sont en decimal : 0.03 = 3 %.
Lancer depuis la racine du projet : python -m src.calculs.benchmark
"""
from src.db import connexion

# identifiant : (maturite du taux en jours, duration retenue)
INDICES = {
    "SYNTH_5ANS": (5 * 365, 4.5),  # obligataire
    "SYNTH_3MOIS": (91, 0.0),      # monetaire : portage seul
}


def taux_interpole(courbe, jours):
    """Taux a la maturite demandee, en ligne droite entre les deux points qui l'entourent."""
    maturites = sorted(courbe)
    if jours <= maturites[0]:
        return courbe[maturites[0]]
    if jours >= maturites[-1]:
        return courbe[maturites[-1]]
    haut = next(m for m in maturites if m >= jours)
    bas = max(m for m in maturites if m < jours)
    poids = (jours - bas) / (haut - bas)
    return courbe[bas] + poids * (courbe[haut] - courbe[bas])


def construire_indice(courbes, maturite, duration):
    """courbes = {date: {maturite: taux}}. Renvoie [(date, niveau)], base 100 a la premiere date."""
    dates = sorted(courbes)
    niveaux = [(dates[0], 100.0)]
    for avant, apres in zip(dates, dates[1:]):
        r = rendement_semaine(taux_interpole(courbes[avant], maturite),
                              taux_interpole(courbes[apres], maturite),
                              duration, (apres - avant).days)
        niveaux.append((apres, niveaux[-1][1] * (1 + r)))  # composition, pas addition
    return niveaux


def rendement_semaine(taux_avant, taux_apres, duration, jours):
    """Rendement approche d'une obligation entre deux dates."""
    portage = taux_avant * jours / 365
    effet_taux = -duration * (taux_apres - taux_avant)
    return portage + effet_taux


def main():
    with connexion() as base:
        courbes = {}
        for jour, maturite, taux in base.execute("SELECT date_courbe, maturite_jours, taux FROM courbe_taux"):
            courbes.setdefault(jour, {})[maturite] = float(taux)
        for nom, (maturite, duration) in INDICES.items():
            niveaux = construire_indice(courbes, maturite, duration)
            base.cursor().executemany(
                """INSERT INTO indice_benchmark (benchmark_id, date_valeur, valeur) VALUES (%s, %s, %s)
                   ON CONFLICT (benchmark_id, date_valeur) DO UPDATE SET valeur = EXCLUDED.valeur""",
                [(nom, jour, round(niveau, 6)) for jour, niveau in niveaux])
            print(f"{nom} : {len(niveaux)} dates, de {niveaux[0][0]} a {niveaux[-1][0]}, "
                  f"niveau final {niveaux[-1][1]:.2f}")
        base.execute("""UPDATE mandat m SET benchmark_id =
                            CASE f.categorie WHEN 'obligataire' THEN 'SYNTH_5ANS' ELSE 'SYNTH_3MOIS' END
                        FROM fonds f WHERE f.fonds_id = m.fonds_id""")


if __name__ == "__main__":
    main()
