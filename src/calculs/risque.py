"""Module 2 : tracking error et ratio d'information, a partir des exces mensuels.

Lancer depuis la racine du projet, apres performance.py : python -m src.calculs.risque
"""
import pandas as pd

from src.db import connexion


def tracking_error(exces_mensuels):
    """Ecart-type des exces mensuels, annualise."""
    return pd.Series(exces_mensuels, dtype=float).std() * 12 ** 0.5


def ratio_information(exces_mensuels):
    """Exces annualise (moyenne mensuelle x 12) divise par la tracking error."""
    return pd.Series(exces_mensuels, dtype=float).mean() * 12 / tracking_error(exces_mensuels)


def main():
    with connexion() as base:
        base.execute(
            """CREATE TABLE IF NOT EXISTS risque (
                   fonds_id INTEGER PRIMARY KEY REFERENCES fonds (fonds_id),
                   nb_mois INTEGER NOT NULL,
                   tracking_error NUMERIC(12,8) NOT NULL,
                   ratio_information NUMERIC(12,6) NOT NULL)""")
        fonds = base.execute(
            """SELECT f.fonds_id, f.nom, m.tracking_error_max
               FROM fonds f JOIN mandat m USING (fonds_id) ORDER BY f.fonds_id""").fetchall()
        for fonds_id, nom, limite in fonds:
            exces = [float(l[0]) for l in base.execute(
                """SELECT exces FROM performance
                   WHERE fonds_id = %s AND type_periode = 'mois' ORDER BY periode""", (fonds_id,))]
            te, ratio = float(tracking_error(exces)), float(ratio_information(exces))
            base.execute(
                """INSERT INTO risque VALUES (%s, %s, %s, %s)
                   ON CONFLICT (fonds_id) DO UPDATE SET nb_mois = EXCLUDED.nb_mois,
                       tracking_error = EXCLUDED.tracking_error,
                       ratio_information = EXCLUDED.ratio_information""",
                (fonds_id, len(exces), te, ratio))
            # tracking error sur les 36 derniers mois, pour voir si elle a change
            recente = float(tracking_error(exces[-36:]))
            print(f"{nom} : {len(exces)} mois | TE {te:.2%} (36 derniers mois {recente:.2%}, "
                  f"limite {float(limite):.2%}) | ratio d'information {ratio:.2f}")


if __name__ == "__main__":
    main()
