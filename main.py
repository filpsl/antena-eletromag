"""Medidor de Sinal Wi-Fi — apoio ao levantamento do diagrama de radiação.

Mostra o RSSI (dBm) de uma rede Wi-Fi, apita mais rápido/agudo quanto mais
forte o sinal e permite ajustar o intervalo de leitura de 0,2 s a 2 s.
"""
import os
import time
import traceback

from kivy.app import App
from kivy.base import ExceptionHandler, ExceptionManager
from kivy.clock import Clock
from kivy.lang import Builder
from kivy.properties import (BooleanProperty, ListProperty, NumericProperty,
                             StringProperty)
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.scrollview import ScrollView

from logic import Diagram, Stats, beep_interval, quality, tone_level, trend

PLACEHOLDER = "Escolha a rede"

KV = """
#:import dp kivy.metrics.dp
#:import NoTransition kivy.uix.screenmanager.NoTransition

<Linha@BoxLayout>:
    size_hint_y: None
    height: dp(48)
    spacing: dp(8)

BoxLayout:
    orientation: "vertical"
    padding: dp(12)
    spacing: dp(6)
    canvas.before:
        Color:
            rgba: 0.08, 0.09, 0.11, 1
        Rectangle:
            pos: self.pos
            size: self.size

    Label:
        text: "Medidor de Sinal Wi-Fi"
        font_size: "20sp"
        bold: True
        size_hint_y: None
        height: dp(32)

    Linha:
        ToggleButton:
            text: "Medidor"
            group: "tela"
            allow_no_selection: False
            state: "down" if app.screen == "medidor" else "normal"
            on_press: app.screen = "medidor"
        ToggleButton:
            text: "Diagrama de radiação"
            group: "tela"
            allow_no_selection: False
            state: "down" if app.screen == "diagrama" else "normal"
            on_press: app.screen = "diagrama"

    ScreenManager:
        id: sm
        transition: NoTransition()

        Screen:
            name: "medidor"
            BoxLayout:
                orientation: "vertical"
                spacing: dp(8)

                Linha:
                    ToggleButton:
                        text: "Rede conectada"
                        group: "modo"
                        allow_no_selection: False
                        state: "down" if app.mode == "conectado" else "normal"
                        on_press: app.set_mode("conectado")
                    ToggleButton:
                        text: "Scan (por nome)"
                        group: "modo"
                        allow_no_selection: False
                        state: "down" if app.mode == "scan" else "normal"
                        on_press: app.set_mode("scan")

                Linha:
                    disabled: app.mode != "scan"
                    opacity: 1 if app.mode == "scan" else 0.3
                    Spinner:
                        text: app.target_ssid or "%s"
                        values: app.ssid_list
                        on_text: app.set_target(self.text)
                    Button:
                        text: "Atualizar lista"
                        size_hint_x: 0.45
                        on_press: app.refresh_ssids()

                BoxLayout:
                    orientation: "vertical"
                    Label:
                        text: app.rssi_text
                        font_size: "70sp"
                        bold: True
                        color: app.rssi_color
                    Label:
                        text: app.trend_text
                        font_size: "18sp"
                        size_hint_y: None
                        height: dp(26)

                ProgressBar:
                    max: 100
                    value: app.quality_pct
                    size_hint_y: None
                    height: dp(24)

                Label:
                    text: app.info_text
                    font_size: "14sp"
                    halign: "center"
                    valign: "middle"
                    text_size: self.width, None
                    size_hint_y: None
                    height: dp(48)

                Linha:
                    Label:
                        text: app.stats_text
                        font_size: "13sp"
                    Button:
                        text: "Zerar"
                        size_hint_x: 0.25
                        on_press: app.reset_stats()

                Label:
                    text: "Intervalo de leitura: %%.1f s" %% app.interval
                    size_hint_y: None
                    height: dp(26)
                Slider:
                    min: 0.2
                    max: 2.0
                    step: 0.1
                    value: app.interval
                    on_value: app.set_interval(self.value)
                    size_hint_y: None
                    height: dp(40)

                Linha:
                    Label:
                        text: "Som (mais rápido e agudo com sinal forte)"
                        font_size: "14sp"
                        text_size: self.width, None
                        halign: "left"
                    Switch:
                        active: app.sound_on
                        on_active: app.sound_on = self.active
                        size_hint_x: 0.3

        Screen:
            name: "diagrama"
            BoxLayout:
                orientation: "vertical"
                spacing: dp(6)

                Label:
                    text: app.diag_text
                    font_size: "14sp"
                    halign: "center"
                    valign: "middle"
                    text_size: self.width, None
                    size_hint_y: None
                    height: dp(60)

                PolarPlot:
                    id: plot

                Linha:
                    Button:
                        text: "Gravando (pausar)" if app.recording else "Gravar"
                        background_color: (0.3, 0.9, 0.4, 1) if app.recording else (1, 1, 1, 1)
                        on_press: app.recording = not app.recording
                    Button:
                        text: "Zerar ângulo"
                        on_press: app.zero_angle()
                    Button:
                        text: "Limpar"
                        size_hint_x: 0.7
                        on_press: app.clear_diagram()

                Linha:
                    Button:
                        text: "Salvar CSV"
                        on_press: app.save_csv()
                    Button:
                        text: "Salvar imagem"
                        on_press: app.save_png()

    Label:
        text: app.status_text
        font_size: "13sp"
        color: 1, 0.75, 0.3, 1
        text_size: self.width, None
        halign: "center"
        valign: "middle"
        size_hint_y: None
        height: dp(56)
""" % PLACEHOLDER


def _error_view(text):
    label = Label(text=text, font_size="12sp", halign="left", valign="top",
                  size_hint_y=None, color=(1, 0.8, 0.8, 1))
    label.bind(width=lambda l, w: setattr(l, "text_size", (w, None)),
               texture_size=lambda l, ts: setattr(l, "height", ts[1]))
    view = ScrollView()
    view.add_widget(label)
    return view


class _MostraErro(ExceptionHandler):
    """Erros durante o uso (em callbacks) viram popup em vez de crash."""

    def handle_exception(self, exc):
        app = App.get_running_app()
        if app is None:
            return ExceptionManager.RAISE
        app.show_error(traceback.format_exc())
        return ExceptionManager.PASS


ExceptionManager.add_handler(_MostraErro())


class MedidorApp(App):
    mode = StringProperty("conectado")
    target_ssid = StringProperty("")
    ssid_list = ListProperty([])
    interval = NumericProperty(0.5)
    sound_on = BooleanProperty(True)

    rssi_text = StringProperty("--")
    rssi_color = ListProperty([1, 1, 1, 1])
    trend_text = StringProperty("")
    quality_pct = NumericProperty(0)
    info_text = StringProperty("")
    stats_text = StringProperty("")
    status_text = StringProperty("")

    screen = StringProperty("medidor")
    recording = BooleanProperty(False)
    diag_text = StringProperty("")

    def build(self):
        self.title = "Medidor Wi-Fi"
        self._error_shown = False
        self._ok = False
        self.current_rssi = None
        self._prev_rssi = None
        self._last_beep = 0.0
        self._read_event = None
        try:
            # Imports aqui dentro: se algo do Android falhar, o erro aparece
            # na tela em vez de o app fechar sozinho.
            from kivy.factory import Factory

            from beeper import Beeper
            from orientation import Heading
            from polar_plot import PolarPlot
            from wifi_reader import WifiReader
            Factory.register("PolarPlot", cls=PolarPlot)
            self.stats = Stats()
            self.diagram = Diagram()
            self.heading = Heading()
            self.reader = WifiReader()
            self.reader.sim_angle = lambda: self.heading.angle
            self.beeper = Beeper()
            root = Builder.load_string(KV)
            self.plot = root.ids.plot
            self.sm = root.ids.sm
        except Exception:
            return _error_view("ERRO AO INICIAR (tire um print e mande "
                               "para o Claude):\n\n" + traceback.format_exc())
        self._ok = True
        return root

    def on_start(self):
        if not self._ok:
            return
        try:
            self.reader.request_permissions()
            self.reset_stats()
            self._reschedule()
            Clock.schedule_interval(self._beep_tick, 0.03)
            erro = self.heading.start()
            if erro:
                self.status_text = erro
            self._diag_frames = 0
            Clock.schedule_interval(self._diag_tick, 1 / 30)
        except Exception:
            self.show_error(traceback.format_exc())

    def show_error(self, text):
        """Mostra o traceback num popup (só o primeiro erro, para não travar)."""
        if self._error_shown:
            return
        self._error_shown = True
        Popup(title="Erro (tire um print e mande para o Claude)",
              content=_error_view(text), size_hint=(0.95, 0.9)).open()

    def on_pause(self):
        return True   # continua rodando se a tela apagar/trocar de app

    def on_stop(self):
        if self._ok:
            self.beeper.release()
            self.heading.stop()

    # ----------------------------------------------------------- controles
    def set_mode(self, mode):
        if mode == self.mode:
            return
        self.mode = mode
        self._clear_reading()
        self.reset_stats()
        if mode == "scan":
            self.refresh_ssids()
        self._read()

    def set_target(self, text):
        if text == PLACEHOLDER or text == self.target_ssid:
            return
        self.target_ssid = text
        self._clear_reading()
        self.reset_stats()
        self._read()

    def refresh_ssids(self):
        self.reader.request_scan()
        # Os resultados chegam em ~2-4 s; atualiza a lista agora e de novo depois.
        self._update_ssid_list()
        Clock.schedule_once(lambda dt: self._update_ssid_list(), 4)

    def _update_ssid_list(self):
        try:
            self.ssid_list = self.reader.visible_ssids()
        except Exception as exc:
            self.status_text = f"Erro ao listar redes: {exc}"
            return
        if not self.ssid_list:
            self.status_text = ("Nenhuma rede encontrada ainda. Confira se a "
                                "Localização está ligada e se o app tem "
                                "permissão, e toque em 'Atualizar lista'.")
        elif not self.target_ssid:
            atual = self.reader.connected_ssid()
            if atual in self.ssid_list:
                self.set_target(atual)

    def set_interval(self, value):
        value = round(value, 1)
        if value == self.interval and self._read_event is not None:
            return
        self.interval = value
        self._reschedule()

    def reset_stats(self):
        self.stats.reset()
        self.stats_text = self.stats.text()

    # ------------------------------------------------------------- leitura
    def _reschedule(self):
        if self._read_event is not None:
            self._read_event.cancel()
        self._read_event = Clock.schedule_interval(
            lambda dt: self._read(), self.interval)

    def _read(self):
        try:
            if self.mode == "conectado":
                reading = self.reader.read_connected()
            else:
                reading = self.reader.read_scan(self.target_ssid)
        except Exception as exc:
            self._clear_reading()
            self.status_text = f"Erro ao ler o Wi-Fi: {exc}"
            return
        self._show(reading)

    def _clear_reading(self):
        self.current_rssi = None
        self._prev_rssi = None
        self.rssi_text = "--"
        self.rssi_color = [1, 1, 1, 1]
        self.quality_pct = 0
        self.trend_text = ""
        self.info_text = ""

    def _show(self, reading):
        self.status_text = reading.message
        if reading.rssi is None:
            self._clear_reading()
            return
        rssi = reading.rssi
        self.current_rssi = rssi
        self.trend_text = trend(self._prev_rssi, rssi)
        self._prev_rssi = rssi
        self.stats.add(rssi)
        self.stats_text = self.stats.text()
        angle = self.heading.angle
        if self.recording and angle is not None:
            self.diagram.add(angle, rssi)

        q = quality(rssi)
        self.rssi_text = f"{rssi} dBm"
        self.quality_pct = q * 100
        self.rssi_color = [min(1, 2 * (1 - q)), min(1, 2 * q), 0.25, 1]

        info = f"Rede: {reading.ssid}\nBSSID: {reading.bssid}"
        if reading.age_s is not None:
            info += f"   |   leitura de {reading.age_s:.1f} s atrás"
        self.info_text = info

    # ------------------------------------------------------------ diagrama
    def on_screen(self, _inst, value):
        if getattr(self, "sm", None) is not None:
            self.sm.current = value

    def zero_angle(self):
        if not self.heading.available:
            self.status_text = "O sensor de rotação ainda não respondeu."
            return
        self.heading.zero()
        self.diagram.clear()
        self.status_text = ("Direção atual definida como 0°. Diagrama limpo: "
                            "toque em Gravar e gire devagar.")

    def clear_diagram(self):
        self.diagram.clear()
        self.status_text = "Diagrama limpo."

    def _stamp(self):
        return time.strftime("%Y%m%d_%H%M%S")

    def save_csv(self):
        if not self.diagram.total:
            self.status_text = "Ainda não há pontos gravados."
            return
        from exporter import save_to_downloads
        try:
            onde = save_to_downloads(f"diagrama_{self._stamp()}.csv",
                                     self.diagram.to_csv().encode("utf-8"),
                                     "text/csv")
            self.status_text = f"CSV salvo em {onde}"
        except Exception as exc:
            self.status_text = f"Não consegui salvar o CSV: {exc}"

    def save_png(self):
        from exporter import save_to_downloads
        try:
            try:
                pasta = self.user_data_dir
            except OSError:
                import tempfile
                pasta = tempfile.gettempdir()
            tmp = os.path.join(pasta, "diagrama_tmp.png")
            self.plot.export_to_png(tmp)
            with open(tmp, "rb") as f:
                data = f.read()
            onde = save_to_downloads(f"diagrama_{self._stamp()}.png", data,
                                     "image/png")
            self.status_text = f"Imagem salva em {onde}"
        except Exception as exc:
            self.status_text = f"Não consegui salvar a imagem: {exc}"

    def _diag_tick(self, dt):
        if self.screen != "diagrama":
            return
        angle = self.heading.angle
        self.plot.update(self.diagram, angle, self.current_rssi)
        self._diag_frames += 1
        if self._diag_frames % 6:      # texto ~5x por segundo
            return
        ang_txt = "--" if angle is None else f"{angle:.0f}°"
        rssi_txt = "--" if self.current_rssi is None else f"{self.current_rssi} dBm"
        linha1 = f"Ângulo: {ang_txt}     RSSI: {rssi_txt}"
        pico = self.diagram.max_point()
        if pico is None:
            linha2 = ("Gire o celular devagar com 'Gravar' ligado."
                      if self.recording else
                      "Toque em 'Zerar ângulo' e depois em 'Gravar'.")
        else:
            linha2 = (f"{self.diagram.total} leituras | cobertura "
                      f"{self.diagram.coverage() * 100:.0f}% | pico "
                      f"{pico[1]:.1f} dBm em {pico[0]:.0f}°")
        self.diag_text = f"{linha1}\n{linha2}"

    def _beep_tick(self, dt):
        if not self.sound_on or self.current_rssi is None:
            return
        now = time.monotonic()
        if now - self._last_beep >= beep_interval(self.current_rssi):
            self._last_beep = now
            self.beeper.beep(tone_level(self.current_rssi, self.beeper.levels))


if __name__ == "__main__":
    MedidorApp().run()
