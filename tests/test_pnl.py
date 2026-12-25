import pytest

from src.calculs.pnl import effet_taux, portage
from src.calculs.portefeuille import prix


def test_prix_apres_un_an():
    # zero-coupon 2 ans, un an plus tard : 100 / 1,03
    assert prix(100, 0.0, 2, {365: 0.03, 3650: 0.03}, anciennete=1) == pytest.approx(97.0874, abs=1e-4)


def test_portage():
    assert portage(100_000_000, 0.03, 73) == pytest.approx(600_000)


def test_effet_taux():
    # duration 4 repartie, hausse de 0,10 point partout : -4 x 0,001 x 100 M
    assert effet_taux(100_000_000, {2: 1, 5: 2, 10: 1}, {2: 0.001, 5: 0.001, 10: 0.001}) == pytest.approx(-400_000)
