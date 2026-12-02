import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from logic import (BIPE_LENTO, BIPE_RAPIDO, Stats, beep_interval, quality,
                   tone_level, trend)


def test_quality_limites():
    assert quality(-100) == 0.0
    assert quality(-90) == 0.0
    assert quality(-60) == 0.5
    assert quality(-30) == 1.0
    assert quality(-10) == 1.0


def test_bipe_mais_rapido_com_sinal_forte():
    assert beep_interval(-90) == BIPE_LENTO
    assert abs(beep_interval(-30) - BIPE_RAPIDO) < 1e-9
    assert beep_interval(-40) < beep_interval(-70)


def test_tom_mais_agudo_com_sinal_forte():
    assert tone_level(-95, 4) == 0
    assert tone_level(-30, 4) == 3
    assert tone_level(-50, 4) >= tone_level(-80, 4)
    assert tone_level(-50, 1) == 0


def test_tendencia():
    assert trend(None, -50) == ""
    assert trend(-55, -50) == "subindo (+5 dB)"
    assert trend(-50, -53) == "caindo (-3 dB)"
    assert trend(-50, -50) == "estável"


def test_stats():
    s = Stats()
    assert s.mean is None
    for v in (-50, -60, -40):
        s.add(v)
    assert (s.min, s.max, s.n) == (-60, -40, 3)
    assert s.mean == -50
    s.reset()
    assert s.n == 0
