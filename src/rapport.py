"""Module 7 : rapport mensuel en Markdown, a partir des indicateurs deja calcules.

Lancer depuis la racine du projet, apres les modules 1 a 4 : python -m src.rapport
"""
import math

from src.calculs.risque import tracking_error
from src.db import RACINE, connexion


def composer(rendements):
    """Rendement cumule : produit des (1 + r) - 1."""
    return math.prod(1 + r for r in rendements) - 1


def pct(x):
    return f"{x * 100:+.2f} %".replace(".", ",")


def mad(x):
    return f"{x:,.0f}".replace(",", " ")


def tableau(entetes, lignes):
    haut = ["| " + " | ".join(entetes) + " |", "|" + "---|" * len(entetes)]
    return "\n".join(haut + ["| " + " | ".join(l) + " |" for l in lignes])


def main():
    with connexion() as base:
        jour = base.execute("SELECT max(date_valeur) FROM vl_fonds").fetchone()[0]
        mois, annee = f"{jour:%Y-%m}", f"{jour:%Y}"
        perf, risque, commissions, sous_reference = [], [], [], []
        fonds = base.execute(
            """SELECT f.fonds_id, f.nom, m.tracking_error_max FROM fonds f
               JOIN mandat m USING (fonds_id) ORDER BY f.fonds_id""").fetchall()
        for fonds_id, nom, te_max in fonds:
            lignes = [(p, float(a), float(b), float(e)) for p, a, b, e in base.execute(
                """SELECT periode, rendement_fonds, rendement_benchmark, exces FROM performance
                   WHERE fonds_id = %s AND type_periode = 'mois' AND periode <= %s ORDER BY periode""",
                (fonds_id, mois))]
            courant = lignes[-1]
            depuis_janvier = [l for l in lignes if l[0].startswith(annee)]
            f_an = composer([l[1] for l in depuis_janvier])
            b_an = composer([l[2] for l in depuis_janvier])
            if f_an < b_an:
                sous_reference.append(nom)
            perf.append([nom, pct(courant[1]), pct(courant[3]), pct(f_an), pct(b_an), pct(f_an - b_an)])
            te = float(tracking_error([l[3] for l in lignes[-36:]]))
            risque.append([nom, pct(te)[1:], pct(float(te_max))[1:],
                           "dépassement" if te > float(te_max) else "conforme"])
            c = base.execute(
                """SELECT commission_fixe, commission_variable, simule_facture, ecart, statut
                   FROM commissions WHERE fonds_id = %s AND periode = %s""", (fonds_id, annee)).fetchone()
            commissions.append([nom, mad(c[0]), mad(c[1]), mad(c[2]), mad(c[3]), c[4]])
        alertes = [[n, f"{d:%d/%m/%Y}", t, v, l, s] for n, d, t, v, l, s in base.execute(
            """SELECT fonds, date_alerte, type_limite, valeur_observee, limite, statut FROM vue_alertes
               WHERE statut <> 'historique' ORDER BY fonds""")]

    resume = (f"- {len(sous_reference)} fonds sur {len(fonds)} sous leur référence depuis le 1er janvier"
              + (f" : {', '.join(sous_reference)}." if sous_reference else ".")
              + f"\n- {sum(r[3] == 'dépassement' for r in risque)} dépassement(s) de tracking error."
              + f"\n- {len(alertes)} point(s) d'alerte ouvert(s) ou à vérifier."
              + f"\n- {sum(c[5] == 'ecart' for c in commissions)} facture(s) simulée(s) en écart.")

    texte = f"""# Suivi des mandats au {jour:%d/%m/%Y}

> Projet pédagogique. VL publiques (ASFIM). **Référence synthétique**, **mandat fictif**,
> encours et factures **simulés**. Ce n'est pas un conseil en investissement.

## À retenir
{resume}

## Performance
Le mois en cours est arrêté au {jour:%d/%m/%Y}.

{tableau(["Fonds", "Mois", "Excès du mois", "Depuis janvier", "Référence", "Excès depuis janvier"], perf)}

## Risque relatif (36 derniers mois)
{tableau(["Fonds", "Tracking error", "Limite", "Statut"], risque)}

## Alertes ouvertes ou à vérifier
{tableau(["Fonds", "Date", "Limite contrôlée", "Observé", "Autorisé", "Statut"], alertes) if alertes else "Aucune."}

## Commissions {annee} au {jour:%d/%m/%Y} (MAD, encours simulé)
{tableau(["Fonds", "Fixe", "Variable", "Facture simulée", "Écart", "Statut"], commissions)}

## Limites de ce suivi
- La duration des fonds n'est publiée qu'en fourchette.
- La concentration par émetteur n'est pas contrôlée.
- La référence ne contient que des bons du Trésor.
"""
    chemin = RACINE / "docs" / f"rapport_{mois}.md"
    chemin.write_text(texte, encoding="utf-8")
    print(texte)


if __name__ == "__main__":
    main()
