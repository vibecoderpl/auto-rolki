"""Animacja mapy (OpenStreetMap, kafle w pamięci podręcznej 06-produkcja/wspolne/mapy/kafle/): przelot i zbliżenie
z pinezkami. Styl filmu: odbarwiona mapa w tonie starego papieru. Podpis źródła „© OpenStreetMap” w prawym dolnym rogu.

Użycie w silniku (scena/ujęcie typ "mapa"):
  mapa=dict(klatki=[(t_ułamek, lat, lon, zoom), ...], piny=[(t_ułamek, lat, lon, "napis"), ...])
Kafle pobierane raz, z przerwą (zasady OSM: mały ruch, podpis źródła).
"""
from fonty import sciezka as _font  # czcionki bez ścieżek Windows (render/fonty.py)
import math
import time
import urllib.request
from bisect import bisect_left
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

KAF = Path(__file__).resolve().parents[1] / "wspolne" / "mapy" / "kafle"
UA = {"User-Agent": "documentary-map-render/1.0"}
W, H = 1920, 1080
FONT = _font("seguisb.ttf")


def px(lat, lon, z):
    n = 256 * 2 ** z
    x = (lon + 180) / 360 * n
    la = math.radians(lat)
    y = (1 - math.log(math.tan(la) + 1 / math.cos(la)) / math.pi) / 2 * n
    return x, y


def kafel(z, x, y):
    p = KAF / str(z) / str(x) / f"{y}.png"
    if not p.exists():
        p.parent.mkdir(parents=True, exist_ok=True)
        u = f"https://tile.openstreetmap.org/{z}/{x}/{y}.png"
        for i in range(3):
            try:
                p.write_bytes(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=30).read())
                break
            except Exception:  # noqa: BLE001
                time.sleep(3 * (i + 1))
        time.sleep(0.4)
    return Image.open(p).convert("RGB")


def styl(im):
    """Mapa w tonie filmu: odbarwienie, ciepły papier, lekko ciemniejsze kontury."""
    a = np.asarray(im, np.float32)
    sz = a.mean(-1, keepdims=True)
    a = 0.35 * a + 0.65 * sz
    a = a * np.array([1.0, 0.95, 0.84], np.float32) + np.array([8, 4, -6], np.float32)
    a = 128 + (a - 128) * 1.08
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


@lru_cache(maxsize=24)
def mozaika(z, lat0, lon0, lat1, lon1):
    """Kafle pokrywające prostokąt -> (obraz, px_x0, px_y0) w pikselach poziomu z."""
    lat0, lat1 = max(lat0, -85.0), min(lat1, 85.0)          # mała skala (cały kontynent): bez wyjścia poza świat
    xa, ya = px(lat1, lon0, z)
    xb, yb = px(lat0, lon1, z)
    tx0, ty0, tx1, ty1 = int(xa // 256), int(ya // 256), int(xb // 256), int(yb // 256)
    im = Image.new("RGB", ((tx1 - tx0 + 1) * 256, (ty1 - ty0 + 1) * 256), (170, 211, 223))
    for tx in range(tx0, tx1 + 1):
        for ty in range(ty0, ty1 + 1):
            if 0 <= tx < 2 ** z and 0 <= ty < 2 ** z:
                im.paste(kafel(z, tx, ty), ((tx - tx0) * 256, (ty - ty0) * 256))
    return styl(im), tx0 * 256, ty0 * 256


class Mapa:
    """mozaiki: [(z, lat0, lon0, lat1, lon1)] od najogólniejszej; klatki/piny w ułamkach długości ujęcia."""

    def __init__(self, mozaiki, klatki, piny=(), trasy=(), fade=0.06):
        self.moz = sorted([(z, *mozaika(z, *b)) for z, *b in mozaiki], key=lambda m: m[0])
        self.klatki = klatki
        self.piny = piny
        self.trasy = trasy          # [(t_start, t_koniec, [(lat, lon), ...])] rysowana kreska
        self.fade = fade

    def widok(self, u):
        k = self.klatki
        if u <= k[0][0]:
            return k[0][1:]
        for a, b in zip(k, k[1:]):
            if u <= b[0]:
                e = (u - a[0]) / max(b[0] - a[0], 1e-6)
                e = e * e * (3 - 2 * e)
                zoom = a[3] + (b[3] - a[3]) * e
                # pozycja liniowo w „świecie” na wspólnym poziomie, żeby zbliżenie trzymało cel
                xa, ya = px(a[1], a[2], 20)
                xb, yb = px(b[1], b[2], 20)
                w = 2 ** (zoom - a[3]) if b[3] != a[3] else 1
                f = (w - 1) / (2 ** (b[3] - a[3]) - 1) if b[3] != a[3] else e
                x, y = xa + (xb - xa) * f, ya + (yb - ya) * f
                n = 256 * 2 ** 20
                lon = x / n * 360 - 180
                lat = math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * y / n))))
                return lat, lon, zoom
        return k[-1][1:]

    def render_z(self, z, im, ox, oy, lat, lon, zoom):
        cx, cy = px(lat, lon, z)
        s = 2 ** (zoom - z)
        w, h = W / s, H / s
        x0, y0 = cx - ox - w / 2, cy - oy - h / 2
        ext = (x0, y0, x0 + w, y0 + h)
        obraz = im.transform((W, H), Image.EXTENT, ext, Image.BICUBIC)
        maska = Image.new("L", im.size, 255).transform((W, H), Image.EXTENT, ext, Image.BILINEAR)
        return np.asarray(obraz, np.float32), np.asarray(maska, np.float32)[..., None] / 255, (x0, y0, s, z, ox, oy)

    def klatka(self, u):
        """Warstwy od najogólniejszej; dokładniejsza mozaika wchodzi (przenikanie 0.6 poziomu) tam, gdzie ma kafle."""
        lat, lon, zoom = self.widok(u)
        out, _, geo = self.render_z(*self.moz[0], lat, lon, zoom)
        for z, im, ox, oy in self.moz[1:]:
            # v4: poziom z wchodzi już przy zoomie z-0.8 (pomniejszanie zamiast powiększania = ostro)
            if z > zoom + 0.8:
                continue
            ob, mk, g = self.render_z(z, im, ox, oy, lat, lon, zoom)
            if mk.mean() < 0.02:
                continue
            m = float(np.clip((zoom + 0.8 - z) / 0.4, 0, 1))
            out = out * (1 - mk * m) + ob * mk * m
            if m > 0.5:
                geo = g
        piny, trasy = self.nakladki(u, geo)
        return out, piny, trasy

    def nakladki(self, u, geo):
        x0, y0, s, z, ox, oy = geo
        ekr = lambda la, lo: ((px(la, lo, z)[0] - ox - x0) * s, (px(la, lo, z)[1] - oy - y0) * s)  # noqa: E731
        piny = []
        for t_on, la, lo, napis in self.piny:
            if u >= t_on:
                piny.append((*ekr(la, lo), napis, min(1.0, (u - t_on) / self.fade)))
        trasy = []
        for ta, tb, pkt in self.trasy:
            if u >= ta:
                trasy.append(([ekr(la, lo) for la, lo in pkt], min(1.0, (u - ta) / max(tb - ta, 1e-3))))
        return piny, trasy


def _ostrz(out):
    from scipy import ndimage
    b = ndimage.gaussian_filter(out, (1.2, 1.2, 0))
    return out + 0.6 * (out - b)


def odcinki_trasy(trasy):
    for pkt, f in trasy:                      # kreska rysuje się od pierwszego punktu
        dl = [math.dist(a, b) for a, b in zip(pkt, pkt[1:])]
        cel, pts = f * sum(dl), [pkt[0]]
        for (a, b), l in zip(zip(pkt, pkt[1:]), dl):
            if cel >= l:
                pts.append(b)
                cel -= l
            else:
                pts.append((a[0] + (b[0] - a[0]) * cel / max(l, 1e-6), a[1] + (b[1] - a[1]) * cel / max(l, 1e-6)))
                break
        # przerywana
        for (a, b) in zip(pts, pts[1:]):
            n = max(int(math.dist(a, b) / 22), 1)
            for k in range(n):
                if k % 2 == 0:
                    p0 = (a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n)
                    p1 = (a[0] + (b[0] - a[0]) * (k + 1) / n, a[1] + (b[1] - a[1]) * (k + 1) / n)
                    yield p0, p1


def rysuj_piny(out, piny, trasy=()):
    im = Image.fromarray(np.clip(_ostrz(out), 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    for p0, p1 in odcinki_trasy(trasy):
        d.line([p0, p1], fill=(178, 34, 34), width=9)
    f = ImageFont.truetype(FONT, 44)
    for x, y, napis, a in piny:
        r = 16 * (0.5 + 0.5 * a)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(178, 34, 34), outline=(255, 248, 235), width=5)
        if napis and a > 0.5:
            tw = f.getlength(napis)
            bx, by = x + 26, y - 34
            if bx + tw + 40 > W:
                bx = x - 26 - tw - 40
            d.rounded_rectangle([bx, by, bx + tw + 36, by + 66], radius=14, fill=(246, 238, 222))
            d.text((bx + 18, by + 6), napis, font=f, fill=(28, 36, 66))
    fz = ImageFont.truetype(FONT, 22)
    d.text((W - 230, H - 40), "© OpenStreetMap", font=fz, fill=(60, 50, 40))
    return np.asarray(im, np.float32)


_GAUSS = tuple(math.exp(-0.5 * (i / 1.2) ** 2) for i in range(-5, 6))
_GAUSS = tuple(w / sum(_GAUSS) for w in _GAUSS)
FS_OSTRZ = """#version 330
uniform sampler2D src, bazowa;
uniform ivec2 kierunek;
uniform float wagi[11];
out vec4 o;
void main(){
  ivec2 p = ivec2(gl_FragCoord.xy), n = textureSize(src, 0);
  vec3 b = vec3(0);
  for(int i=-5; i<=5; i++){
    ivec2 q = p + i*kierunek;
    q = max(q,-q-1);
    q = min(q,2*n-q-1);
    b += wagi[i+5] * texelFetch(src,q,0).rgb;
  }
  if(kierunek.y == 0){
    vec3 a = texelFetch(bazowa,p,0).rgb;
    b = floor(clamp((a+0.6*(a-b))*255.0 + 0.00005,0.0,255.0))/255.0;
  }
  o = vec4(b,1);
}"""

# Pillow interpolates from byte-valued texels in double precision. Store
# layers in 0..255 through the two float32 intermediates, as in Mapa.klatka.
FS_MOZAIKA_D = """#version 330
#extension GL_ARB_gpu_shader_fp64 : require
#extension GL_ARB_gpu_shader5 : require
uniform sampler2D src, poprzednia;
uniform dvec2 origin, step_px;
uniform float alfa;
uniform bool pierwsza;
out vec4 o;
dvec3 cubic(dvec3 a, dvec3 b, dvec3 c, dvec3 d, double t) {
    precise dvec3 v = b + t*((c-a) + t*(2.0lf*(a-b)+c-d + t*(-a+b-c+d)));
    return v;
}
dvec3 at(ivec2 p, ivec2 n) {
    return dvec3(round(texelFetch(src, clamp(p, ivec2(0), n-1), 0).rgb * 255.0));
}
dvec3 row(ivec2 p, ivec2 n, double t) {
    return cubic(at(p+ivec2(-1,0),n), at(p,n), at(p+ivec2(1,0),n), at(p+ivec2(2,0),n), t);
}
void main() {
    ivec2 n = textureSize(src,0);
    vec3 tlo = pierwsza ? vec3(0) : texelFetch(poprzednia,ivec2(gl_FragCoord.xy),0).rgb;
    precise dvec2 q = origin + dvec2(gl_FragCoord.xy)*step_px;
    if (any(lessThan(q,dvec2(0))) || any(greaterThanEqual(q,dvec2(n)))) {
        o = vec4(tlo,1);
        return;
    }
    dvec2 p = q - 0.5lf, d = fract(p);
    ivec2 i = ivec2(floor(p));
    int y0 = clamp(i.y-1,0,n.y-1);
    int y1 = clamp(i.y,0,n.y-1);
    int y2 = clamp(i.y+1,0,n.y-1);
    int y3 = clamp(i.y+2,0,n.y-1);
    dvec3 v = cubic(row(ivec2(i.x,y0),n,d.x), row(ivec2(i.x,y1),n,d.x),
                    row(ivec2(i.x,y2),n,d.x), row(ivec2(i.x,y3),n,d.x), d.y);
    vec3 ob = vec3(floor(clamp(v,0.0lf,255.0lf)));
    precise vec3 f = tlo*(1.0-alfa)+ob*alfa;
    o = vec4(f,1);
}"""

FS_OSTRZ_D = """#version 330
#extension GL_ARB_gpu_shader_fp64 : require
#extension GL_ARB_gpu_shader5 : require
uniform sampler2D src, bazowa;
uniform ivec2 kierunek;
uniform double wagi[11];
out vec4 o;
void main() {
    ivec2 p = ivec2(gl_FragCoord.xy), n = textureSize(src,0);
    dvec3 b = dvec3(0);
    for (int i=-5; i<=5; ++i) {
        ivec2 q = p+i*kierunek;
        q = max(q,-q-1);
        q = min(q,2*n-q-1);
        b += wagi[i+5]*dvec3(texelFetch(src,q,0).rgb);
    }
    vec3 wynik = vec3(b);
    if (kierunek.y == 0) {
        vec3 a = texelFetch(bazowa,p,0).rgb;
        precise vec3 ostre = a + 0.6*(a-wynik);
        wynik = floor(clamp(ostre,0.0,255.0))/255.0;
    }
    o = vec4(wynik,1);
}"""


# Drawn labels and OSM anti-aliasing are rounded to bytes in Pillow.
FS_MAPA_RGB8 = """#version 330
uniform sampler2D src;
uniform float skala;
out vec4 o;
void main() {
    vec3 rgb = texelFetch(src, ivec2(gl_FragCoord.xy), 0).rgb;
    o = vec4(floor(rgb*255.0 + 0.5)*skala, 1.0);
}"""


# Przecięcie każdego wiersza z obrysem kreski o szerokości 9 px.
FS_TRASA = """#version 330
uniform vec4 xs, ys;
out vec4 o;
void main(){
  vec2 p = floor(gl_FragCoord.xy);
  float lewa = 1e20, prawa = -1e20;
  for(int i=0; i<4; i++){
    int j = (i+1)%4;
    if(p.y < min(ys[i],ys[j]) || p.y > max(ys[i],ys[j])) continue;
    if(ys[i] == ys[j]){
      lewa = min(lewa,min(xs[i],xs[j]));
      prawa = max(prawa,max(xs[i],xs[j]));
    } else {
      float x = xs[i] + (p.y-ys[i])*((xs[j]-xs[i])/(ys[j]-ys[i]));
      lewa = min(lewa,x);
      prawa = max(prawa,x);
    }
  }
  float l = sign(lewa)*floor(abs(lewa)+0.5);
  float r = sign(prawa)*ceil(abs(prawa)-0.5);
  if(p.x < l || p.x > r) discard;
  o = vec4(vec3(178,34,34)/255.0,1);
}"""


@lru_cache(maxsize=32)
def _pinezka(w, h):
    im = Image.new("RGBA", (w + 1, h + 1))
    ImageDraw.Draw(im).ellipse((0, 0, w, h), fill=(178, 34, 34), outline=(255, 248, 235), width=5)
    return np.asarray(im, np.float32)


@lru_cache(maxsize=1)
def _font_pina():
    return ImageFont.truetype(FONT, 44)


@lru_cache(maxsize=64)
def _etykieta(napis, w, start):
    im = Image.new("RGBA", (w + 1, 67))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w, 66), radius=14, fill=(246, 238, 222))
    d.text(start, napis, font=_font_pina(), fill=(28, 36, 66))
    return np.asarray(im, np.float32)


@lru_cache(maxsize=1)
def _zrodlo():
    f = ImageFont.truetype(FONT, 22)
    im = Image.new("RGBA", (230, 40))
    ImageDraw.Draw(im).text((0, 0), "© OpenStreetMap", font=f, fill=(60, 50, 40))
    return np.asarray(im, np.float32)


def _pokrycie(poczatek, krok, n, ile):
    # Maska pełnych kafli ma 255 tam, gdzie środek próbki wpada w mozaikę.
    def pozycja(i):
        return poczatek + (i + 0.5) * krok

    return bisect_left(range(n), ile, key=pozycja) - bisect_left(range(n), 0, key=pozycja)


class GMapa:
    def __init__(self, mapa, k):
        self.mapa, self.k = mapa, k
        self.tekstury = {}

    def tekstura(self, i, im):
        if i not in self.tekstury:
            self.tekstury[i] = self.k.tekstura(im.tobytes(), im.size, 3, linear=False)
        return self.tekstury[i]

    def zwolnij(self):
        for tex in self.tekstury.values():
            tex.release()
        self.tekstury.clear()

    def rysuj_trasy(self, fbo, trasy):
        k = self.k
        try:
            for a, b in odcinki_trasy(trasy):
                x0, y0 = map(int, a)
                x1, y1 = map(int, b)
                d = math.hypot(x1 - x0, y1 - y0)
                if d:
                    dx = math.copysign(math.ceil(4 * abs(y1 - y0) / d - 0.5), y1 - y0)
                    dy = math.copysign(math.ceil(4 * abs(x1 - x0) / d - 0.5), x1 - x0)
                else:
                    dx = dy = 0
                xs = (x0 - dx, x1 - dx, x1 + dx, x0 + dx)
                ys = (y0 + dy, y1 + dy, y1 - dy, y0 - dy)
                x, y = max(0, int(min(xs))), max(0, int(min(ys)))
                w, h = min(W, int(max(xs)) + 1) - x, min(H, int(max(ys)) + 1) - y
                if w > 0 and h > 0:
                    fbo.scissor = (x, y, w, h)
                    k.przebieg(FS_TRASA, fbo, {}, xs=xs, ys=ys)
        finally:
            fbo.scissor = None

    def rysuj_piny(self, piny):
        sprite = []
        for x, y, napis, a in piny:
            r = 8 * (1 + a)
            xa, ya, xb, yb = int(x-r), int(y-r), int(x+r), int(y+r)
            sprite.append((_pinezka(xb-xa, yb-ya), xa, ya, 1.0, True))
            if napis and a > 0.5:
                tw = _font_pina().getlength(napis)
                bx = x + 26 if x + 26 + tw + 40 <= W else x - 26 - tw - 40
                by = y - 34
                xa, ya = round(bx), round(by)
                w = round(bx + tw + 36) - xa
                start = (bx + 18 - xa, by + 6 - ya)
                sprite.append((_etykieta(napis, w, start), xa, ya, 1.0, False))
        sprite.append((_zrodlo(), W - 230, H - 40, 1.0, True))
        self.k.rysuj_sprite(sprite)

    def rysuj(self, u):
        k, m = self.k, self.mapa
        lat, lon, zoom = m.widok(u)
        k.c.disable(k.mg.BLEND)
        k.c.blend_func = k.mg.SRC_ALPHA, k.mg.ONE_MINUS_SRC_ALPHA
        dokladna = k.ziarno_fp64 and "GL_ARB_gpu_shader5" in k.c.extensions
        bazowa, robocza = (k.t2, k.f2), (k.t1, k.f1)
        for i, (z, im, ox, oy) in enumerate(m.moz):
            if i and z > zoom + 0.8:
                continue
            cx, cy = px(lat, lon, z)
            skala = 2 ** (zoom - z)
            x, y = cx - ox - W / skala / 2, cy - oy - H / skala / 2
            krok = ((x + W / skala - x) / W, (y + H / skala - y) / H)
            if i and _pokrycie(x, krok[0], W, im.width) * _pokrycie(y, krok[1], H, im.height) < 0.02*W*H:
                continue
            alfa = min(max((zoom + 0.8 - z) / 0.4, 0), 1) if i else 1.0
            if not i or alfa > 0.5:
                geo = (x, y, skala, z, ox, oy)
            if alfa > 0:
                mozaika = self.tekstura(i, im)
                if dokladna:
                    k.przebieg(FS_MOZAIKA_D, robocza[1], {"src": mozaika, "poprzednia": bazowa[0]},
                              origin=(x, y), step_px=krok, alfa=alfa, pierwsza=i == 0)
                    bazowa, robocza = robocza, bazowa
                else:
                    k.extent(mozaika, k.f1, (x, y), krok, alfa, rgb8=True)
                    k.c.enable(k.mg.BLEND)
        k.c.disable(k.mg.BLEND)
        tex, fbo = k.bufor_mapy()
        shader = FS_OSTRZ_D if dokladna else FS_OSTRZ
        if not dokladna:
            bazowa, robocza = (k.t1, k.f1), (k.t2, k.f2)
        k.przebieg(shader, robocza[1], {"src": bazowa[0], "bazowa": bazowa[0]}, kierunek=(0, 1), wagi=_GAUSS)
        k.przebieg(shader, fbo, {"src": robocza[0], "bazowa": bazowa[0]}, kierunek=(1, 0), wagi=_GAUSS)
        piny, trasy = m.nakladki(u, geo)
        self.rysuj_trasy(fbo, trasy)
        self.rysuj_piny(piny)
        skala = 1.0 if "GL_ARB_gpu_shader5" in k.c.extensions else 1.0 / 255.0
        k.przebieg(FS_MAPA_RGB8, k.f1, {"src": tex}, skala=skala)
        return k.f1, k.t1


def mozaiki_auto(klatki, z_min=None, z_max=None, zapas=1.08):
    """Klatki [(lat, lon, zoom), ...] (trasa przelotu) -> mozaiki na KAŻDYM poziomie z po drodze (v4: ostra mapa).
    Dla poziomu z: prostokąt wokół środków widoku przy zoomie z-0.8..z+1.2 plus pół ekranu (przy zoomie z-0.8) * zapas."""
    zs = [k[2] for k in klatki]
    z_min = z_min or int(math.floor(min(zs)))
    z_max = z_max or int(math.ceil(max(zs) + 0.8))
    prob = []
    for a, b in zip(klatki, klatki[1:]):
        for f in np.linspace(0, 1, 40):
            prob.append(tuple(a[i] + (b[i] - a[i]) * f for i in range(3)))
    prob = prob or [tuple(klatki[0])]
    out = []
    for z in range(z_min, z_max + 1):
        c = [p for p in prob if z - 0.6 <= p[2] <= z + 0.7] or ([prob[0]] if z == z_min else [])
        if not c:
            continue
        zw = max(z - 0.4, min(p[2] for p in c)) if z > z_min else min(p[2] for p in c)
        hx = W / 2 / (256 * 2 ** zw) * 360 * zapas
        hy = hx * H / W / math.cos(math.radians(c[0][0]))
        out.append((z, min(p[0] for p in c) - hy, min(p[1] for p in c) - hx,
                    max(p[0] for p in c) + hy, max(p[1] for p in c) + hx))
    return out


def ile_kafli(moz):
    n = 0
    for z, la0, lo0, la1, lo1 in moz:
        xa, ya = px(la1, lo0, z)
        xb, yb = px(la0, lo1, z)
        n += (int(xb // 256) - int(xa // 256) + 1) * (int(yb // 256) - int(ya // 256) + 1)
    return n
