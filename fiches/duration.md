# Duration et key durations

**Idée simple (2 phrases) :** la duration modifiée dit de combien de % le prix baisse quand tous les taux montent de 1 point. Les key durations répartissent cette sensibilité par zone de la courbe.

**Formule :** duration = (prix si −1 pb − prix si +1 pb) / (2 × prix × 0,0001)

**Exemple chiffré :** duration 4,24 sur 99,27 millions MAD : +1 point de taux ≈ −4,2 millions.

**Pourquoi le service s'en sert :** pour vérifier la limite du mandat et savoir où se trouve le risque de taux.

**Limites / pièges :**
- Approximation valable pour de petits mouvements (la convexité est ignorée).
- Deux portefeuilles de même duration peuvent réagir différemment à une pentification.
- Portefeuille simulé ; courbe de rendements utilisée comme une courbe zéro-coupon.

**Question d'entretien probable :** « La courbe se pentifie, qui souffre le plus ? » Le portefeuille dont le risque est sur les longues maturités.
