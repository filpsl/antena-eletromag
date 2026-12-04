"""Leitura do RSSI do Wi-Fi no Android (via pyjnius), com simulador para o PC.

Dois modos:
- conectado: lê o RSSI da rede em que o celular está conectado
  (WifiManager.getConnectionInfo). Rápido, sem limite do Android.
- scan: procura uma rede pelo nome (SSID) nos resultados de scan
  (WifiManager.getScanResults). Não precisa conectar, mas o Android limita
  os scans a ~4 a cada 2 minutos, a menos que isso seja desligado nas
  Opções do desenvolvedor.
"""
from __future__ import annotations

import math
import random
import time
from dataclasses import dataclass

from kivy.utils import platform

IS_ANDROID = platform == "android"
INVALID_RSSI = -127
SCAN_MIN_GAP = 2.0  # s mínimos entre pedidos de scan (um scan leva ~2-4 s)

PERMISSOES = [
    "android.permission.ACCESS_FINE_LOCATION",
    "android.permission.ACCESS_COARSE_LOCATION",
    "android.permission.NEARBY_WIFI_DEVICES",
]

MSG_LIMITADO = (
    "O Android está limitando os scans (~4 a cada 2 min), então a leitura "
    "pode estar atrasada. Para medir rápido, desligue a limitação de busca "
    "por Wi-Fi nas Opções do desenvolvedor (veja o README) ou use o modo "
    "'Rede conectada'."
)


@dataclass
class Reading:
    rssi: int | None
    ssid: str = ""
    bssid: str = ""
    age_s: float | None = None   # idade da leitura (só no modo scan)
    message: str = ""


def _clean_ssid(raw) -> str:
    if raw is None:
        return ""
    s = str(raw)
    if len(s) >= 2 and s[0] == '"' and s[-1] == '"':
        s = s[1:-1]
    if s in ("<unknown ssid>", "0x"):
        return ""
    return s


class WifiReader:
    def __init__(self) -> None:
        self._last_scan_request = 0.0
        self._throttled = False
        self._t0 = time.monotonic()
        self.sim_angle = None   # no PC: função que devolve o ângulo simulado
        if IS_ANDROID:
            from jnius import autoclass, cast
            activity = autoclass("org.kivy.android.PythonActivity").mActivity
            Context = autoclass("android.content.Context")
            self._clock = autoclass("android.os.SystemClock")
            # getSystemService devolve um Object genérico: o cast é necessário
            # para o pyjnius enxergar os métodos do WifiManager.
            self._wifi = cast(
                "android.net.wifi.WifiManager",
                activity.getApplicationContext().getSystemService(
                    Context.WIFI_SERVICE))

    # ------------------------------------------------------------ permissões
    def request_permissions(self) -> None:
        if IS_ANDROID:
            from android.permissions import request_permissions
            request_permissions(PERMISSOES)

    # --------------------------------------------------------- modo conectado
    def read_connected(self) -> Reading:
        if not IS_ANDROID:
            return self._fake("Rede simulada (PC)")
        if not self._wifi.isWifiEnabled():
            return Reading(None, message="O Wi-Fi do celular está desligado.")
        info = self._wifi.getConnectionInfo()
        rssi = info.getRssi() if info is not None else INVALID_RSSI
        if info is None or rssi <= INVALID_RSSI or rssi >= 0:
            return Reading(None, message=(
                "Não conectado a nenhuma rede Wi-Fi. Conecte-se à rede da "
                "antena ou use o modo Scan."))
        ssid = _clean_ssid(info.getSSID()) or "(nome oculto: ligue a Localização)"
        return Reading(int(rssi), ssid, str(info.getBSSID() or ""))

    def connected_ssid(self) -> str:
        if not IS_ANDROID:
            return ""
        info = self._wifi.getConnectionInfo()
        return _clean_ssid(info.getSSID()) if info is not None else ""

    # -------------------------------------------------------------- modo scan
    def request_scan(self) -> None:
        """Pede um novo scan, no máximo a cada SCAN_MIN_GAP segundos."""
        if not IS_ANDROID:
            return
        now = time.monotonic()
        if now - self._last_scan_request < SCAN_MIN_GAP:
            return
        self._last_scan_request = now
        self._throttled = not bool(self._wifi.startScan())

    def _scan_results(self) -> list[tuple[str, str, int, float]]:
        results = self._wifi.getScanResults()
        out = []
        if results is None:
            return out
        now_us = self._clock.elapsedRealtime() * 1000
        for i in range(results.size()):
            r = results.get(i)
            age = max(0.0, (now_us - r.timestamp) / 1e6)
            out.append((_clean_ssid(r.SSID), str(r.BSSID), int(r.level), age))
        return out

    def visible_ssids(self) -> list[str]:
        """Redes vistas no último scan, da mais forte para a mais fraca."""
        if not IS_ANDROID:
            return ["Rede simulada A", "Rede simulada B"]
        best: dict[str, int] = {}
        for ssid, _, level, _ in self._scan_results():
            if ssid and (ssid not in best or level > best[ssid]):
                best[ssid] = level
        return sorted(best, key=lambda s: -best[s])

    def read_scan(self, target: str) -> Reading:
        if not target:
            return Reading(None, message=(
                "Escolha a rede na lista (toque em 'Atualizar lista')."))
        if not IS_ANDROID:
            return self._fake(target, age=0.0)
        self.request_scan()
        aviso = MSG_LIMITADO if self._throttled else ""
        matches = [r for r in self._scan_results() if r[0] == target]
        if not matches:
            return Reading(None, message=(
                f"A rede '{target}' não apareceu no último scan. {aviso}").strip())
        # Se houver vários pontos de acesso com o mesmo nome, usa o mais forte.
        ssid, bssid, level, age = max(matches, key=lambda r: r[2])
        return Reading(level, ssid, bssid, age, aviso)

    # -------------------------------------------------------------- simulador
    def _fake(self, ssid: str, age: float | None = None) -> Reading:
        t = time.monotonic() - self._t0
        ang = self.sim_angle() if self.sim_angle else None
        if ang is None:
            rssi = int(-60 + 22 * math.sin(t / 3) + random.uniform(-2, 2))
        else:
            # Antena diretiva simulada: lóbulo principal em 90°.
            rssi = int(-62 + 20 * math.cos(math.radians(ang - 90))
                       + random.uniform(-1.5, 1.5))
        return Reading(rssi, ssid, "00:11:22:33:44:55", age,
                       "Modo simulado: rodando fora do Android.")
