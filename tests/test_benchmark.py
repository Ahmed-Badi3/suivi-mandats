from datetime import date

import pytest

from src.calculs.benchmark import construire_indice, rendement_semaine, taux_interpole


def test_hausse_des_taux():
    # portage : 0,03 x 7 / 365 = 0,000575 ; effet taux : -4 x 0,001 = -0,004
    assert rendement_semaine(0.03, 0.031, 4, 7) == pytest.approx(-0.003425, abs=1e-6)


def test_baisse_des_taux():
    # meme portage, effet taux positif : +0,004
    assert rendement_semaine(0.03, 0.029, 4, 7) == pytest.approx(0.004575, abs=1e-6)


def test_taux_interpole():
    # a mi-chemin entre 2 % (100 jours) et 3 % (300 jours)
    assert taux_interpole({100: 0.02, 300: 0.03}, 200) == pytest.approx(0.025)


def test_indice_compose():
    # taux stable a 3,65 %, 100 jours par periode : +1 % puis +1 %, soit 102,01 et non 102
    courbes = {date(2026, 1, 1): {91: 0.0365}, date(2026, 4, 11): {91: 0.0365},
               date(2026, 7, 20): {91: 0.0365}}
    assert construire_indice(courbes, 91, 0)[-1][1] == pytest.approx(102.01)
