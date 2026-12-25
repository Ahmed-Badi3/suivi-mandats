# PNL expliqué

**Idée simple (2 phrases) :** on découpe le gain ou la perte d'un portefeuille en causes. Ce qu'on n'arrive pas à expliquer doit rester petit.

**Formule :** PNL = portage + roll-down + effet taux + effet spread + résiduel

**Exemple chiffré :** 100 millions à 3 % pendant 73 jours : portage 600 000 MAD. Taux +0,10 point avec une duration de 4 : effet taux −400 000 MAD. Total attendu +200 000 MAD.

**Pourquoi le service s'en sert :** pour savoir si le résultat vient du marché ou des choix du gérant.

**Limites / pièges :**
- Effet spread nul ici (bons du Trésor uniquement).
- Aucun coupon versé sur la période.
- Le résiduel vient de l'approximation de l'effet taux (convexité, courbe résumée à trois points).
- Roll-down : un titre qui se rapproche de son échéance change de taux, même si la courbe ne bouge pas.

**Question d'entretien probable :** « Le résiduel est gros, que faites-vous ? » Vérifier les données et les hypothèses avant d'interpréter le reste.
