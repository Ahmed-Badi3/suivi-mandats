// Fonction serveur Vercel : transmet la question au modele. La cle HF_TOKEN reste cote serveur.
const donnees = require("../data.json");

const URL_HF = "https://router.huggingface.co/v1/chat/completions";
const MODELE = process.env.HF_MODEL || "openai/gpt-oss-120b:cheapest";
const MAX_PAR_MINUTE = 6; // par visiteur ; protection simple, propre a chaque instance du serveur
const appels = new Map();

// Le modele lit mal les donnees brutes : on lui donne des phrases, avec les chiffres deja mis en forme.
const pct = (x) => (x > 0 ? "+" : "") + (x * 100).toFixed(2).replace(".", ",") + " %";
const mad = (x) => Math.round(x).toLocaleString("fr-FR") + " MAD";
const jour = (d) => d.split("-").reverse().join("/");

function decrireFonds(f) {
  const te = f.alertes.filter((a) => a.type === "tracking_error");
  const duree = f.alertes.find((a) => a.type === "duration");
  const erreurs = f.commissions.filter((c) => Math.abs(c.ecart) > 100);
  return [
    `## ${f.nom} (${f.categorie}${f.societe ? ", gere par " + f.societe : ""})`,
    ...f.periodes.map((x) => `${x.nom === "Tout" ? "Toute la periode" : "Sur " + x.nom} (du ${jour(x.debut)} au ${jour(donnees.date)}) : fonds ${pct(x.fonds)}, reference ${pct(x.reference)}, ecart ${pct(x.exces).replace(" %", " points")}.`),
    ...f.annees.map((a) => `${a.annee} : fonds ${pct(a.fonds)}, reference ${pct(a.reference)}, exces ${pct(a.exces)}, objectif ${a.objectif_atteint ? "atteint" : "non atteint"}.`),
    `Tracking error sur 60 mois : ${pct(f.tracking_error).slice(1)} (information generale, aucune limite ne s'y applique). Ratio d'information : ${f.ratio_information.toFixed(2).replace(".", ",")}.`,
    te.length
      ? `Controle du mandat, calcul separe sur 36 mois glissants, maximum ${te[0].limite.replace(".", ",")} : ${te.length} mois en depassement, du ${jour(te[0].date)} au ${jour(te[te.length - 1].date)}. ${te.some((a) => a.statut === "en_cours") ? "Depassement EN COURS." : "Aucun depassement en cours aujourd'hui."}`
      : "Controle du mandat, calcul separe de la tracking error sur 36 mois glissants : aucun depassement.",
    `Valeur actuelle pour ce controle (36 derniers mois) : ${pct(f.controle_te.valeur).slice(1)}, maximum ${pct(f.controle_te.limite).slice(1)}, ${f.controle_te.conforme ? "conforme" : "depassement"}.`,
    duree
      ? `Duration : fourchette publiee de ${duree.observe.match(/[\d,]+/g).join(" a ")} ans, limite de ${duree.limite} ans. Statut "a verifier" : la fourchette deborde de la limite, on ne peut pas conclure.`
      : "Duration : conforme.",
    `Commissions simulees par annee (fixe / variable) : ${f.commissions.map((c) => `${c.annee} ${mad(c.fixe)} / ${mad(c.variable)}`).join(" ; ")}.`,
    ...erreurs.map((c) => `Facture simulee ${c.annee} : ${mad(c.ecart)} de trop (facture inventee, erreur placee par l'auteur du projet : la societe de gestion n'a rien fait de tel).`),
  ].join("\n");
}

const p = donnees.portefeuille_simule;
const valeurSi = (pb) => mad(p.curseur.find((c) => c[0] === pb)[1] - p.valeur);
const resume = `${donnees.fonds.map(decrireFonds).join("\n\n")}

## Portefeuille simule de bons du Tresor (distinct des fonds)
Valeur ${mad(p.valeur)}, duration ${p.duration.toFixed(2).replace(".", ",")}.
Si tous les taux montent de 1 point : ${valeurSi(100)}. S'ils baissent de 1 point : +${valeurSi(-100)}.
Resultat du ${jour(donnees.pnl.debut)} au ${jour(donnees.pnl.fin)} : ${mad(donnees.pnl.pnl)} = portage ${mad(donnees.pnl.portage)}, roll-down ${mad(donnees.pnl.roll_down)}, effet taux ${mad(donnees.pnl.effet_taux)}, residuel ${mad(donnees.pnl.residuel)}.`;

const CONSIGNES = `Tu es l'assistant d'un site pedagogique de suivi de mandats obligataires.
Reponds en francais correct, simplement, en moins de 150 mots, sans tableau ni titre.
Appuie-toi uniquement sur les DONNEES ci-dessous et sur les definitions financieres generales.
Recopie les chiffres exactement comme ils sont ecrits. N'en calcule pas et n'en invente pas.
Si l'information n'y est pas, dis que tu ne sais pas.
Ne donne jamais de conseil en investissement et ne classe pas les fonds pour aider a choisir : si on te le
demande, refuse en une phrase et propose d'expliquer un indicateur.

Definitions :
- Exces = rendement du fonds moins celui de la reference. Negatif = sous-performance.
- Tracking error = ecart-type annualise des exces. Elle ne dit pas si le fonds fait mieux ou moins bien.
- Ratio d'information = exces annualise / tracking error. Negatif = les ecarts a la reference ont coute.
- La tracking error sur 60 mois ne se compare PAS a la limite du mandat, qui porte sur 36 mois glissants.

La reference est synthetique : construite avec la courbe des taux de Bank Al-Maghrib (taux 5 ans et duration
4,5 pour l'obligataire, taux 3 mois pour le monetaire), faute d'historique public trouve pour l'indice MBI.
Le mandat est fictif ; les encours, factures et le portefeuille sont simules.
Les societes de gestion sont reelles : ne porte aucun jugement sur elles et rappelle, si tu parles de factures ou
de limites, qu'elles sont inventees pour l'exercice.

DONNEES
${resume}`;

function tropDAppels(qui) {
  const maintenant = Date.now();
  const recents = (appels.get(qui) || []).filter((t) => maintenant - t < 60000);
  recents.push(maintenant);
  appels.set(qui, recents);
  return recents.length > MAX_PAR_MINUTE;
}

module.exports = async function (req, res) {
  if (req.method !== "POST") return res.status(405).json({ erreur: "methode non autorisee" });
  if (!process.env.HF_TOKEN) return res.status(500).json({ erreur: "cle non configuree sur le serveur" });
  if (tropDAppels(req.headers["x-forwarded-for"] || "local"))
    return res.status(429).json({ erreur: "trop de questions, attendez une minute" });

  const { question, historique } = req.body || {};
  if (typeof question !== "string" || !question.trim() || question.length > 500)
    return res.status(400).json({ erreur: "question vide ou trop longue" });

  // On ne garde que les derniers echanges, tronques, et jamais de message "system" venu du visiteur.
  const passe = (Array.isArray(historique) ? historique : [])
    .filter((m) => m && ["user", "assistant"].includes(m.role) && typeof m.content === "string")
    .slice(-4)
    .map((m) => ({ role: m.role, content: m.content.slice(0, 1500) }));

  try {
    const reponse = await fetch(URL_HF, {
      method: "POST",
      headers: { Authorization: `Bearer ${process.env.HF_TOKEN}`, "Content-Type": "application/json" },
      body: JSON.stringify({
        model: MODELE,
        max_tokens: 1200,
        temperature: 0.2,
        stream: true,
        messages: [{ role: "system", content: CONSIGNES }, ...passe, { role: "user", content: question }],
      }),
    });
    if (!reponse.ok) {
      console.error("Hugging Face", reponse.status, await reponse.text());
      return res.status(502).json({ erreur: "le modele ne repond pas" });
    }
    // Le modele envoie des lignes "data: {...}" ; on ne transmet au visiteur que le texte.
    const decodeur = new TextDecoder();
    let tampon = "";
    let commence = false;
    for await (const morceau of reponse.body) {
      tampon += decodeur.decode(morceau, { stream: true });
      const lignes = tampon.split("\n");
      tampon = lignes.pop(); // derniere ligne peut-etre incomplete
      for (const ligne of lignes) {
        if (!ligne.startsWith("data:") || ligne.includes("[DONE]")) continue;
        const texte = JSON.parse(ligne.slice(5)).choices?.[0]?.delta?.content;
        if (!texte) continue;
        if (!commence) {
          res.writeHead(200, { "Content-Type": "text/plain; charset=utf-8", "Cache-Control": "no-store" });
          commence = true;
        }
        res.write(texte);
      }
    }
    if (!commence) return res.status(502).json({ erreur: "reponse vide du modele" });
    return res.end();
  } catch (erreur) {
    console.error(erreur);
    if (res.headersSent) return res.end("\n[reponse interrompue]");
    return res.status(502).json({ erreur: "le modele est injoignable" });
  }
};
