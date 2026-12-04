"""Lógica pura do medidor (sem Kivy/Android), fácil de testar no PC."""
from __future__ import annotations

# Faixa usada para converter dBm em "qualidade" de 0 a 1.
RSSI_FRACO = -90   # dBm: praticamente sem sinal
RSSI_FORTE = -30   # dBm: colado no roteador/antena

# Intervalo entre bipes (s): sinal fraco -> lento, sinal forte -> rápido.
BIPE_LENTO = 1.2
BIPE_RAPIDO = 0.1


def quality(rssi: float) -> float:
    """Converte RSSI (dBm) em qualidade 0..1 (linear em dB)."""
    q = (rssi - RSSI_FRACO) / (RSSI_FORTE - RSSI_FRACO)
    return max(0.0, min(1.0, q))


def beep_interval(rssi: float) -> float:
    """Tempo entre bipes: quanto mais forte o sinal, mais rápido apita."""
    return BIPE_LENTO - quality(rssi) * (BIPE_LENTO - BIPE_RAPIDO)


def tone_level(rssi: float, levels: int) -> int:
    """Escolhe um de `levels` tons (0 = mais grave, levels-1 = mais agudo)."""
    if levels <= 1:
        return 0
    return min(int(quality(rssi) * levels), levels - 1)


def trend(prev: int | None, cur: int) -> str:
    """Texto indicando se o sinal subiu, caiu ou ficou estável."""
    if prev is None:
        return ""
    d = cur - prev
    if d > 0:
        return f"subindo (+{d} dB)"
    if d < 0:
        return f"caindo ({d} dB)"
    return "estável"


class Stats:
    """Mínimo, máximo e média das leituras desde o último 'Zerar'."""

    def __init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        self.n = 0
        self.total = 0.0
        self.min: int | None = None
        self.max: int | None = None

    def add(self, rssi: int) -> None:
        self.n += 1
        self.total += rssi
        self.min = rssi if self.min is None else min(self.min, rssi)
        self.max = rssi if self.max is None else max(self.max, rssi)

    @property
    def mean(self) -> float | None:
        return self.total / self.n if self.n else None

    def text(self) -> str:
        if not self.n:
            return "mín --   méd --   máx --"
        return (f"mín {self.min}   méd {self.mean:.1f}   máx {self.max} dBm"
                f"   (n={self.n})")


# --------------------------------------------------------------------------
# Diagrama de radiação
# --------------------------------------------------------------------------
import math  # noqa: E402

PASSO_GRAUS = 5   # largura de cada "fatia" angular do diagrama


def heading_from_quaternion(x: float, y: float, z: float,
                            w: float | None = None) -> float:
    """Ângulo horizontal do celular (0-360°, sentido horário visto de cima).

    Recebe o vetor de rotação do Android (TYPE_ROTATION_VECTOR ou
    TYPE_GAME_ROTATION_VECTOR), que é um quatérnio. Monta a matriz de rotação
    (igual a SensorManager.getRotationMatrixFromVector) e projeta no plano
    horizontal o eixo do celular que estiver mais "deitado":
    - celular deitado: o eixo Y (topo da tela);
    - celular em pé: o eixo -Z (para onde a câmera traseira aponta).
    Assim o ângulo funciona com o celular deitado ou em pé.
    """
    if w is None:
        w = math.sqrt(max(0.0, 1.0 - x * x - y * y - z * z))
    r1 = 2 * (x * y - z * w)
    r4 = 1 - 2 * (x * x + z * z)
    r2 = 2 * (x * z + y * w)
    r5 = 2 * (y * z - x * w)
    # Componente horizontal de cada eixo = quão "deitado" ele está.
    horiz_y = math.hypot(r1, r4)
    horiz_back = math.hypot(r2, r5)
    if horiz_y >= horiz_back:
        ang = math.atan2(r1, r4)
    else:
        ang = math.atan2(-r2, -r5)
    return math.degrees(ang) % 360.0


def rssi_to_radius(rssi: float, fraco: float = RSSI_FRACO,
                   forte: float = RSSI_FORTE) -> float:
    """Posição radial 0..1 no gráfico polar (centro = sinal fraco)."""
    return max(0.0, min(1.0, (rssi - fraco) / (forte - fraco)))


class Diagram:
    """Acumula leituras (ângulo, RSSI) em fatias de PASSO_GRAUS graus."""

    def __init__(self, step: int = PASSO_GRAUS) -> None:
        self.step = step
        self.nbins = 360 // step
        self.clear()

    def clear(self) -> None:
        self.soma = [0.0] * self.nbins
        self.n = [0] * self.nbins

    def bin_of(self, angle: float) -> int:
        # Fatia centrada no ângulo: 0° cobre de -2,5° a +2,5°.
        return int(((angle % 360) + self.step / 2) // self.step) % self.nbins

    def add(self, angle: float, rssi: float) -> None:
        b = self.bin_of(angle)
        self.soma[b] += rssi
        self.n[b] += 1

    def points(self) -> list[tuple[float, float, int]]:
        """[(ângulo central, RSSI médio, nº de leituras)] das fatias medidas."""
        return [(b * self.step, self.soma[b] / self.n[b], self.n[b])
                for b in range(self.nbins) if self.n[b]]

    @property
    def total(self) -> int:
        return sum(self.n)

    def coverage(self) -> float:
        """Fração das fatias que já têm pelo menos uma leitura."""
        return sum(1 for k in self.n if k) / self.nbins

    def max_point(self) -> tuple[float, float, int] | None:
        pts = self.points()
        return max(pts, key=lambda p: p[1]) if pts else None

    def to_csv(self) -> str:
        pts = self.points()
        pico = max((p[1] for p in pts), default=0.0)
        linhas = ["angulo_graus,rssi_medio_dbm,rssi_normalizado_db,n_leituras"]
        for ang, media, n in pts:
            linhas.append(f"{ang:.0f},{media:.2f},{media - pico:.2f},{n}")
        return "\n".join(linhas) + "\n"
