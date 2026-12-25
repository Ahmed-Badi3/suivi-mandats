"""Collecte des tableaux hebdomadaires de performance publies par l'ASFIM (donnees publiques).

Lancer depuis la racine du projet : python -m src.collecte.asfim
Les fichiers deja telecharges dans data/brut/asfim ne sont pas redemandes.
"""
import time

import openpyxl
import requests

from src.db import RACINE, connexion

API = "https://asfim.ma/api/fundshare.php"
DOSSIER = RACINE / "data" / "brut" / "asfim"
DATE_DEBUT = "2021-12-31"

# Fonds suivis : 3 obligataires moyen/long terme et 1 monetaire (modifiable)
FONDS = {
    "MA0000040602": "obligataire",  # CDG BONDS DYNAMIQUE
    "MA0000035917": "obligataire",  # CAPITAL TRESOR
    "MA0000042210": "obligataire",  # EMERGENCE RENDEMENT PLUS
    "MA0000040271": "monetaire",    # CAP MONETAIRE PREMIERE
}


def dates_disponibles(session):
    """Dates des tableaux hebdomadaires publies depuis DATE_DEBUT."""
    dates, page = [], 1
    while True:
        reponse = session.get(API, params={"endpoint": "counter", "page": page, "page_size": 100,
                                           "is_hebdo": "true", "ordering": "-date"}, timeout=60)
        reponse.raise_for_status()
        lot = [ligne["date"][:10] for ligne in reponse.json()["results"]]
        dates += [d for d in lot if d >= DATE_DEBUT]
        if not lot or min(lot) < DATE_DEBUT:
            return sorted(set(dates))
        page += 1


def telecharger(session, date):
    chemin = DOSSIER / f"perf_{date}.xlsx"
    if not chemin.exists():
        reponse = session.get(API, params={"endpoint": "performances/export", "date": date}, timeout=120)
        reponse.raise_for_status()
        if not reponse.content.startswith(b"PK"):  # un fichier xlsx est une archive zip
            raise ValueError("la reponse n'est pas un fichier Excel")
        chemin.write_bytes(reponse.content)
        time.sleep(0.5)  # ne pas surcharger le site
    return chemin


def lire_fonds(chemin):
    """Renvoie {code_isin: ligne} pour les fonds suivis. Les colonnes sont reperees par leur nom."""
    classeur = openpyxl.load_workbook(chemin, read_only=True, data_only=True)
    lignes = list(classeur.worksheets[0].iter_rows(values_only=True))
    classeur.close()
    debut = next(i for i, l in enumerate(lignes) if l and str(l[0]).strip().upper() == "CODE ISIN")
    colonnes = [str(c).strip() for c in lignes[debut]]
    fiches = (dict(zip(colonnes, l)) for l in lignes[debut + 1:])
    return {f["CODE ISIN"]: f for f in fiches if f["CODE ISIN"] in FONDS}


def nombre(valeur):
    """'-' ou vide signifie que la valeur n'est pas publiee."""
    return valeur if isinstance(valeur, (int, float)) else None


def main():
    DOSSIER.mkdir(parents=True, exist_ok=True)
    session = requests.Session()
    session.headers["User-Agent"] = "projet-pedagogique-collecte/0.1"

    observations, identites, problemes = [], {}, []
    for date in dates_disponibles(session):
        try:
            fiches = lire_fonds(telecharger(session, date))
        except Exception as erreur:
            problemes.append(f"{date} : {erreur}")
            continue
        for isin in FONDS:
            fiche = fiches.get(isin)
            vl = nombre(fiche.get("VL")) if fiche else None
            if not vl:
                problemes.append(f"{date} : VL absente pour {isin}")
                continue
            identites[isin] = fiche  # dates croissantes : on garde la plus recente
            observations.append((isin, date, vl, nombre(fiche.get("AN"))))

    with connexion() as base:
        for isin, fiche in identites.items():
            base.execute(
                """INSERT INTO fonds (code_isin, nom, societe_gestion, categorie) VALUES (%s, %s, %s, %s)
                   ON CONFLICT (code_isin) DO UPDATE SET nom = EXCLUDED.nom,
                       societe_gestion = EXCLUDED.societe_gestion""",
                (isin, fiche["OPCVM"], fiche["Société de Gestion"], FONDS[isin]))
        ids = dict(base.execute("SELECT code_isin, fonds_id FROM fonds").fetchall())
        base.cursor().executemany(
            """INSERT INTO vl_fonds (fonds_id, date_valeur, valeur_liquidative, actif_net)
               VALUES (%s, %s, %s, %s)
               ON CONFLICT (fonds_id, date_valeur) DO UPDATE SET
                   valeur_liquidative = EXCLUDED.valeur_liquidative, actif_net = EXCLUDED.actif_net""",
            [(ids[isin], date, vl, actif) for isin, date, vl, actif in observations])

    print(f"{len(observations)} valeurs chargees pour {len(identites)} fonds")
    print(f"{len(problemes)} probleme(s)")
    for p in problemes[:20]:
        print("  ", p)
    for isin, fiche in identites.items():
        print(isin, fiche["OPCVM"], "| indice:", fiche["Indice Bentchmark"], "| sensibilite:", fiche["Sensibilité"])


if __name__ == "__main__":
    main()
