import pandas as pd
import pytest

from src.calculs.performance import performance_par_periode


def test_performance_mensuelle():
    dates = pd.to_datetime(["2025-12-26", "2026-01-16", "2026-01-30", "2026-02-27"])
    niveaux = pd.DataFrame({"fonds": [100, 105, 110, 99], "benchmark": [100, 101, 102, 102]}, index=dates)
    r = performance_par_periode(niveaux, "M")
    # janvier : fonds 110/100 = +10 %, benchmark +2 %, exces +8 points
    # fevrier : fonds 99/110 = -10 %, benchmark 0 %, exces -10 points
    assert r["fonds"].tolist() == pytest.approx([0.10, -0.10])
    assert r["exces"].tolist() == pytest.approx([0.08, -0.10])


def test_annee_composee():
    # +10 % puis -10 % : 100 -> 110 -> 99, soit -1 % sur l'annee et non 0 %
    dates = pd.to_datetime(["2025-12-26", "2026-06-26", "2026-12-18"])
    niveaux = pd.DataFrame({"fonds": [100, 110, 99], "benchmark": [100, 100, 100]}, index=dates)
    assert performance_par_periode(niveaux, "Y")["fonds"].tolist() == pytest.approx([-0.01])
