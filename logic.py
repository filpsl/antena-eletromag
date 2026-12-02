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
