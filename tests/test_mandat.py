import pytest

from src.controles.mandat import controle_fourchette, depassements_te, lire_fourchette


def test_depassements_te():
    # fenetre de 2 mois : (0, 0) -> TE 0 ; (0, 2 %) -> ecart-type 0,014142 x racine(12) = 0,04899
    resultat = depassements_te([0.0, 0.0, 0.02], limite=0.015, fenetre=2)
    assert [i for i, _ in resultat] == [2]
    assert resultat[0][1] == pytest.approx(0.04899, abs=1e-5)


def test_fourchettes():
    assert lire_fourchette("[3  7[") == (3.0, 7.0)
    assert lire_fourchette("<0,5") == (0.0, 0.5)
    assert controle_fourchette((0.1, 0.5), 0, 1) == "conforme"
    assert controle_fourchette((3, 7), 3, 6) == "a_verifier"
    assert controle_fourchette((7, 10), 3, 6) == "depassement"
