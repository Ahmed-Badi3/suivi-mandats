// Fonction serveur Vercel : transmet la question au modele. La cle HF_TOKEN reste cote serveur.
const donnees = require("../data.json");

const URL_HF = "https://router.huggingface.co/v1/chat/completions";
const MODELE = process.env.HF_MODEL || "openai/gpt-oss-120b:cheapest";
const MAX_PAR_MINUTE = 6; // par visiteur ; protection simple, propre a chaque instance du serveur
const appels = new Map();

// Les courbes sont trop longues pour le modele : on ne garde que les resultats,
// plus le cumul depuis le debut (le dernier point de la courbe, en base 100).
const { curseur, ...portefeuille } = donnees.portefeuille_simule;
const resume = JSON.stringify({
  ...donnees,
  portefeuille_simule: portefeuille,
  fonds: donnees.fonds.map(({ evolution, ...reste }) => {
    const [debut] = evolution[0];
    const [fin, fonds, reference] = evolution[evolution.length - 1];
    const cumul = { du: debut, au: fin, fonds: +(fonds / 100 - 1).toFixed(4), reference: +(reference / 100 - 1).toFixed(4) };
    return { ...reste, rendement_cumule_depuis_le_debut: cumul };
  }),
});

const CONSIGNES = `Tu es l'assistant d'un site pedagogique de suivi de mandats obligataires.
Reponds en francais, simplement, en moins de 150 mots, sans tableau.
Appuie-toi uniquement sur les DONNEES ci-dessous et sur les definitions financieres generales.
Ne recalcule pas les indicateurs. Si l'information n'y est pas, dis que tu ne sais pas.
Ne donne jamais de conseil en investissement.
La reference est synthetique (ce n'est pas le MBI), le mandat est fictif, les encours, factures et le
portefeuille sont simules. Les taux et rendements sont en decimal (0.01 = 1 %).

DONNEES : ${resume}`;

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
