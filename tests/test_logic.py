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


# ---------------------------------------------------------------- diagrama
import math  # noqa: E402

from logic import Diagram, heading_from_quaternion, rssi_to_radius  # noqa: E402


def _quat_yaw(graus):
    """Quatérnio de rotação em torno do eixo Z (vertical) do mundo."""
    t = math.radians(graus) / 2
    return 0.0, 0.0, math.sin(t), math.cos(t)


def _ang_close(a, b, tol=0.5):
    return abs((a - b + 180) % 360 - 180) < tol


def test_heading_celular_deitado():
    # Rotação positiva em Z (anti-horário visto de cima) diminui o azimute.
    assert _ang_close(heading_from_quaternion(*_quat_yaw(0)), 0)
    assert _ang_close(heading_from_quaternion(*_quat_yaw(-90)), 90)
    assert _ang_close(heading_from_quaternion(*_quat_yaw(90)), 270)
    assert _ang_close(heading_from_quaternion(*_quat_yaw(180)), 180)


def test_heading_sem_w():
    x, y, z, w = _quat_yaw(-45)
    assert _ang_close(heading_from_quaternion(x, y, z), 45)


def test_heading_celular_em_pe():
    # Em pé: gira 90° em torno de X (topo para cima, câmera para o "norte").
    t = math.radians(90) / 2
    x, y, z, w = math.sin(t), 0.0, 0.0, math.cos(t)
    assert _ang_close(heading_from_quaternion(x, y, z, w), 0, tol=1)
    # Em pé e depois girado 90° no plano horizontal.
    a = math.radians(-90) / 2
    qz = (0.0, 0.0, math.sin(a), math.cos(a))
    # composição q = qz * qx
    x2 = qz[3] * x + qz[0] * w + qz[1] * z - qz[2] * y
    y2 = qz[3] * y - qz[0] * z + qz[1] * w + qz[2] * x
    z2 = qz[3] * z + qz[0] * y - qz[1] * x + qz[2] * w
    w2 = qz[3] * w - qz[0] * x - qz[1] * y - qz[2] * z
    assert _ang_close(heading_from_quaternion(x2, y2, z2, w2), 90, tol=1)


def test_raio():
    assert rssi_to_radius(-90) == 0
    assert rssi_to_radius(-30) == 1
    assert rssi_to_radius(-60) == 0.5


def test_diagrama_fatias_e_media():
    d = Diagram(step=5)
    d.add(0, -50)
    d.add(359, -52)     # cai na mesma fatia do 0°
    d.add(2.6, -40)     # já é a fatia de 5°
    d.add(90, -70)
    pts = {a: (m, n) for a, m, n in d.points()}
    assert pts[0] == (-51, 2)
    assert pts[5] == (-40, 1)
    assert pts[90] == (-70, 1)
    assert d.total == 4
    assert d.max_point()[0] == 5
    assert abs(d.coverage() - 3 / 72) < 1e-9
    csv = d.to_csv().splitlines()
    assert csv[0].startswith("angulo_graus")
    assert csv[1] == "0,-51.00,-11.00,2"
    d.clear()
    assert d.points() == [] and d.max_point() is None
