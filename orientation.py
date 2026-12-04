"""Ângulo do celular no plano horizontal, lido do sensor de rotação.

Usa TYPE_GAME_ROTATION_VECTOR (giroscópio + acelerômetro, sem bússola), que
não é afetado por metais e pela própria antena. Ele não aponta para o norte,
por isso o botão "Zerar ângulo" define qual direção é 0°. Se o aparelho não
tiver esse sensor, cai para TYPE_ROTATION_VECTOR (usa a bússola).

Fora do Android, simula um giro lento (para testar no PC).
"""
from __future__ import annotations

import time

from kivy.utils import platform

from logic import heading_from_quaternion

IS_ANDROID = platform == "android"

if IS_ANDROID:
    from jnius import PythonJavaClass, java_method

    class _Listener(PythonJavaClass):
        __javainterfaces__ = ["android/hardware/SensorEventListener"]

        def __init__(self, callback):
            super().__init__()
            self._callback = callback

        @java_method("(Landroid/hardware/SensorEvent;)V")
        def onSensorChanged(self, event):
            self._callback(event.values)

        @java_method("(Landroid/hardware/Sensor;I)V")
        def onAccuracyChanged(self, sensor, accuracy):
            pass


class Heading:
    def __init__(self) -> None:
        self.raw: float | None = None   # ângulo do sensor, sem o zero
        self.offset = 0.0
        self.sensor_name = ""
        self._listener = None
        self._manager = None
        self._sensor = None
        self._t0 = time.monotonic()

    @property
    def available(self) -> bool:
        return self.raw is not None

    @property
    def angle(self) -> float | None:
        """Ângulo atual em graus (0-360), relativo ao último 'Zerar ângulo'."""
        if not IS_ANDROID:
            self.raw = ((time.monotonic() - self._t0) * 24) % 360
        if self.raw is None:
            return None
        return (self.raw - self.offset) % 360

    def zero(self) -> None:
        """Define a direção atual do celular como 0°."""
        if self.raw is not None:
            self.offset = self.raw

    def start(self) -> str:
        """Liga o sensor. Retorna mensagem de erro ('' se deu certo)."""
        if not IS_ANDROID:
            self.sensor_name = "simulado (PC)"
            return ""
        from jnius import autoclass, cast
        activity = autoclass("org.kivy.android.PythonActivity").mActivity
        Context = autoclass("android.content.Context")
        Sensor = autoclass("android.hardware.Sensor")
        SensorManager = autoclass("android.hardware.SensorManager")
        self._manager = cast(
            "android.hardware.SensorManager",
            activity.getApplicationContext().getSystemService(
                Context.SENSOR_SERVICE))
        for tipo, nome in ((Sensor.TYPE_GAME_ROTATION_VECTOR, "giroscópio"),
                           (Sensor.TYPE_ROTATION_VECTOR, "bússola")):
            sensor = self._manager.getDefaultSensor(tipo)
            if sensor is not None:
                self._sensor = sensor
                self.sensor_name = nome
                break
        if self._sensor is None:
            return "Este celular não tem sensor de rotação."
        # Guardar a referência do listener evita que o Python o descarte.
        self._listener = _Listener(self._on_values)
        self._manager.registerListener(
            self._listener, self._sensor, SensorManager.SENSOR_DELAY_GAME)
        return ""

    def stop(self) -> None:
        if self._manager is not None and self._listener is not None:
            self._manager.unregisterListener(self._listener)

    def _on_values(self, values) -> None:
        # Chamado pela thread do Android: só guarda o número.
        v = list(values)
        if len(v) >= 4:
            self.raw = heading_from_quaternion(v[0], v[1], v[2], v[3])
        elif len(v) == 3:
            self.raw = heading_from_quaternion(v[0], v[1], v[2])
