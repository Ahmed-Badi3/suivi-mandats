# Tracking error et ratio d'information

**Idée simple (2 phrases) :** la tracking error mesure à quel point le fonds s'écarte irrégulièrement de sa référence. Le ratio d'information dit combien d'excès le gérant obtient pour ce risque.

**Formule :**
- TE = écart-type des excès mensuels × √12
- ratio d'information = (moyenne des excès mensuels × 12) / TE

**Exemple chiffré :** excès mensuels +1 %, −1 %, +1 %, −1 % : moyenne 0, écart-type 1,155 %, TE = 4 %.
Excès annuel de 0,5 % avec une TE de 1 % : ratio = 0,5.

**Pourquoi le service s'en sert :** le mandat plafonne la TE (1,5 % obligataire, 0,5 % monétaire) pour limiter les paris du gérant.

**Limites / pièges :**
- Une TE faible ne veut pas dire un bon fonds : on peut sous-performer très régulièrement.
- Le résultat dépend de la période retenue (60 ou 36 mois) et de la fréquence.
- Mesurée contre un benchmark synthétique, elle inclut les défauts de ce benchmark.
- √12 suppose des excès mensuels indépendants d'un mois à l'autre.

**Question d'entretien probable :** « Deux gérants ont le même excès, lequel préférez-vous ? » Celui qui a la TE la plus faible, donc le ratio d'information le plus élevé.
