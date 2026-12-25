from src.collecte.bkam import lire_courbe


def test_lire_courbe():
    texte = '''"Taux de reference"
"Date d'echeance";Transaction;"Taux moyen pondere";"Date de la valeur"
15/02/2027;-;"2,200 %";18/12/2026
Total;0,00;;'''
    # du 18/12/2026 au 15/02/2027 : 13 + 31 + 15 = 59 jours ; 2,200 % = 0,022
    assert lire_courbe(texte) == {59: 0.022}
