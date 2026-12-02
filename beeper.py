"""Bipe curto usando o ToneGenerator do Android (sem arquivos de áudio).

Usa 4 tons DTMF em ordem crescente de frequência, para o bipe ficar mais
agudo conforme o sinal aumenta. Fora do Android, não faz nada.
"""
from kivy.utils import platform


class Beeper:
    def __init__(self) -> None:
        self._tg = None
        self._tones = []
        if platform != "android":
            return
        try:
            from jnius import autoclass
            ToneGenerator = autoclass("android.media.ToneGenerator")
            AudioManager = autoclass("android.media.AudioManager")
            self._tg = ToneGenerator(AudioManager.STREAM_MUSIC, 90)
            self._tones = [
                ToneGenerator.TONE_DTMF_1,   # 697 + 1209 Hz
                ToneGenerator.TONE_DTMF_5,   # 770 + 1336 Hz
                ToneGenerator.TONE_DTMF_9,   # 852 + 1477 Hz
                ToneGenerator.TONE_DTMF_D,   # 941 + 1633 Hz
            ]
        except Exception:
            self._tg = None

    @property
    def levels(self) -> int:
        return max(1, len(self._tones))

    def beep(self, level: int = 0, ms: int = 50) -> None:
        if self._tg is None:
            return
        level = max(0, min(level, len(self._tones) - 1))
        self._tg.startTone(self._tones[level], ms)

    def release(self) -> None:
        if self._tg is not None:
            self._tg.release()
            self._tg = None
