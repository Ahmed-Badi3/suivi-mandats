import pytest

from src.rapport import composer


def test_composer():
    # +10 % puis -10 % : 100 -> 110 -> 99
    assert composer([0.10, -0.10]) == pytest.approx(-0.01)
