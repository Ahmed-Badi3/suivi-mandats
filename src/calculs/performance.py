"""Module 1 : performance des fonds contre leur benchmark, par mois, trimestre et annee.

Lancer depuis la racine du projet : python -m src.calculs.performance
"""
import pandas as pd

from src.db import connexion

PERIODES = {"mois": "M", "trimestre": "Q", "annee": "Y"}


def performance_par_periode(niveaux: pd.DataFrame, frequence: str) -> pd.DataFrame:
    """niveaux : colonnes 'fonds' et 'benchmark' (VL et niveau d'indice), indexees par date.

    Rendement d'une periode = dernier niveau de la periode / dernier niveau de la precedente - 1.
    La premiere periode n'a pas de point de depart : elle est ecartee.
    """
    niveaux = niveaux.sort_index()
    fins = niveaux.groupby(niveaux.index.to_period(frequence)).last()
    rendements = (fins / fins.shift(1) - 1).dropna()
    rendements["exces"] = rendements["fonds"] - rendements["benchmark"]
    return rendements


def performance_depuis(points, date_cible):
    """points : [(date, fonds, benchmark)] tries. Rendements depuis la derniere date <= date_cible
    (ou la premiere date disponible). Renvoie (date de depart, fonds, benchmark, exces)."""
    depart = max((p for p in points if p[0] <= date_cible), key=lambda p: p[0], default=points[0])
    fin = points[-1]
    fonds, benchmark = fin[1] / depart[1] - 1, fin[2] / depart[2] - 1
    return depart[0], fonds, benchmark, fonds - benchmark


def main():
    with connexion() as base:
        lignes = base.execute(
            """SELECT f.fonds_id, f.nom, v.date_valeur, v.valeur_liquidative, i.valeur
               FROM vl_fonds v
               JOIN fonds f USING (fonds_id)
               JOIN mandat m USING (fonds_id)
               JOIN indice_benchmark i
                 ON i.benchmark_id = m.benchmark_id AND i.date_valeur = v.date_valeur""").fetchall()
        donnees = pd.DataFrame(lignes, columns=["fonds_id", "nom", "date", "fonds", "benchmark"])
        donnees["date"] = pd.to_datetime(donnees["date"])
        donnees[["fonds", "benchmark"]] = donnees[["fonds", "benchmark"]].astype(float)

        base.execute(
            """CREATE TABLE IF NOT EXISTS performance (
                   fonds_id INTEGER NOT NULL REFERENCES fonds (fonds_id),
                   type_periode TEXT NOT NULL,
                   periode TEXT NOT NULL,
                   rendement_fonds NUMERIC(12,8) NOT NULL,
                   rendement_benchmark NUMERIC(12,8) NOT NULL,
                   exces NUMERIC(12,8) NOT NULL,
                   PRIMARY KEY (fonds_id, type_periode, periode))""")

        annuel = {}
        for (fonds_id, nom), groupe in donnees.groupby(["fonds_id", "nom"]):
            niveaux = groupe.set_index("date")[["fonds", "benchmark"]]
            for type_periode, frequence in PERIODES.items():
                resultat = performance_par_periode(niveaux, frequence)
                base.cursor().executemany(
                    """INSERT INTO performance VALUES (%s, %s, %s, %s, %s, %s)
                       ON CONFLICT (fonds_id, type_periode, periode) DO UPDATE SET
                           rendement_fonds = EXCLUDED.rendement_fonds,
                           rendement_benchmark = EXCLUDED.rendement_benchmark,
                           exces = EXCLUDED.exces""",
                    [(int(fonds_id), type_periode, str(p), float(l.fonds), float(l.benchmark), float(l.exces))
                     for p, l in zip(resultat.index, resultat.itertuples())])
                if type_periode == "annee":
                    annuel[nom] = resultat
                if type_periode == "mois":
                    print(f"{nom} : {(resultat.exces > 0).sum()} mois au-dessus du benchmark sur {len(resultat)}")

        for nom, resultat in annuel.items():
            print(f"\n{nom} (en %)")
            print((resultat * 100).round(2).to_string())


if __name__ == "__main__":
    main()
