import pytest

from src.calculs.risque import ratio_information, tracking_error


def test_tracking_error():
    # moyenne 0 ; variance = 4 x 0,01^2 / 3 ; ecart-type 0,011547 ; x racine(12) = 0,04
    assert tracking_error([0.01, -0.01, 0.01, -0.01]) == pytest.approx(0.04)


def test_ratio_information():
    # moyenne 0,01 soit 0,12 par an ; TE = 0,0141421 x racine(12) = 0,0489898
    assert ratio_information([0.02, 0.00]) == pytest.approx(2.449490, abs=1e-5)
