"""Collecte de la courbe des taux de reference des bons du Tresor (Bank Al-Maghrib).

Lancer depuis la racine du projet : python -m src.collecte.bkam
On demande la courbe aux memes dates que les VL deja chargees.
Les fichiers deja telecharges dans data/brut/bkam ne sont pas redemandes.
"""
import csv
import html
import re
import time
from datetime import date, datetime

import requests

from src.db import RACINE, connexion

SITE = "https://www.bkam.ma"
PAGE = (SITE + "/Marches/Principaux-indicateurs/Marche-obligataire/Marche-des-bons-de-tresor/"
        "Marche-secondaire/Taux-de-reference-des-bons-du-tresor")
DOSSIER = RACINE / "data" / "brut" / "bkam"


def telecharger(session, jour: date):
    chemin = DOSSIER / f"courbe_{jour.isoformat()}.csv"
    if not chemin.exists():
        champs = {"date": jour.strftime("%d/%m/%Y"), "block": "e1d6b9bbf87f86f8ba53e8518e882982"}
        page = session.get(PAGE, params=champs, timeout=60)
        page.raise_for_status()
        lien = re.search(r'href="(/export/blockcsv/[^"]+)"', page.text)
        if not lien:
            raise ValueError("pas de lien CSV pour cette date")
        fichier = session.get(SITE + html.unescape(lien.group(1)), timeout=60)
        fichier.raise_for_status()
        chemin.write_bytes(fichier.content)
        time.sleep(1)  # ne pas surcharger le site
    return chemin


def lire_courbe(texte: str):
    """Renvoie {maturite_en_jours: taux_decimal} a partir du CSV de Bank Al-Maghrib."""
    courbe = {}
    for ligne in csv.reader(texte.splitlines(), delimiter=";"):
        try:
            echeance = datetime.strptime(ligne[0], "%d/%m/%Y").date()
            valeur = datetime.strptime(ligne[3], "%d/%m/%Y").date()
            taux = float(ligne[2].replace("%", "").replace(",", ".").strip()) / 100
        except (ValueError, IndexError):
            continue  # titres, en-tete et ligne Total
        jours = (echeance - valeur).days
        if jours > 0:
            courbe[jours] = round(taux, 6)
    return courbe


def main():
    DOSSIER.mkdir(parents=True, exist_ok=True)
    session = requests.Session()
    session.headers["User-Agent"] = "projet-pedagogique-collecte/0.1"

    with connexion() as base:
        jours = [l[0] for l in base.execute("SELECT DISTINCT date_valeur FROM vl_fonds ORDER BY 1")]

    points, problemes = [], []
    for jour in jours:
        try:
            courbe = lire_courbe(telecharger(session, jour).read_text(encoding="utf-8-sig"))
            if not courbe:
                raise ValueError("courbe vide")
        except Exception as erreur:
            problemes.append(f"{jour} : {erreur}")
            continue
        points += [(jour, maturite, taux) for maturite, taux in courbe.items()]

    with connexion() as base:
        base.cursor().executemany(
            """INSERT INTO courbe_taux (date_courbe, maturite_jours, taux) VALUES (%s, %s, %s)
               ON CONFLICT (date_courbe, maturite_jours) DO UPDATE SET taux = EXCLUDED.taux""",
            points)

    print(f"{len(points)} points charges pour {len({p[0] for p in points})} dates sur {len(jours)}")
    print(f"{len(problemes)} probleme(s)")
    for p in problemes[:20]:
        print("  ", p)


if __name__ == "__main__":
    main()
