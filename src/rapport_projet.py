"""Rapport explicatif du projet en PDF : concepts, resultats, interpretations.

Lancer depuis la racine du projet, apres tous les modules : python -m src.rapport_projet
Les chiffres viennent de la base ; le PDF est imprime par Chrome (ou Edge).
"""
import shutil
import subprocess
import tempfile
from pathlib import Path

from src.calculs.pnl import DEBUT, FIN, expliquer
from src.calculs.portefeuille import (POINTS_CLES, SCENARIOS, SIMULE_PORTEFEUILLE, duration_modifiee,
                                      key_duration, prix, valeur_portefeuille)
from src.db import RACINE, connexion

BLEU, ORANGE = "#2a78d6", "#eb6834"

STYLE = """
@page { size: A4; margin: 16mm 15mm; }
body { font-family: 'Segoe UI', Arial, sans-serif; font-size: 10.5pt; line-height: 1.5; color: #1a1a19; }
h1 { font-size: 22pt; margin: 0 0 4px; } h2 { font-size: 15pt; border-bottom: 2px solid #2a78d6;
padding-bottom: 3px; margin: 22px 0 10px; break-after: avoid; }
h3 { font-size: 11.5pt; margin: 14px 0 4px; break-after: avoid; }
table { border-collapse: collapse; width: 100%; margin: 8px 0; font-size: 9.5pt; break-inside: avoid; }
th, td { border-bottom: 1px solid #ddd; padding: 4px 6px; text-align: right; }
th:first-child, td:first-child, .texte th, .texte td { text-align: left; }
.formule { font-family: Consolas, monospace; background: #f3f3f1; padding: 7px 10px; margin: 6px 0; }
.lire { border-left: 3px solid #2a78d6; padding: 2px 10px; margin: 8px 0; break-inside: avoid; }
.note { color: #52514e; font-size: 9pt; }
.graphes { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
figure { margin: 0; break-inside: avoid; } figcaption { font-weight: 600; font-size: 9.5pt; }
"""


def nombre(x, decimales=2, signe=False):
    texte = f"{x:{'+' if signe else ''},.{decimales}f}"
    return texte.replace(",", " ").replace(".", ",")


def pct(x, signe=True):
    return nombre(x * 100, 2, signe) + " %"


def table(entetes, lignes, texte=False):
    tete = "".join(f"<th>{e}</th>" for e in entetes)
    corps = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in ligne) + "</tr>" for ligne in lignes)
    classe = ' class="texte"' if texte else ""
    return f"<table{classe}><tr>{tete}</tr>{corps}</table>"


def graphe(titre, points):
    """points : [(date, fonds, reference)] en base 100. Meme echelle verticale pour tous les fonds."""
    largeur, hauteur, gauche, bas, haut = 330, 170, 28, 90, 118
    debut, fin = points[0][0], points[-1][0]

    def x(d):
        return gauche + (d - debut).days / (fin - debut).days * (largeur - gauche - 4)

    def y(v):
        return 8 + (haut - v) / (haut - bas) * (hauteur - 26)

    svg = [f'<svg viewBox="0 0 {largeur} {hauteur}" width="100%" font-size="8" fill="#52514e">']
    for v in (90, 100, 110):
        svg.append(f'<line x1="{gauche}" x2="{largeur}" y1="{y(v)}" y2="{y(v)}" stroke="#e4e4e0"/>'
                   f'<text x="2" y="{y(v) + 3}">{v}</text>')
    for annee in range(debut.year + 1, fin.year + 1):
        jour = debut.replace(year=annee, month=1, day=1)
        svg.append(f'<text x="{x(jour) - 8}" y="{hauteur - 4}">{annee}</text>')
    for colonne, couleur in ((2, ORANGE), (1, BLEU)):
        trace = " ".join(f"{x(p[0]):.1f},{y(p[colonne]):.1f}" for p in points)
        svg.append(f'<polyline points="{trace}" fill="none" stroke="{couleur}" stroke-width="1.6"/>')
    svg.append("</svg>")
    return (f"<figure><figcaption>{titre} : {nombre(points[-1][1], 1)} contre "
            f"{nombre(points[-1][2], 1)}</figcaption>{''.join(svg)}</figure>")


def lire_resultats(base):
    q = lambda sql, *p: base.execute(sql, p).fetchall()
    r = {}
    r["fonds"] = q("""SELECT f.fonds_id, f.nom, f.societe_gestion, f.categorie FROM fonds f ORDER BY 1""")
    r["evolution"] = {}
    for _, nom, _, _ in r["fonds"]:
        r["evolution"][nom] = [(d, float(a), float(b)) for d, a, b in q(
            """SELECT date_valeur, fonds_base_100, benchmark_base_100 FROM vue_evolution
               WHERE fonds = %s ORDER BY 1""", nom)]
    r["annuel"] = {(i, p): float(e) for i, p, e in q(
        "SELECT fonds_id, periode, exces FROM performance WHERE type_periode = 'annee'")}
    r["risque"] = {i: (float(t), float(ri)) for i, t, ri in q(
        "SELECT fonds_id, tracking_error, ratio_information FROM risque")}
    r["alertes_te"] = q("""SELECT fonds, count(*), min(date_alerte), max(date_alerte) FROM vue_alertes
                           WHERE type_limite = 'tracking_error' GROUP BY 1""")
    r["durations"] = q("""SELECT fonds, valeur_observee, limite, statut FROM vue_alertes
                          WHERE type_limite = 'duration' ORDER BY 1""")
    r["commissions"] = q("""SELECT f.nom, sum(c.commission_fixe), sum(c.commission_variable), sum(c.ecart)
                            FROM commissions c JOIN fonds f USING (fonds_id)
                            GROUP BY f.fonds_id, f.nom ORDER BY f.fonds_id""")
    courbes = {}
    for jour in (DEBUT, FIN):
        courbes[jour] = {m: float(t) for m, t in q(
            "SELECT maturite_jours, taux FROM courbe_taux WHERE date_courbe = %s", jour)}
    r["courbes"] = courbes
    return r


def construire_html(r):
    annees = sorted({p for _, p in r["annuel"]})
    cumul, lignes_cumul = {}, []
    for _, nom, _, _ in r["fonds"]:
        _, f, b = r["evolution"][nom][-1]
        cumul[nom] = (f - 100, b - 100)
        lignes_cumul.append([nom, pct((f - 100) / 100), pct((b - 100) / 100), nombre(f - b, 2, True) + " pts"])
    au_dessus = sum(f > b for f, b in cumul.values())

    courbe = r["courbes"][FIN]
    valeurs = [(n, nom_, c, a, prix(nom_, c, a, courbe)) for n, nom_, c, a in SIMULE_PORTEFEUILLE]
    total = sum(v[4] for v in valeurs)
    duration = sum(v * duration_modifiee(n, c, a, courbe) for _, n, c, a, v in valeurs) / total
    kd = {k: sum(v * key_duration(n, c, a, courbe, k) for _, n, c, a, v in valeurs) / total
          for k in POINTS_CLES}
    scenarios = [[nom, nombre(valeur_portefeuille(courbe, choc) - total, 0, True),
                  pct((valeur_portefeuille(courbe, choc) - total) / total)] for nom, choc in SCENARIOS.items()]
    pnl, variations = expliquer(r["courbes"][DEBUT], r["courbes"][FIN], (FIN - DEBUT).days)
    dernier = max(p[0] for pts in r["evolution"].values() for p in pts)

    graphes = "".join(graphe(nom, pts) for nom, pts in r["evolution"].items())
    legende = (f'<p class="note"><span style="color:{BLEU}">&#9632;</span> Fonds &nbsp; '
               f'<span style="color:{ORANGE}">&#9632;</span> Référence synthétique. Base 100 au départ.</p>')

    return f"""<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8"><title>Suivi de mandats</title>
<style>{STYLE}</style></head><body>
<h1>Suivi de mandats de gestion obligataire</h1>
<p>Concepts, résultats et interprétations. Données arrêtées au {dernier:%d/%m/%Y}.</p>
<p class="note">Projet pédagogique. Données publiques (ASFIM, Bank Al-Maghrib) ou simulées.
Référence <b>synthétique</b>, mandat <b>fictif</b>. Ce n'est pas un conseil en investissement.</p>

<h2>1. Le problème posé</h2>
<p>Un investisseur confie de l'argent à des sociétés de gestion. Il veut savoir quatre choses : ont-elles fait
mieux que le marché ? avec quel risque ? ont-elles respecté les règles ? leur facture est-elle juste ?</p>

<h2>2. Les mots de base</h2>
{table(["Mot", "En simple"], [
    ["OPCVM (fonds)", "Une caisse commune : beaucoup d'épargnants, un gérant qui place l'argent."],
    ["VL (valeur liquidative)", "Le prix d'une part du fonds."],
    ["Obligation", "Un prêt : on touche des intérêts (coupons), puis on est remboursé."],
    ["Fonds obligataire", "Prête à moyen et long terme : plus sensible aux taux."],
    ["Fonds monétaire", "Prête à très court terme : peu de risque, gain régulier."],
    ["Benchmark", "La référence à laquelle on compare."],
    ["Point de base", "0,01 point de taux."],
], texte=True)}

<h2>3. Les données et l'organisation</h2>
{table(["Fonds", "Société de gestion", "Catégorie"], [[n, s, c] for _, n, s, c in r["fonds"]])}
<p>VL hebdomadaires publiées par l'ASFIM et courbe des taux de Bank Al-Maghrib, depuis fin 2021. Python collecte
et calcule, PostgreSQL stocke, Power BI affiche. Quelques dates de courbe manquent.</p>

<h2>4. La référence synthétique</h2>
<p>Je n'ai pas trouvé d'historique public de l'indice MBI. La référence est donc construite à partir de la
courbe : taux à 5 ans et duration 4,5 pour l'obligataire, taux à 3 mois pour le monétaire. La duration de 4,5
est une hypothèse.</p>
<div class="formule">rendement de la semaine = taux × jours / 365 &minus; duration × variation du taux</div>
<p>Exemple : taux 3 %, duration 4, hausse à 3,10 % : +0,058 % de portage, &minus;0,400 % d'effet taux, soit
&minus;0,342 %. Les semaines sont ensuite enchaînées (composition).</p>

<h2>5. Performance contre la référence</h2>
<div class="formule">rendement = VL fin / VL début &minus; 1 &nbsp;&nbsp;|&nbsp;&nbsp; excès = fonds &minus; référence</div>
<p>On compose au lieu d'additionner : +10 % puis &minus;10 % donne 100 → 110 → 99, soit &minus;1 %.</p>
<h3>Sur toute la période</h3>
{table(["Fonds", "Fonds", "Référence", "Écart"], lignes_cumul)}
<div class="graphes">{graphes}</div>{legende}
<h3>Excès par année (en points)</h3>
{table(["Fonds"] + annees, [[n] + [nombre(r["annuel"][(i, a)] * 100, 2, True) for a in annees]
                           for i, n, _, _ in r["fonds"]])}
<p class="note">La dernière année est incomplète.</p>
<div class="lire"><b>Interprétation.</b> {au_dessus} fonds sur {len(cumul)} terminent au-dessus de leur
référence. Les trois fonds obligataires sont nettement en retrait la dernière année. Quand plusieurs gérants
décrochent ensemble, il faut d'abord interroger la référence : la nôtre ne suit que le taux à 5 ans. C'est une
hypothèse à tester, pas une conclusion sur les gérants.</div>

<h2>6. Risque relatif</h2>
<p><b>Tracking error</b> : à quel point le fonds s'écarte irrégulièrement de sa référence.
<b>Ratio d'information</b> : le gain obtenu pour ce risque.</p>
<div class="formule">TE = écart-type des excès mensuels × √12 &nbsp;&nbsp;|&nbsp;&nbsp; ratio = excès annualisé / TE</div>
{table(["Fonds", "Tracking error (60 mois)", "Ratio d'information"],
       [[n, pct(r["risque"][i][0], False), nombre(r["risque"][i][1], 2, True)] for i, n, _, _ in r["fonds"]])}
<div class="lire"><b>Interprétation.</b> Un ratio positif signifie que les écarts à la référence ont rapporté,
un ratio négatif qu'ils ont coûté. Une tracking error faible ne prouve pas qu'un fonds est bon : elle dit
seulement qu'il suit sa référence de près.</div>

<h2>7. Contrôle du mandat</h2>
<p>Limites fictives : tracking error 1,50 % (obligataire) et 0,50 % (monétaire), duration 3 à 6 ans et 0 à 1 an.
La tracking error est contrôlée chaque fin de mois sur les 36 mois précédents.</p>
{table(["Fonds", "Mois en dépassement", "Du", "Au"],
       [[n, c, f"{d:%m/%Y}", f"{f:%m/%Y}"] for n, c, d, f in r["alertes_te"]])
 if r["alertes_te"] else "<p>Aucun dépassement de tracking error.</p>"}
{table(["Fonds", "Fourchette publiée", "Autorisé", "Statut"], [list(x) for x in r["durations"]])}
<div class="lire"><b>Interprétation.</b> Un dépassement peut disparaître sans que le gérant change : un mois
très agité finit par sortir de la fenêtre de 36 mois. « À vérifier » signifie que la fourchette publiée déborde
de la limite : on ne peut pas conclure, on demande le chiffre exact. La concentration par émetteur n'est pas
contrôlée, faute de composition des fonds.</div>

<h2>8. Commissions</h2>
<div class="formule">fixe = 0,20 % × actif moyen &nbsp;&nbsp;|&nbsp;&nbsp; variable = 15 % × max(0, excès) × actif moyen</div>
<p>Pas de prime si le fonds est en perte. Encours simulé de 100 millions MAD par fonds.</p>
{table(["Fonds (cumul, MAD)", "Fixe", "Variable", "Écart de facture simulée"],
       [[n, nombre(float(f), 0), nombre(float(v), 0), nombre(float(e), 0)] for n, f, v, e in r["commissions"]])}
<div class="lire"><b>Interprétation.</b> Les écarts viennent d'erreurs placées volontairement dans les factures
simulées (taux de 0,25 % au lieu de 0,20 % ; prime facturée malgré une sous-performance). Ils montrent que le
contrôle les détecte ; ce ne sont pas des erreurs réelles.</div>

<h2>9. Portefeuille simulé et duration</h2>
<p><b>Duration modifiée</b> : la baisse du prix, en %, pour une hausse des taux de 1 point. Un titre long est
plus sensible, car on reste bloqué plus longtemps à l'ancien taux.</p>
{table(["Titre simulé", "Nominal", "Coupon", "Valeur", "Duration"],
       [[f"{a} ans", nombre(n, 0), pct(c, False), nombre(v, 0), nombre(duration_modifiee(n, c, a, courbe))]
        for _, n, c, a, v in valeurs])}
<p>Valeur totale : <b>{nombre(total, 0)} MAD</b>, duration <b>{nombre(duration)}</b>. Les <b>key durations</b>
disent où se trouve le risque : {", ".join(f"{k} ans : {nombre(v)}" for k, v in kd.items())}.</p>
{table(["Scénario", "Effet en MAD", "Effet en %"], scenarios)}
<div class="lire"><b>Interprétation.</b> La plus grosse part du risque est à 5 ans. Le titre à 10 ans pèse plus
dans le risque que dans le montant. La perte réelle d'une hausse de 1 point est un peu plus faible que ce que
prévoit la duration : c'est la convexité.</div>

<h2>10. PNL expliqué</h2>
<p>Du {DEBUT:%d/%m/%Y} au {FIN:%d/%m/%Y}, variation des taux :
{", ".join(f"{k} ans {nombre(v * 10000, 0, True)} pb" for k, v in variations.items())}.</p>
{table(["Cause", "En simple", "MAD"], [
    ["Portage", "Intérêts gagnés avec le temps", nombre(pnl["portage"], 0, True)],
    ["Roll-down", "Le titre se rapproche de son échéance", nombre(pnl["roll_down"], 0, True)],
    ["Effet taux", "Les prix bougent avec les taux", nombre(pnl["effet_taux"], 0, True)],
    ["Résiduel", "Non expliqué par la formule simplifiée", nombre(pnl["residuel"], 0, True)],
    ["<b>Total</b>", "", "<b>" + nombre(pnl["pnl"], 0, True) + "</b>"],
])}
<div class="lire"><b>Interprétation.</b> Les intérêts faisaient gagner de l'argent, mais la hausse des taux en a
fait perdre davantage. Le résiduel n'est pas négligeable : l'effet taux est calculé sur trois points de courbe
seulement et ignore la convexité. L'effet spread est nul (bons du Trésor uniquement).</div>

<h2>11. Limites du projet</h2>
<ul><li>La référence n'est pas le MBI et ne contient que des bons du Trésor.</li>
<li>Le mandat, les encours, les factures et le portefeuille sont inventés.</li>
<li>La duration réelle des fonds et leur composition ne sont pas connues.</li>
<li>La courbe de Bank Al-Maghrib est utilisée comme une courbe zéro-coupon.</li></ul>

<h2>12. Questions d'entretien</h2>
{table(["Question", "Réponse courte"], [
    ["Le fonds perd 2 %, la référence 3 %. Bon travail ?", "Oui en relatif (+1 point), non en absolu."],
    ["Pourquoi le prix baisse quand les taux montent ?", "Les nouveaux titres paient plus, l'ancien vaut moins."],
    ["Qu'est-ce que la tracking error ?", "La variabilité des écarts à la référence, annualisée."],
    ["Pourquoi un benchmark synthétique ?", "Pas d'historique public du MBI trouvé ; limite assumée."],
    ["Une facture diffère de votre calcul ?", "Vérifier actif, taux et période, puis demander le détail."],
], texte=True)}
</body></html>"""


def navigateur():
    candidats = [r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                 r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe", shutil.which("chromium")]
    return next(c for c in candidats if c and Path(c).exists())


def main():
    with connexion() as base:
        html = construire_html(lire_resultats(base))
    sortie = RACINE / "docs" / "rapport_projet.pdf"
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as dossier:
        page = Path(dossier) / "rapport.html"
        page.write_text(html, encoding="utf-8")
        subprocess.run([navigateur(), "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                        f"--user-data-dir={Path(dossier) / 'profil'}", f"--print-to-pdf={sortie}",
                        page.as_uri()], check=True, capture_output=True, timeout=180)
    print(f"{sortie} : {sortie.stat().st_size / 1000:.0f} ko")


if __name__ == "__main__":
    main()
