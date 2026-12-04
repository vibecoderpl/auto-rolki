"""Warstwy wchodzące na słowo (v4, 18.11): tło stoi długo, ruch jest w warstwach.

Element (dict) w ujęciu, lista `el`:
  typ: "karta" (papierowa karta z napisem) | "odbitka" (zdjęcie w białej ramce) | "kolko" | "kreski" | "linia" (kreska ręczna)
        | "licznik" (karta, na której liczba przewija się od `od` do `do_wart` w `dl_licz` s; `fmt` np. "{} bln $")
  na / do: słowo lektorki (albo "słowo#2", albo sekundy od początku głosu) -> silnik zamienia na `_na`, `_do` (s lokalnie)
  X, Y: środek na ekranie w chwili wejścia (px 1920×1080); dalej element jedzie z kamerą jak warstwa o głębi k
  karta: tekst, rozm, kat, tasma; odbitka: plik, szer, podpis (pismo ręczne), kat
  kolko: rx, ry, dl; kreski: ile, dl; linia: X1, Y1, dl, grub
  wejscie: "wpada" | "lewo" | "prawo" | "stempel";  wyjscie (gdy `do`): "wylatuje" | "znika"
"""
from fonty import sciezka as _font  # czcionki bez ścieżek Windows (render/fonty.py)
import math
import zlib
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import gpu as _G

W, H = 1920, 1080
SERIF_B = _font("georgiab.ttf")
SERIF = _font("georgia.ttf")
REKA = _font("segoepr.ttf")
CZERW = (178, 34, 34, 255)
PAP = (246, 238, 222)


def ease(u):
    u = min(max(u, 0.0), 1.0)
    return 1 - (1 - u) ** 3


def ease_back(u):
    u = min(max(u, 0.0), 1.0)
    c = 1.4
    return 1 + (c + 1) * (u - 1) ** 3 + c * (u - 1) ** 2


def _cien(im, pad=40, dx=10, dy=16, moc=0.45, blur=12):
    """RGBA -> RGBA z cieniem (większe płótno, środek bez zmian)."""
    w, h = im.size
    out = Image.new("RGBA", (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
    a = im.split()[3].point(lambda v: int(v * moc))
    c = Image.new("RGBA", im.size, (20, 14, 8, 0))
    c.putalpha(a)
    sh = Image.new("RGBA", out.size, (0, 0, 0, 0))
    sh.paste(c, (pad + dx, pad + dy))
    sh = sh.filter(ImageFilter.GaussianBlur(blur))
    out.alpha_composite(sh)
    out.alpha_composite(im, (pad, pad))
    return out


def _papier(w, h, seed, kolor=PAP):
    rng = np.random.default_rng(seed)
    a = np.ones((h, w, 3), np.float32) * np.array(kolor, np.float32)
    a += rng.normal(0, 4, (h, w, 1))
    a += np.asarray(Image.fromarray(rng.normal(128, 40, (h // 8 + 1, w // 8 + 1)).clip(0, 255).astype(np.uint8))
                    .resize((w, h), Image.BICUBIC), np.float32)[..., None] / 255 * 14 - 7
    return a


def _tasma(im, seed):
    rng = np.random.default_rng(seed + 5)
    w, h = im.size
    t = Image.new("RGBA", (int(w * 0.28) + 20, 46), (0, 0, 0, 0))
    ImageDraw.Draw(t).rectangle([0, 0, t.width, 45], fill=(236, 226, 196, 170))
    t = t.rotate(rng.uniform(-6, 6), expand=True, resample=Image.BICUBIC)
    out = Image.new("RGBA", (w, h + 30), (0, 0, 0, 0))
    out.alpha_composite(im, (0, 30))
    out.alpha_composite(t, ((w - t.width) // 2, 8))
    return out


@lru_cache(maxsize=64)
def karta_img(tekst, rozm=72, seed=1, tasma=True, kolor=(40, 34, 30), druga=None):
    """Papierowa karta z nierównym brzegiem. `druga` = mniejsza druga linia (tekst, rozm)."""
    f = ImageFont.truetype(SERIF_B, rozm)
    linie = [(tekst, f)]
    if druga:
        linie.append((druga[0], ImageFont.truetype(SERIF, druga[1])))
    bb = [l[1].getbbox(l[0]) for l in linie]
    tw = max(b[2] - b[0] for b in bb)
    th = sum(b[3] - b[1] for b in bb) + 18 * (len(linie) - 1)
    w, h = tw + 2 * int(rozm * 0.55), th + 2 * int(rozm * 0.4)
    rng = np.random.default_rng(seed)
    pap = Image.fromarray(np.clip(_papier(w, h, seed), 0, 255).astype(np.uint8)).convert("RGBA")
    # nierówny (darty) brzeg
    m = Image.new("L", (w, h), 0)
    pts = []
    for x in np.linspace(0, w, 24):
        pts.append((x, rng.uniform(0, 5)))
    for y in np.linspace(0, h, 8):
        pts.append((w - rng.uniform(0, 5), y))
    for x in np.linspace(w, 0, 24):
        pts.append((x, h - rng.uniform(0, 5)))
    for y in np.linspace(h, 0, 8):
        pts.append((rng.uniform(0, 5), y))
    ImageDraw.Draw(m).polygon(pts, fill=255)
    pap.putalpha(m)
    d = ImageDraw.Draw(pap)
    y = int(rozm * 0.4)
    for (t, fo), b in zip(linie, bb):
        lw = b[2] - b[0]
        d.text(((w - lw) / 2 - b[0], y - b[1]), t, font=fo, fill=kolor)
        y += b[3] - b[1] + 18
    if tasma:
        pap = _tasma(pap, seed)
    return _cien(pap)


@lru_cache(maxsize=32)
def odbitka_img(plik, szer=520, podpis=None, seed=2, tasma=False):
    f = Image.open(plik).convert("RGB")
    fh = int(szer * f.height / f.width)
    f = f.resize((szer, fh), Image.LANCZOS)
    a = np.asarray(f, np.float32)
    a = 0.85 * a + 0.15 * a.mean(-1, keepdims=True)          # lekko wyblakła odbitka
    a = a * np.array([1.0, 0.98, 0.93]) + np.array([6, 4, 0])
    f = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    r = max(14, szer // 28)
    dol = r + (int(szer * 0.12) if podpis else 0)
    im = Image.new("RGBA", (szer + 2 * r, fh + r + dol), (250, 248, 242, 255))
    im.paste(f, (r, r))
    if podpis:
        fo = ImageFont.truetype(REKA, max(22, int(szer * 0.06)))
        b = fo.getbbox(podpis)
        ImageDraw.Draw(im).text(((im.width - (b[2] - b[0])) / 2 - b[0], fh + r + (dol - (b[3] - b[1])) / 2 - b[1]),
                                podpis, font=fo, fill=(40, 40, 70))
    if tasma:
        im = _tasma(im, seed)
    return _cien(im, pad=50, dx=12, dy=20, blur=16)


def _nalep(out, im, cx, cy, alfa=1.0):
    a = np.asarray(im, np.float32)
    h_, w_ = a.shape[:2]
    x, y = int(round(cx - w_ / 2)), int(round(cy - h_ / 2))
    if isinstance(out, _G.Rek):          # render na GPU: sprite zapisany, nakłada go GPU (ta sama kolejność)
        out.dodaj(a, x, y, alfa)
        return
    xa, ya, xb, yb = max(x, 0), max(y, 0), min(x + w_, W), min(y + h_, H)
    if xb <= xa or yb <= ya:
        return
    p = a[ya - y:yb - y, xa - x:xb - x]
    al = p[..., 3:4] / 255 * alfa
    out[ya:yb, xa:xb] = p[..., :3] * al + out[ya:yb, xa:xb] * (1 - al)


def _sprite(e, tt=0.0):
    if e["typ"] == "licznik":
        u = ease((tt - e["_na"] - e.get("zwloka", 0.0)) / e.get("dl_licz", 1.5))
        v = int(round(e["od"] + (e["do_wart"] - e["od"]) * u))
        return karta_img(e.get("fmt", "{}").format(v).replace(",", " "), e.get("rozm", 72), e.get("seed", zlib.crc32(e["tekst"].encode()) % 97),
                         e.get("tasma", True), tuple(e.get("kolor", (40, 34, 30))), tuple(e["druga"]) if e.get("druga") else None)
    if e["typ"] == "karta":
        return karta_img(e["tekst"], e.get("rozm", 72), e.get("seed", zlib.crc32(e["tekst"].encode()) % 97), e.get("tasma", True),
                         tuple(e.get("kolor", (40, 34, 30))), tuple(e["druga"]) if e.get("druga") else None)
    return odbitka_img(str(e["plik"]), e.get("szer", 520), e.get("podpis"), e.get("seed", 2), e.get("tasma", False))


def _rysunek(e, u, s):
    """Kreska ręczna narysowana w ułamku u (0..1) -> (RGBA, środek względem X,Y)."""
    g = int(e.get("grub", 9) * s)
    rng = np.random.default_rng(e.get("seed", 3))
    if e["typ"] == "kolko":
        rx, ry = e["rx"] * s, e["ry"] * s
        n = 120
        ang = np.linspace(0, 2 * math.pi * 1.12, n)[: max(2, int(n * u))]
        drg = 1 + 0.04 * np.sin(ang * 3 + rng.uniform(0, 6))
        pts = [(rx * d * math.cos(a - 2.2) + rx + 20, ry * d * math.sin(a - 2.2) + ry + 20) for a, d in zip(ang, drg)]
        im = Image.new("RGBA", (int(2 * rx) + 40, int(2 * ry) + 40), (0, 0, 0, 0))
        ImageDraw.Draw(im).line(pts, fill=CZERW, width=g, joint="curve")
        return im, (0, 0)
    if e["typ"] == "kreski":
        n, h_ = e.get("ile", 4), e.get("wys", 90) * s
        krok = e.get("odstep", 34) * s
        im = Image.new("RGBA", (int(krok * (n + 1)) + 40, int(h_) + 40), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        ile = u * n
        for k in range(n):
            f = min(max(ile - k, 0), 1)
            if f <= 0:
                break
            x = 20 + k * krok + rng.uniform(-4, 4)
            d.line([(x, 20), (x + 6, 20 + h_ * f)], fill=CZERW, width=g)
        if e.get("przekresl") and u >= 1:
            d.line([(10, 20 + h_ * 0.7), (krok * n + 20, 20 + h_ * 0.25)], fill=CZERW, width=g)
        return im, (0, 0)
    # linia
    x1, y1 = (e["X1"] - e["X"]) * s, (e["Y1"] - e["Y"]) * s
    ox, oy = -min(0, x1) + 20, -min(0, y1) + 20
    im = Image.new("RGBA", (int(abs(x1)) + 40, int(abs(y1)) + 40), (0, 0, 0, 0))
    ImageDraw.Draw(im).line([(ox, oy), (ox + x1 * u, oy + y1 * u)], fill=CZERW, width=g)
    return im, (im.width / 2 - ox, im.height / 2 - oy)


def rysuj(out, elementy, tt, kam=None, kam_e=None):
    """Nakłada elementy na klatkę. kam(t)->(s, tx, ty, KOT) kamera tła (None = tło płaskie, element lekko dryfuje)."""
    for n, e in enumerate(elementy):
        t0 = e["_na"]
        if tt < t0:
            continue
        t_do = e.get("_do")
        dl_out = 0.45
        if t_do is not None and tt >= t_do + dl_out:
            continue
        X, Y, k = e["X"], e["Y"], e.get("k", 1.12)
        sk = 1.0
        if kam is not None:
            s0, tx0, ty0, KOT = kam(k, t0)
            s1, tx1, ty1, _ = kam(k, tt)
            px_, py_ = (X - tx0) / s0 + KOT[0], (Y - ty0) / s0 + KOT[1]
            X, Y, sk = (px_ - KOT[0]) * s1 + tx1, (py_ - KOT[1]) * s1 + ty1, s1 / s0
        ph = n * 1.7
        if kam is None:                                       # tło płaskie: powolny dryf
            X += 10 * math.sin(0.35 * tt + ph)
            Y += 6 * math.sin(0.27 * tt + ph * 0.6)
        u = (tt - t0) / e.get("dl_wej", 0.5)
        alfa, kat, dx, dy, skala = 1.0, e.get("kat", 0.0), 0.0, 0.0, 1.0
        rys = e["typ"] in ("kolko", "kreski", "linia")
        if not rys:
            kat += 0.5 * math.sin(0.8 * tt + ph)
            dy += 3 * math.sin(0.6 * tt + ph)
            wej = e.get("wejscie", "wpada")
            if u < 1:
                if wej == "wpada":
                    v = ease_back(u)
                    dy += -160 * (1 - v)
                    kat += 9 * (1 - v)
                    alfa = min(1.0, u * 2.5)
                elif wej in ("lewo", "prawo"):
                    v = ease(u)
                    dx += (-1 if wej == "lewo" else 1) * 1300 * (1 - v)
                    kat += (-8 if wej == "lewo" else 8) * (1 - v)
                else:                                          # stempel
                    v = ease(u)
                    skala = 1.0 + 0.35 * (1 - v)
                    alfa = min(1.0, u * 3)
        if t_do is not None and tt >= t_do:
            w = (tt - t_do) / dl_out
            if e.get("wyjscie", "wylatuje") == "wylatuje" and not rys:
                kier = e.get("kier", 1 if X > W / 2 else -1)
                dx += kier * 1500 * w * w
                kat += -kier * 14 * w
            else:
                alfa *= 1 - w
        if rys:
            v = min(max((tt - t0) / e.get("dl", 0.6), 0), 1)
            im, (ox, oy) = _rysunek(e, v, sk)
            alfa *= 0.92
            _nalep(out, im, X + ox + dx, Y + oy + dy, alfa)
            continue
        im = _sprite(e, tt)
        s = sk * skala * e.get("skala", 1.0)
        if abs(s - 1) > 0.01:
            im = im.resize((max(int(im.width * s), 1), max(int(im.height * s), 1)), Image.BICUBIC)
        if abs(kat) > 0.05:
            im = im.rotate(kat, resample=Image.BICUBIC, expand=True)
        _nalep(out, im, X + dx, Y + dy, alfa)
    return out
