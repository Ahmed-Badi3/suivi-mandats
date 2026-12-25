import pytest

from src.calculs.portefeuille import POINTS_CLES, duration_modifiee, key_duration, prix

COURBE = {365: 0.03, 3650: 0.03}  # courbe plate a 3 %


def test_prix_zero_coupon():
    # 100 recus dans 2 ans a 3 % : 100 / 1,03^2 = 94,2596
    assert prix(100, 0.0, 2, COURBE) == pytest.approx(94.2596, abs=1e-4)


def test_prix_au_pair():
    # coupon egal au taux : l'obligation vaut son nominal
    assert prix(100, 0.03, 5, COURBE) == pytest.approx(100)


def test_duration_zero_coupon():
    # zero-coupon : duration modifiee = maturite / (1 + taux) = 2 / 1,03
    assert duration_modifiee(100, 0.0, 2, COURBE) == pytest.approx(1.9417, abs=1e-4)


def test_somme_des_key_durations():
    # bouger tous les points cles revient a une hausse parallele
    somme = sum(key_duration(100, 0.03, 10, COURBE, k) for k in POINTS_CLES)
    assert somme == pytest.approx(duration_modifiee(100, 0.03, 10, COURBE), abs=1e-4)
