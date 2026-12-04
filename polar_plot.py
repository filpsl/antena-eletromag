"""Gráfico polar do diagrama de radiação, desenhado direto no canvas do Kivy.

Convenção: 0° no topo, ângulos crescendo no sentido horário (como uma
bússola). O raio é o RSSI: centro = -90 dBm, borda = -30 dBm.
"""
import math

from kivy.core.text import Label as CoreLabel
from kivy.graphics import Color, Ellipse, InstructionGroup, Line, Rectangle
from kivy.metrics import dp, sp
from kivy.uix.widget import Widget

from logic import RSSI_FRACO, RSSI_FORTE, rssi_to_radius

ANEIS_DBM = list(range(RSSI_FRACO + 10, RSSI_FORTE + 1, 10))  # -80 ... -30


class PolarPlot(Widget):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._textures = {}
        self._grid = InstructionGroup()
        self._data = InstructionGroup()
        self.canvas.add(self._grid)
        self.canvas.add(self._data)
        self.bind(pos=self._draw_grid, size=self._draw_grid)

    # ------------------------------------------------------------ geometria
    def _geom(self):
        cx, cy = self.center
        raio = min(self.width, self.height) / 2 - dp(24)
        return cx, cy, max(raio, 10)

    def _xy(self, ang, r, extra=0.0):
        """Ângulo (graus, horário a partir do topo) e raio 0..1 -> pixels."""
        cx, cy, raio = self._geom()
        a = math.radians(ang)
        d = r * raio + extra
        return cx + d * math.sin(a), cy + d * math.cos(a)

    def _texture(self, texto, tamanho):
        chave = (texto, tamanho)
        if chave not in self._textures:
            lbl = CoreLabel(text=texto, font_size=tamanho)
            lbl.refresh()
            self._textures[chave] = lbl.texture
        return self._textures[chave]

    def _texto(self, grupo, texto, x, y, tamanho):
        tex = self._texture(texto, tamanho)
        grupo.add(Rectangle(texture=tex, size=tex.size,
                            pos=(x - tex.width / 2, y - tex.height / 2)))

    # ------------------------------------------------------------- desenho
    def _draw_grid(self, *_):
        g = self._grid
        g.clear()
        cx, cy, raio = self._geom()
        # Fundo (também aparece na imagem exportada).
        g.add(Color(0.08, 0.09, 0.11, 1))
        g.add(Rectangle(pos=self.pos, size=self.size))
        g.add(Color(0.28, 0.31, 0.36, 1))
        for dbm in ANEIS_DBM:
            g.add(Line(circle=(cx, cy, rssi_to_radius(dbm) * raio), width=1))
        for ang in range(0, 360, 30):
            x, y = self._xy(ang, 1)
            g.add(Line(points=[cx, cy, x, y], width=1))
        g.add(Color(0.75, 0.77, 0.82, 1))
        for ang in range(0, 360, 30):
            x, y = self._xy(ang, 1, extra=dp(13))
            self._texto(g, f"{ang}°", x, y, sp(11))
        g.add(Color(0.55, 0.58, 0.64, 1))
        for dbm in ANEIS_DBM:
            x, y = self._xy(15, rssi_to_radius(dbm))
            self._texto(g, str(dbm), x, y, sp(9))

    def update(self, diagram, angle, rssi):
        """Redesenha os dados. Chamado ~30 vezes por segundo."""
        d = self._data
        d.clear()
        pts = diagram.points()

        if len(pts) >= 2:
            coords = []
            for ang, media, _ in pts:
                coords += self._xy(ang, rssi_to_radius(media))
            d.add(Color(0.25, 0.65, 1, 0.9))
            d.add(Line(points=coords, width=dp(1.4),
                       close=diagram.coverage() > 0.9))
        d.add(Color(0.35, 0.75, 1, 1))
        r = dp(2.5)
        for ang, media, _ in pts:
            x, y = self._xy(ang, rssi_to_radius(media))
            d.add(Ellipse(pos=(x - r, y - r), size=(2 * r, 2 * r)))

        pico = diagram.max_point()
        if pico is not None:
            x, y = self._xy(pico[0], rssi_to_radius(pico[1]))
            r = dp(5)
            d.add(Color(1, 0.85, 0.2, 1))
            d.add(Line(circle=(x, y, r), width=dp(1.3)))

        if angle is None:
            return
        # Direção atual do celular + bolinha ao vivo.
        cx, cy, _ = self._geom()
        x, y = self._xy(angle, 1)
        d.add(Color(1, 0.45, 0.3, 0.6))
        d.add(Line(points=[cx, cy, x, y], width=dp(1)))
        if rssi is not None:
            x, y = self._xy(angle, rssi_to_radius(rssi))
            r = dp(8)
            d.add(Color(1, 0.3, 0.25, 1))
            d.add(Ellipse(pos=(x - r, y - r), size=(2 * r, 2 * r)))
