"""Składa plansze kanału na dowolnym tle przez OpenGL i AMF DX11."""
import sys
from contextlib import closing
from pathlib import Path

import numpy as np

SIL = Path(__file__).resolve().parent
NARZEDZIA = SIL.parent
sys.path[:0] = [str(SIL), str(NARZEDZIA / "plansza")]

import gpu as G
from amf_dx11 import MostAMF, remuksuj

import plansza as P
import plansza_wyjscia as start
import plansza_srodek as srodek


FS_TLO = """#version 330
uniform sampler2D obraz;
uniform vec2 rozmiar;
uniform float zoom, ciemno, wejscie;
out vec4 kolor;
void main(){
  vec2 p = gl_FragCoord.xy / rozmiar - 0.5;
  float winieta = 1.0 - 1.4 * dot(p, p);
  vec3 rgb = texture(obraz, p / zoom + 0.5).rgb;
  kolor = vec4(rgb * wejscie * (1.0 - ciemno * (1.15 - 0.3 * winieta)), 1.0);
}
"""


class Klatka:
    """Odbiera polecenia z generatora planszy, które zwykle trafiają do tablicy NumPy."""

    def __init__(self, zoom, ciemno):
        self.zoom = zoom
        self.ciemno = ciemno
        self.wejscie = 1.0
        self.warstwy = []

    def __imul__(self, alfa):
        self.wejscie *= alfa
        return self

    def __mul__(self, skala):
        # Generator wykonuje tu końcową konwersję CPU. Pełną klatkę składa OpenGL.
        return np.empty(0, np.uint8)

    def __getitem__(self, klucz):
        # Bufor wartości dodawanych przez stockowy efekt poświaty.
        y, x = klucz
        return np.zeros((y.stop - y.start, x.stop - x.start, 3), np.float32)

    def __setitem__(self, klucz, kolor):
        y, x = klucz
        alfa = kolor.max(axis=2)
        rgb = kolor[..., ::-1] / np.maximum(alfa[..., None], 1e-6)
        arr = np.dstack((rgb, alfa)).astype(np.float32) * 255
        self.warstwy.append((arr, x.start, y.start, 1.0, True))


def sprite_xy(klatka, el, x, y, alfa=1.0):
    if alfa > .002:
        rgba = np.ascontiguousarray(el[..., [2, 1, 0, 3]], dtype=np.float32) * 255
        klatka.warstwy.append((rgba, round(x), round(y), alfa, False))


def sprite(klatka, el, cx, cy, skala=1.0, alfa=1.0):
    if alfa <= .002:
        return
    h, w = el.shape[:2]
    w, h = round(w * skala), round(h * skala)
    sprite_xy(klatka, el, cx - w / 2, cy - h / 2, alfa)
    klatka.warstwy[-1] += ((w, h),)


class PlanszaGPU:
    def __init__(self):
        self.ctx = G.kontekst()
        if self.ctx is None or "LLVMPIPE" in self.ctx.nazwa.upper():
            raise RuntimeError(f"Wymagany sprzętowy OpenGL: {G.nazwa()}")
        self.aktualna = None

    def kamera(self, tlo, zoom, ciemno):
        self.aktualna = Klatka(zoom, ciemno)
        return self.aktualna

    def kamera_srodek(self, plan, t, *args):
        e0, e1 = plan["tlo_wejscie"]
        r0, r1 = plan["rozjasnienie"]
        ciemno = .5 * P.ease((t - e0) / (e1 - e0)) * (1 - P.ease((t - r0) / (r1 - r0)))
        zoom = 1 + .035 * np.sin(np.pi * min(t / r1, 1))
        return self.kamera(None, zoom, ciemno)

    def eksport(self, generator, tlo, mp4, fade_out=0):
        ctx = self.ctx
        tlo = tlo.convert("RGB")
        tex = ctx.tekstura(tlo.tobytes(), tlo.size, 3, linear=True)
        raw = mp4.with_suffix(".h264")
        liczba = 0
        zastepcze = ctx.format_wyjscia
        try:
            with closing(MostAMF(ctx.c, P.W, P.H, P.FPS)) as most:
                ctx.most_amf = most
                ctx.format_wyjscia = "dx11"
                with most.koduj(raw) as koder:
                    for _ in generator:
                        k = self.aktualna
                        ctx.przebieg(FS_TLO, ctx.f1, {"obraz": tex}, rozmiar=(P.W, P.H),
                                     zoom=k.zoom, ciemno=k.ciemno, wejscie=k.wejscie)
                        ctx.rysuj_sprite(k.warstwy)
                        fade = min(1.0, max(0.0, (fade_out - liczba) / (P.FPS * .65))) if fade_out else 1
                        if ctx.rgb(ctx.t1, fade) is not None:
                            raise RuntimeError(f"Brak transportu DX11: {ctx.blad_transportu}")
                        koder.frame()
                        liczba += 1
        finally:
            tex.release()
            ctx.format_wyjscia = zastepcze
            ctx.most_amf = None
        remuksuj(raw, mp4, P.FPS)
        print(f"{mp4.name}: {liczba} klatek OpenGL → AMF DX11, {ctx.nazwa}", flush=True)
        return liczba

    def start(self, plan, tlo, mp4):
        start.kamera, start.naloz, start.naloz_xy = self.kamera, sprite, sprite_xy
        return self.eksport(start.klatki(plan, None, P.Plakietka()), tlo, mp4)

    def srodek(self, plan, tlo, obwiednia, mp4):
        srodek.tlo_klatki, srodek.naloz = self.kamera_srodek, sprite
        pl = P.Plakietka()
        gen = srodek.klatki(plan, pl, srodek.Pole(pl), obwiednia)
        return self.eksport(gen, tlo, mp4, fade_out=len(obwiednia) - 1)
