import pytest

from src.calculs.commissions import commission_fixe, commission_variable


def test_commission_fixe():
    # 0,20 % de 100 millions sur une annee de 365 jours
    assert commission_fixe(0.002, 100_000_000, 365) == pytest.approx(200_000)


def test_commission_variable():
    # 15 % de 1 point d'exces sur 100 millions
    assert commission_variable(0.15, 100_000_000, 0.04, 0.01) == pytest.approx(150_000)


def test_pas_de_prime():
    assert commission_variable(0.15, 100_000_000, 0.04, -0.01) == 0  # sous la reference
    assert commission_variable(0.15, 100_000_000, -0.02, 0.01) == 0  # fonds en perte
