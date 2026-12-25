"""Exporte les resultats de la base vers web/data.json, lu par le site.

Lancer depuis la racine du projet : python -m src.export_web
Par defaut : vrais noms et societes de gestion. --anonyme pour afficher Fonds A, B...
"""
import json
import sys

from src.calculs.performance import performance_depuis
from src.calculs.pnl import DEBUT, FIN, expliquer
from src.calculs.portefeuille import (POINTS_CLES, SCENARIOS, SIMULE_PORTEFEUILLE, duration_modifiee,
                                      key_duration, prix, valeur_portefeuille)
from src.calculs.risque import tracking_error
from src.controles.mandat import FENETRE
from src.db import RACINE, connexion

# Fichiers de web/logos, repris de la page des membres de l'ASFIM
LOGOS = {
    "CDG CAPITAL GESTION": "cdgcapital.png",
    "BMCE CAPITAL GESTION": "bmcecapital.png",
    "VALORIS MANAGEMENT": "valorismanagement.png",
    "WAFA GESTION": "wafagestion.png",
}


def exporter(base, vrais_noms=True):
    q = lambda sql, *p: base.execute(sql, p).fetchall()
    fonds = []
    for rang, (i, nom, societe, categorie) in enumerate(q(
            "SELECT fonds_id, nom, societe_gestion, categorie FROM fonds ORDER BY 1")):
        te, ratio = q("SELECT tracking_error, ratio_information FROM risque WHERE fonds_id = %s", i)[0]
        points = [(d, float(a), float(b)) for d, a, b in q(
            """SELECT date_valeur, fonds_base_100, benchmark_base_100 FROM vue_evolution
               WHERE fonds = %s ORDER BY 1""", nom)]
        fin = points[-1][0]
        periodes = []
        for libelle, cible in (("1 an", fin.replace(year=fin.year - 1)), ("3 ans", fin.replace(year=fin.year - 3)),
                               ("Tout", points[0][0])):
            depart, f_, b_, e_ = performance_depuis(points, cible)
            periodes.append({"nom": libelle, "debut": depart.isoformat(), "fonds": f_, "reference": b_, "exces": e_})
        exces_mois = [float(e) for e, in q(
            """SELECT exces FROM performance WHERE fonds_id = %s AND type_periode = 'mois' ORDER BY periode""", i)]
        te_mandat = float(tracking_error(exces_mois[-FENETRE:]))
        te_max = float(q("SELECT tracking_error_max FROM mandat WHERE fonds_id = %s", i)[0][0])
        fonds.append({
            "nom": nom if vrais_noms else f"Fonds {'ABCDEFGH'[rang]}",
            "societe": societe if vrais_noms else None,
            "logo": LOGOS.get(societe) if vrais_noms else None,
            "categorie": categorie,
            "evolution": [[d.isoformat(), round(a, 2), round(b, 2)] for d, a, b in points],
            "periodes": periodes,
            "controle_te": {"valeur": te_mandat, "limite": te_max, "conforme": te_mandat <= te_max},
            "annees": [{"annee": p, "fonds": float(f), "reference": float(b), "exces": float(e),
                        "objectif_atteint": e >= o} for p, f, b, e, o in q(
                """SELECT p.periode, p.rendement_fonds, p.rendement_benchmark, p.exces, m.objectif_surperformance
                   FROM performance p JOIN mandat m USING (fonds_id)
                   WHERE p.fonds_id = %s AND p.type_periode = 'annee' ORDER BY 1""", i)],
            "tracking_error": float(te),
            "ratio_information": float(ratio),
            "alertes": [{"date": d.isoformat(), "type": t, "observe": v, "limite": l, "statut": s}
                        for d, t, v, l, s in q(
                """SELECT date_alerte, type_limite, valeur_observee, limite, statut FROM alertes
                   WHERE fonds_id = %s ORDER BY 1""", i)],
            "commissions": [{"annee": p, "fixe": float(f), "variable": float(v), "ecart": float(e)}
                            for p, f, v, e in q(
                """SELECT periode, commission_fixe, commission_variable, ecart FROM commissions
                   WHERE fonds_id = %s ORDER BY 1""", i)],
        })

    courbes = {jour: {m: float(t) for m, t in q(
        "SELECT maturite_jours, taux FROM courbe_taux WHERE date_courbe = %s", jour)} for jour in (DEBUT, FIN)}
    courbe = courbes[FIN]
    titres = [(a, prix(n, c, a, courbe), duration_modifiee(n, c, a, courbe), n, c)
              for _, n, c, a in SIMULE_PORTEFEUILLE]
    total = sum(t[1] for t in titres)
    pnl, variations = expliquer(courbes[DEBUT], courbes[FIN], (FIN - DEBUT).days)
    return {
        "date": max(f["evolution"][-1][0] for f in fonds),
        "fonds": fonds,
        "portefeuille_simule": {
            "valeur": total,
            "duration": sum(v * d for _, v, d, _, _ in titres) / total,
            "key_durations": {str(k): sum(v * key_duration(n, c, a, courbe, k) for a, v, _, n, c in titres) / total
                              for k in POINTS_CLES},
            "scenarios": [{"nom": nom, "effet": valeur_portefeuille(courbe, choc) - total}
                          for nom, choc in SCENARIOS.items()],
            # curseur du site : [points de base, valeur du portefeuille recalculee]
            "curseur": [[pb, round(valeur_portefeuille(courbe, pb / 10000))] for pb in range(-200, 201, 10)],
        },
        "pnl": {"debut": DEBUT.isoformat(), "fin": FIN.isoformat(), **pnl,
                "variations_taux": {str(k): v for k, v in variations.items()}},
    }


def main():
    with connexion() as base:
        donnees = exporter(base, "--anonyme" not in sys.argv)
    chemin = RACINE / "web" / "data.json"
    chemin.parent.mkdir(exist_ok=True)
    chemin.write_text(json.dumps(donnees, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{chemin} : {chemin.stat().st_size / 1000:.0f} ko, {len(donnees['fonds'])} fonds")


if __name__ == "__main__":
    main()
