"""Module 4 : commissions de gestion et controle d'une facture SIMULEE.

Lancer depuis la racine du projet, apres performance.py : python -m src.calculs.commissions

Hypotheses :
- mandat simule de 100 000 000 MAD par fonds au 31/12/2021, qui evolue comme la VL ;
- commission fixe = taux x actif moyen de l'annee x nombre de jours / 365 ;
- commission variable = taux x exces x actif moyen, nulle si l'exces ou la performance est negative.
"""
from src.db import connexion

SIMULE_ENCOURS_INITIAL = 100_000_000
TOLERANCE = 100  # MAD

# Erreurs volontairement placees dans la facture SIMULEE, pour verifier que le controle les voit
SIMULE_ERREURS = {
    ("MA0000040602", "2024"): "taux fixe de 0,25 % au lieu de 0,20 %",
    ("MA0000042210", "2026"): "prime facturee alors que le fonds est sous la reference",
}


def commission_fixe(taux, actif_moyen, jours):
    return taux * actif_moyen * jours / 365


def commission_variable(taux, actif_moyen, rendement_fonds, exces):
    if rendement_fonds <= 0:
        return 0.0
    return taux * max(0.0, exces) * actif_moyen


def main():
    with connexion() as base:
        base.execute(
            """CREATE TABLE IF NOT EXISTS commissions (
                   fonds_id INTEGER NOT NULL REFERENCES fonds (fonds_id),
                   periode TEXT NOT NULL,
                   simule_actif_moyen NUMERIC(20,2) NOT NULL,
                   commission_fixe NUMERIC(16,2) NOT NULL,
                   commission_variable NUMERIC(16,2) NOT NULL,
                   simule_facture NUMERIC(16,2) NOT NULL,
                   ecart NUMERIC(16,2) NOT NULL,
                   statut TEXT NOT NULL,
                   PRIMARY KEY (fonds_id, periode))""")

        lignes = base.execute(
            """WITH vl AS (
                   SELECT fonds_id, date_valeur, valeur_liquidative,
                          first_value(valeur_liquidative) OVER (PARTITION BY fonds_id ORDER BY date_valeur) AS vl_depart
                   FROM vl_fonds),
               annees AS (
                   SELECT fonds_id, to_char(date_valeur, 'YYYY') AS periode,
                          avg(valeur_liquidative / vl_depart) AS indice_moyen, max(date_valeur) AS fin
                   FROM vl GROUP BY 1, 2)
               SELECT f.fonds_id, f.code_isin, f.nom, a.periode, a.indice_moyen,
                      a.fin - lag(a.fin) OVER (PARTITION BY a.fonds_id ORDER BY a.periode) AS jours,
                      p.rendement_fonds, p.exces, m.commission_fixe, m.taux_commission_variable
               FROM annees a
               JOIN fonds f USING (fonds_id)
               JOIN mandat m USING (fonds_id)
               LEFT JOIN performance p ON p.fonds_id = a.fonds_id AND p.periode = a.periode
                                      AND p.type_periode = 'annee'
               ORDER BY f.fonds_id, a.periode""").fetchall()

        for fonds_id, isin, nom, periode, indice, jours, rendement, exces, taux_fixe, taux_var in lignes:
            if rendement is None:
                continue  # 2021 : point de depart seulement
            actif = SIMULE_ENCOURS_INITIAL * float(indice)
            fixe = commission_fixe(float(taux_fixe), actif, jours)
            variable = commission_variable(float(taux_var), actif, float(rendement), float(exces))

            facture = fixe + variable
            if (isin, periode) == ("MA0000040602", "2024"):
                facture += commission_fixe(0.0005, actif, jours)
            if (isin, periode) == ("MA0000042210", "2026"):
                facture += 50_000
            ecart = facture - fixe - variable
            statut = "ecart" if abs(ecart) > TOLERANCE else "conforme"

            base.execute(
                """INSERT INTO commissions VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                   ON CONFLICT (fonds_id, periode) DO UPDATE SET
                       simule_actif_moyen = EXCLUDED.simule_actif_moyen,
                       commission_fixe = EXCLUDED.commission_fixe,
                       commission_variable = EXCLUDED.commission_variable,
                       simule_facture = EXCLUDED.simule_facture,
                       ecart = EXCLUDED.ecart, statut = EXCLUDED.statut""",
                (fonds_id, periode, actif, fixe, variable, facture, ecart, statut))
            print(f"{nom:26} {periode} | fixe {fixe:>10,.0f} | variable {variable:>10,.0f} | "
                  f"ecart {ecart:>8,.0f} {statut}")


if __name__ == "__main__":
    main()
