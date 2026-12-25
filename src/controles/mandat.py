"""Module 3 : controle des limites du mandat. Remplit la table alertes.

Lancer depuis la racine du projet, apres performance.py : python -m src.controles.mandat
La table est reconstruite a chaque execution.
La concentration par emetteur n'est pas controlee : la composition des fonds n'est pas disponible.
"""
import re

from src.calculs.risque import tracking_error
from src.collecte.asfim import DOSSIER, lire_fonds
from src.db import connexion

FENETRE = 36  # mois


def depassements_te(exces_mensuels, limite, fenetre=FENETRE):
    """[(indice du mois, tracking error)] pour les mois ou la TE glissante depasse la limite."""
    resultat = []
    for fin in range(fenetre, len(exces_mensuels) + 1):
        te = float(tracking_error(exces_mensuels[fin - fenetre:fin]))
        if te > limite:
            resultat.append((fin - 1, te))
    return resultat


def lire_fourchette(texte):
    """'[3  7[' -> (3.0, 7.0) ; '<0,5' -> (0.0, 0.5)."""
    nombres = [float(n.replace(",", ".")) for n in re.findall(r"\d+(?:,\d+)?", str(texte))]
    if len(nombres) == 2:
        return nombres[0], nombres[1]
    if len(nombres) == 1 and "<" in str(texte):
        return 0.0, nombres[0]
    return None


def controle_fourchette(fourchette, mini, maxi):
    """'conforme', 'depassement' (entierement hors limites) ou 'a_verifier' (deborde en partie)."""
    bas, haut = fourchette
    if bas >= mini and haut <= maxi:
        return "conforme"
    if haut < mini or bas > maxi:
        return "depassement"
    return "a_verifier"


def main():
    dernier = max(DOSSIER.glob("perf_*.xlsx"))
    date_fichier = dernier.stem.removeprefix("perf_")
    fiches = lire_fonds(dernier)

    with connexion() as base:
        base.execute(
            """CREATE TABLE IF NOT EXISTS alertes (
                   alerte_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
                   fonds_id INTEGER NOT NULL REFERENCES fonds (fonds_id),
                   date_alerte DATE NOT NULL,
                   type_limite TEXT NOT NULL,
                   valeur_observee TEXT NOT NULL,
                   limite TEXT NOT NULL,
                   statut TEXT NOT NULL)""")
        base.execute("DELETE FROM alertes")
        ajout = """INSERT INTO alertes (fonds_id, date_alerte, type_limite, valeur_observee, limite, statut)
                   VALUES (%s, %s, %s, %s, %s, %s)"""

        fonds = base.execute(
            """SELECT f.fonds_id, f.code_isin, f.nom, m.tracking_error_max, m.duration_min, m.duration_max
               FROM fonds f JOIN mandat m USING (fonds_id) ORDER BY f.fonds_id""").fetchall()
        for fonds_id, isin, nom, te_max, d_min, d_max in fonds:
            lignes = base.execute(
                """SELECT p.exces, (SELECT max(date_valeur) FROM vl_fonds v
                                    WHERE v.fonds_id = p.fonds_id
                                      AND to_char(v.date_valeur, 'YYYY-MM') = p.periode)
                   FROM performance p WHERE p.fonds_id = %s AND p.type_periode = 'mois'
                   ORDER BY p.periode""", (fonds_id,)).fetchall()
            alertes = depassements_te([float(l[0]) for l in lignes], float(te_max))
            for i, te in alertes:
                statut = "en_cours" if i == len(lignes) - 1 else "historique"
                base.execute(ajout, (fonds_id, lignes[i][1], "tracking_error",
                                     f"{te:.2%}", f"{float(te_max):.2%}", statut))
            print(f"{nom} : {len(alertes)} mois en depassement de tracking error "
                  f"sur {len(lignes) - FENETRE + 1} controles")
            if alertes:
                print(f"    du {lignes[alertes[0][0]][1]} au {lignes[alertes[-1][0]][1]}, "
                      f"maximum {max(te for _, te in alertes):.2%}")

            texte = fiches[isin]["Sensibilité"]
            fourchette = lire_fourchette(texte)
            statut = controle_fourchette(fourchette, float(d_min), float(d_max)) if fourchette else "a_verifier"
            if statut != "conforme":
                base.execute(ajout, (fonds_id, date_fichier, "duration", str(texte),
                                     f"{float(d_min):g} a {float(d_max):g}", statut))
            print(f"    duration publiee {texte} : {statut}")


if __name__ == "__main__":
    main()
