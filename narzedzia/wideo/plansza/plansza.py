"""Plansza kanału (proces wideo W11: jeden plan czasów -> dźwięk i obraz).

start : pusta plakietka, napis z nazwą kanału (MARKA_NAPIS) wpisuje się litera po literze (klik klawisza na każdą literę,
        w tej samej klatce). Wariant „mysz” (domyślny): plakietka znika, kursor myszki jedzie na przycisk play
        na środku, wcisk i puszczenie (dźwięk w tej samej klatce), film się rozjaśnia i rusza.
        Wariant „boom”: przerwa ok. 1 s, boom + „przedstawia”, cięcie w pierwsze ujęcie filmu.
koniec: plakietka składa się na nuty pianina (awatar, „Vibe”, „Coder”, kwadrat), potem wyciemnienie.

Użycie (podgląd do oceny):
  python plansza.py start  <tlo.png> <folder_wyjscia> [--film film.mp4]        # tło = pierwsza klatka filmu bez napisów
  python plansza.py koniec <tlo.png> <folder_wyjscia> [--film film.mp4 --od s] # tło = ostatnia klatka filmu
Wynik: plan-<rola>.json, <rola>.wav (48 kHz), <rola>-podglad.mp4 (h264_amf, GPU).
"""
import argparse
import json
import os
import subprocess
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

AQ = Path(__file__).resolve().parent
# Twoja marka: folder MARKA_DIR z czcionka.ttf, awatar.jpg i dzwiek/ (repo nie zawiera żadnej marki).
MARKA = Path(os.environ.get("MARKA_DIR", AQ / "marka"))
DZ = MARKA / "dzwiek"
FONT = str(MARKA / "czcionka.ttf")
AVA = MARKA / "awatar.jpg"
_brak = [str(x) for x in (Path(FONT), AVA, DZ) if not x.exists()]
if _brak:
    raise SystemExit("Plansza potrzebuje Twojej marki w MARKA_DIR (czcionka.ttf, awatar.jpg, dzwiek/). Brak: " + ", ".join(_brak))
W, H, FPS, SR = 1920, 1080, 25, 48000
SK, SS = 2.3, 2                      # skala plakietki względem TikToka, supersampling
NAPIS = os.environ.get("MARKA_NAPIS", "Twój Kanał")
CX, CY = W // 2, H // 2 - 50
DZW = {"klik": DZ / "proby-7", "boom": DZ / "wydluzone" / "boom2.mp3", "pianino": DZ / "wydluzone" / "B2-ciete.mp3",
       "mysz": DZ / "proby-8" / "M1.mp3"}  # M1: najczystsza (wcisk 65 ms, puszczenie 295 ms, szum -79 dB)
NUTY_B2 = (0.015, 0.265, 0.515, 0.765)  # początki nut w B2 po wycięciu szumu sprzed 1. nuty, ostatnia długa
KLAWISZE = "A"                          # zestaw klawiszy z dzwiek/proby-7 (A miękka mech., B laptop, C maszyna)
WARIANT = "mysz"                        # start: "mysz" (kursor klika play) albo "boom"
PX, PY, PR = W // 2, H // 2, 92        # przycisk play: środek, promień


def kl(t):
    """Czas na granicy klatki: dźwięk i obraz w tej samej klatce."""
    return round(t * FPS) / FPS


def ease(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def ease_back(x):
    x = min(max(x, 0.0), 1.0)
    c = 1.7
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2


# ------------------------------------------------------------------ plan czasów
def plan_start():
    t = 0.48
    odst = [0.12, 0.10, 0.13, 0.11, 0.17, 0.11, 0.10, 0.12, 0.11]   # ludzkie tempo pisania
    # tylko czyste próbki (jedno uderzenie, niski szum; pomiar 23.11)
    klawisze = {"A": ["A1", "A3", "A4", "A2"], "C": ["C1", "C4", "C1", "C4"]}.get(KLAWISZE, [f"{KLAWISZE}{n}" for n in (1, 3, 4, 2)])
    litery = []
    for i, ch in enumerate(NAPIS):
        litery.append({"t": kl(t), "znak": ch, "dzwiek": f"{KLAWISZE}sp" if ch == " " else klawisze[i % 4]})
        if i < len(odst):
            t += odst[i]
    if WARIANT == "mysz":
        znik = kl(litery[-1]["t"] + 1.6)            # napis stoi 1,6 s w ciszy (kursor mruga), potem znika (właściciel 23.11)
        mysz_in = kl(znik + 0.28 + 1.0)             # sekunda przerwy po zniknięciu napisu (właściciel 23.11)
        doj = kl(mysz_in + 2.0)                     # kursor powoli wjeżdża na przycisk (2,5x wolniej niż v1)
        wcisk = kl(doj + 0.2)
        puszcz = kl(wcisk + 0.12)                   # 3 klatki: wcisk -> puszczenie, film rusza
        ciecie = kl(puszcz + 0.24)
        return {"rola": "start", "wariant": "mysz", "fps": FPS, "pojawienie": [0.0, 0.28], "litery": litery,
                "znikanie": [znik, kl(znik + 0.28)], "play": [kl(znik + 0.12), kl(znik + 0.36)],
                "mysz": [mysz_in, doj], "wcisk": wcisk, "puszczenie": puszcz, "rozjasnienie": [puszcz, ciecie],
                "ciecie": ciecie, "dlugosc": ciecie}
    boom = kl(litery[-1]["t"] + 1.0)
    ciecie = kl(boom + 1.8)
    return {"rola": "start", "wariant": "boom", "fps": FPS, "pojawienie": [0.0, 0.28], "litery": litery,
            "boom": boom, "przedstawia": boom, "ciecie": ciecie, "dlugosc": ciecie}


def plan_koniec():
    p0 = 0.40
    nuty = [kl(p0 + x) for x in NUTY_B2]
    return {"rola": "koniec", "fps": FPS, "pianino_start": p0, "nuty": nuty,
            "kroki": ["awatar", "Vibe", "Coder", "kwadrat"],
            "wyciemnienie": [kl(nuty[-1] + 2.6), kl(nuty[-1] + 4.0)], "dlugosc": kl(nuty[-1] + 4.0)}


# ------------------------------------------------------------------ plakietka
class Plakietka:
    def __init__(self):
        s = SK * SS
        self.s = s
        self.h = int(116 * s)
        self.f = ImageFont.truetype(FONT, int(38 * s))
        self.sp = int(0.06 * 38 * s)
        self.tw = sum(self.f.getlength(c) + self.sp for c in NAPIS)
        self.sq = int(22 * s)
        self.w = int(self.h + self.tw + 18 * s + self.sq + 30 * s)
        self.b = int(4 * s)
        self.av = int(84 * s)
        self.ax, self.ay = self.b + int(8 * s), (self.h - int(84 * s)) // 2
        self.ring = int(3 * s)
        self.ava = Image.open(AVA).convert("RGB").resize((self.av, self.av), Image.LANCZOS)
        self.ava_m = Image.new("L", (self.av, self.av), 0)
        ImageDraw.Draw(self.ava_m).ellipse([0, 0, self.av - 1, self.av - 1], fill=255)
        self.xt = self.ax + self.av + int(18 * s)
        pelna = self.rysuj(znaki=len(NAPIS), kursor=1.0)
        al = pelna[..., 3]
        a = cv2.GaussianBlur(al, (0, 0), 16) * (1 - al)                  # poświata tylko na zewnątrz krawędzi
        a = a / max(a.max(), 1e-6)
        self.blask = np.dstack([a * 1.0, a * 0.95, a * 0.35])           # BGR cyjan

    def x_po(self, n):
        return self.xt + sum(self.f.getlength(c) + self.sp for c in NAPIS[:n])

    def rysuj(self, skorupa=1.0, awatar=1.0, znaki=0, od=0, kursor=0.0, kursor_n=None, tekst_alfa=1.0):
        s = self.s
        im = Image.new("RGBA", (self.w, self.h), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        if skorupa > 0:
            a = int(255 * skorupa)
            d.rounded_rectangle([0, 0, self.w - 1, self.h - 1], radius=self.h // 2,
                                fill=(14, 20, 28, a), outline=(225, 250, 255, a), width=self.b)
        if awatar > 0:
            a = int(255 * awatar)
            d.ellipse([self.ax - self.ring, self.ay - self.ring, self.ax + self.av + self.ring, self.ay + self.av + self.ring],
                      fill=(90, 242, 255, a))
            im.paste(self.ava, (self.ax, self.ay), self.ava_m.point(lambda v: int(v * awatar)))
        x = self.xt
        for i, c in enumerate(NAPIS[:znaki]):
            if i >= od:
                d.text((x, self.h // 2), c, font=self.f, fill=(240, 252, 255, int(255 * tekst_alfa)), anchor="lm")
            x += self.f.getlength(c) + self.sp
        if kursor > 0:
            n = len(NAPIS) if kursor_n is None else kursor_n
            kx, ky = int(self.x_po(n) + 18 * s - self.sp), (self.h - self.sq) // 2
            d.rectangle([kx, ky, kx + self.sq, ky + self.sq], fill=(90, 242, 255, int(255 * kursor)))
        im = im.resize((self.w // SS, self.h // SS), Image.LANCZOS)
        a = np.asarray(im).astype(np.float32) / 255.0
        return np.dstack([a[..., 2], a[..., 1], a[..., 0], a[..., 3]])


def _rgba_bgr(im):
    a = np.asarray(im).astype(np.float32) / 255.0
    return np.dstack([a[..., 2], a[..., 1], a[..., 0], a[..., 3]])


def przycisk_play(hover):
    """Okrągły przycisk play w stylu plakietki (ciemne wnętrze, jasny obrys); hover = obrys i trójkąt cyjan."""
    s = 4
    r = PR * s
    pad = 10 * s
    im = Image.new("RGBA", (2 * (r + pad), 2 * (r + pad)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = r + pad
    obrys = (90, 242, 255, 255) if hover else (225, 250, 255, 255)
    d.ellipse([c - r, c - r, c + r, c + r], fill=(14, 20, 28, 205), outline=obrys, width=int(4.5 * s))
    t = r * 0.42
    tri = [(c - t * 0.62, c - t), (c - t * 0.62, c + t), (c + t * 1.05, c)]
    d.polygon(tri, fill=(90, 242, 255, 255) if hover else (240, 252, 255, 255))
    im = im.resize((im.width // s, im.height // s), Image.LANCZOS)
    return _rgba_bgr(im)


def kursor_myszy():
    """Klasyczna strzałka kursora (biała, czarny obrys, cień). Zwraca (rgba, przesunięcie grotu w px)."""
    s, u, pad = 4, 3.5, 14
    P = [(0, 0), (0, 16.5), (4.3, 12.6), (7.0, 18.8), (9.4, 17.8), (6.7, 11.7), (12, 11.7)]
    wym = (int((12 * u + 2 * pad) * s), int((19 * u + 2 * pad) * s))
    pts = [((x * u + pad) * s, (y * u + pad) * s) for x, y in P]
    ksz = Image.new("L", wym, 0)
    ImageDraw.Draw(ksz).polygon(pts, fill=255)
    cien = np.asarray(ksz.resize((wym[0] // s, wym[1] // s), Image.LANCZOS)).astype(np.float32) / 255.0
    cien = np.roll(np.roll(cv2.GaussianBlur(cien, (0, 0), 3), 4, 0), 3, 1) * 0.45
    im = Image.new("RGBA", wym, (0, 0, 0, 0))
    ImageDraw.Draw(im).polygon(pts, fill=(255, 255, 255, 255), outline=(10, 10, 10, 255), width=int(1.6 * s))
    el = _rgba_bgr(im.resize((wym[0] // s, wym[1] // s), Image.LANCZOS))
    a = el[..., 3]
    out = np.zeros_like(el)
    out[..., 3] = a + cien * (1 - a)
    out[..., :3] = el[..., :3] * (a / np.maximum(out[..., 3], 1e-6))[..., None]
    return out, (pad, pad)


def naloz_xy(klatka, el, x0, y0, alfa=1.0):
    """Nakłada element lewym górnym rogiem w (x0, y0), z przycięciem do kadru."""
    if alfa <= 0.002:
        return
    h, w = el.shape[:2]
    x0, y0 = int(round(x0)), int(round(y0))
    ax, ay, bx, by = max(x0, 0), max(y0, 0), min(x0 + w, W), min(y0 + h, H)
    if ax >= bx or ay >= by:
        return
    e = el[ay - y0:by - y0, ax - x0:bx - x0]
    roi = klatka[ay:by, ax:bx]
    a = e[..., 3:4] * alfa
    roi[:] = roi * (1 - a) + e[..., :3] * a


def tekst_rgba(txt, size, kolor=(200, 235, 245)):
    f = ImageFont.truetype(FONT, size)
    bb = f.getbbox(txt)
    im = Image.new("RGBA", (bb[2] - bb[0] + 40, bb[3] - bb[1] + 40), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((20 - bb[0], 20 - bb[1]), txt, font=f, fill=kolor + (255,))
    a = np.asarray(im).astype(np.float32) / 255.0
    return np.dstack([a[..., 2], a[..., 1], a[..., 0], a[..., 3]])


def naloz(klatka, el, cx, cy, skala=1.0, alfa=1.0):
    if alfa <= 0.002:
        return
    if abs(skala - 1.0) > 1e-4:
        el = cv2.resize(el, None, fx=skala, fy=skala, interpolation=cv2.INTER_LINEAR)
    h, w = el.shape[:2]
    x0, y0 = int(round(cx - w / 2)), int(round(cy - h / 2))
    roi = klatka[y0:y0 + h, x0:x0 + w]
    a = el[..., 3:4] * alfa
    roi[:] = roi * (1 - a) + el[..., :3] * a


def dodaj_blask(klatka, pl, cx, cy, skala, moc):
    if moc <= 0.003:
        return
    g = cv2.resize(pl.blask, None, fx=skala, fy=skala) if abs(skala - 1) > 1e-4 else pl.blask
    h, w = g.shape[:2]
    x0, y0 = int(round(cx - w / 2)), int(round(cy - h / 2))
    klatka[y0:y0 + h, x0:x0 + w] += g * moc


def kamera(tlo, zoom, ciemno):
    M = cv2.getRotationMatrix2D((W / 2, H / 2), 0, zoom)
    k = cv2.warpAffine(tlo, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    if ciemno > 0:
        yy, xx = np.mgrid[0:H, 0:W]
        vig = 1 - 0.35 * (((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
        k = k * (1 - ciemno * (1.15 - 0.3 * vig))[..., None]
    return k


# ------------------------------------------------------------------ dźwięk
def wczytaj(f, ss=None, t=None):
    cmd = ["ffmpeg", "-v", "error"] + (["-ss", str(ss)] if ss is not None else []) + (["-t", str(t)] if t else [])
    raw = subprocess.run(cmd + ["-i", str(f), "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).astype(np.float64)


def poczatek(x, prog=0.3):
    e = np.abs(x).max(1)
    return int(np.argmax(e > prog * e.max()))


def wstaw(out, x, t, przes=0):
    p = int(round(t * SR)) - przes
    if p < 0:
        x, p = x[-p:], 0
    n = min(len(x), len(out) - p)
    out[p:p + n] += x[:n]


def audio_start(plan, dl):
    out = np.zeros((int(dl * SR), 2))
    rng = np.random.default_rng(3)
    for L in plan["litery"]:
        x = wczytaj(DZW["klik"] / f"{L['dzwiek']}.mp3")
        i0 = max(0, poczatek(x, 0.6 if L["dzwiek"].endswith("sp") else 0.3) - int(0.004 * SR))
        x = x[i0:i0 + int(0.13 * SR)].copy()          # sam wcisk, bez odbicia klawisza
        f = int(0.035 * SR)
        x[-f:] *= np.linspace(1, 0, f)[:, None]
        x *= 10 ** ((-12 + rng.uniform(-1.5, 1.5)) / 20) / np.abs(x).max()
        wstaw(out, x, L["t"], int(0.004 * SR))
    if plan.get("wariant") == "mysz":
        m = wczytaj(DZW["mysz"])
        e = np.abs(m).max(1)
        polowa = int(0.18 * SR)                     # wcisk w 1. części próbki, puszczenie w 2.
        skala = 10 ** (-9 / 20) / e.max()
        for t, a, b in ((plan["wcisk"], 0, polowa), (plan["puszczenie"], polowa, len(m))):
            seg = e[a:b]
            i0 = a + int(np.argmax(seg > 0.05 * seg.max())) - int(0.002 * SR)
            x = m[i0:i0 + int(0.12 * SR)].copy()
            f = int(0.03 * SR)
            x[-f:] *= np.linspace(1, 0, f)[:, None]
            x[:int(0.002 * SR)] *= np.linspace(0, 1, int(0.002 * SR))[:, None]
            wstaw(out, x * skala, t, int(0.002 * SR))
        return out
    b = wczytaj(DZW["boom"])
    b *= 10 ** (-1 / 20) / np.abs(b).max()
    env = np.ones(len(b))
    t_b = (np.arange(len(b)) - poczatek(b)) / SR + plan["boom"]
    env[t_b > plan["ciecie"]] = np.clip(1 - (t_b[t_b > plan["ciecie"]] - plan["ciecie"]) / 2.0, 0, 1) * 0.55
    wstaw(out, b * env[:, None], plan["boom"], poczatek(b))
    return out


def audio_koniec(plan, dl):
    out = np.zeros((int(dl * SR), 2))
    p = wczytaj(DZW["pianino"])
    p *= 10 ** (-1 / 20) / np.abs(p).max()
    wstaw(out, p, plan["pianino_start"])
    w0, w1 = plan["wyciemnienie"]
    t = np.arange(len(out)) / SR
    out *= np.clip(1 - (t - w0) / (w1 - w0 + 0.6), 0, 1)[:, None] ** 0.7
    return out


# ------------------------------------------------------------------ obraz
def klatki_start(plan, tlo, pl):
    prz = tekst_rgba("przedstawia", 72)
    yp = CY + pl.h // SS // 2 + 72
    for i in range(int(round(plan["dlugosc"] * FPS))):
        t = i / FPS
        c0 = plan["ciecie"] - 0.24
        wyj = ease((t - c0) / 0.24)                                       # znikanie planszy przed cięciem
        zoom = 1.0 + 0.06 * (1 - ease(t / plan["ciecie"]))                # kamera dojeżdża do kadru filmu
        kick = np.exp(-(t - plan["boom"]) / 0.25) if t >= plan["boom"] else 0.0
        k = kamera(tlo, zoom + 0.012 * kick, 0.5 * (1 - wyj))
        n = sum(1 for L in plan["litery"] if L["t"] <= t + 1e-6)
        if t < plan["litery"][0]["t"] or n < len(NAPIS):
            kurs = 1.0
        elif t < plan["boom"]:
            kurs = 1.0 if ((t - plan["litery"][-1]["t"]) % 0.5) < 0.25 else 0.15
        else:
            kurs = 1.0
        p0, p1 = plan["pojawienie"]
        a = ease((t - p0) / (p1 - p0)) * (1 - wyj)
        sk = (0.9 + 0.1 * ease((t - p0) / (p1 - p0))) * (1 + 0.035 * kick)
        el = pl.rysuj(znaki=n, kursor=kurs, kursor_n=n)
        naloz(k, el, CX, CY, sk, a)
        dodaj_blask(k, pl, CX, CY, sk, 0.7 * kick * (1 - wyj))
        if t >= plan["przedstawia"]:
            ap = ease((t - plan["przedstawia"]) / 0.2)
            naloz(k, prz, CX, yp + 14 * (1 - ap), 1.0, ap * (1 - wyj))
        yield np.clip(k * 255, 0, 255).astype(np.uint8)


def sciezka_myszy(u):
    """Tor grotu kursora: wjeżdża zza prawego dolnego rogu łukiem na przycisk (u = 0..1)."""
    p0, p1, p2, p3 = (np.array(v, float) for v in ((W * 0.88, H * 1.04), (W * 0.72, H * 0.72),
                                                     (PX + 150, PY + 40), (PX + 8, PY + 10)))
    return (1 - u) ** 3 * p0 + 3 * (1 - u) ** 2 * u * p1 + 3 * (1 - u) * u ** 2 * p2 + u ** 3 * p3


def klatki_start_mysz(plan, tlo, pl):
    play_n, play_h = przycisk_play(False), przycisk_play(True)
    kur, (gx, gy) = kursor_myszy()
    kur_w = cv2.resize(kur, None, fx=0.9, fy=0.9, interpolation=cv2.INTER_AREA)   # kursor przy wcisku
    yy, xx = np.mgrid[0:play_n.shape[0], 0:play_n.shape[1]]
    m0, m1 = plan["mysz"]
    z0, z1 = plan["znikanie"]
    q0, q1 = plan["play"]
    r0, r1 = plan["rozjasnienie"]
    wc, pu = plan["wcisk"], plan["puszczenie"]
    # chwila, w której grot wjeżdża na przycisk (podświetlenie)
    t_hover = next((m0 + (m1 - m0) * u for u in np.linspace(0, 1, 400)
                    if np.hypot(*(sciezka_myszy(ease(u)) - (PX, PY))) < PR), m1)
    for i in range(int(round(plan["dlugosc"] * FPS))):
        t = i / FPS
        zoom = 1.0 + 0.06 * (1 - ease(t / plan["ciecie"]))                # kamera dojeżdża do kadru filmu
        d = 1 / FPS                                                        # zmiana widać już w klatce puszczenia
        k = kamera(tlo, zoom, 0.5 * (1 - ease((t - r0 + d) / (r1 - r0 + d))))
        # plakietka: wpisywanie, mruganie kursora, znikanie
        n = sum(1 for L in plan["litery"] if L["t"] <= t + 1e-6)
        kurs = 1.0 if (n < len(NAPIS) or ((t - plan["litery"][-1]["t"]) % 0.5) < 0.25) else 0.15
        p0, p1 = plan["pojawienie"]
        wej, wyj = ease((t - p0) / (p1 - p0)), ease((t - z0) / (z1 - z0))
        if wyj < 1:
            naloz(k, pl.rysuj(znaki=n, kursor=kurs, kursor_n=n), CX, CY,
                  (0.9 + 0.1 * wej) * (1 - 0.06 * wyj), wej * (1 - wyj))
        # przycisk play
        if t >= q0:
            a = ease((t - q0) / (q1 - q0))
            hv = ease((t - t_hover) / 0.12) if t >= t_hover else 0.0
            sk = 0.9 + 0.1 * a
            if t >= wc:
                sk = 0.92
            if t >= pu:
                u = ease((t - pu + d) / (r1 - pu + d))
                sk, a = 0.92 + 0.38 * u, a * (1 - u)
            el = play_n * (1 - hv) + play_h * hv
            naloz(k, el, PX, PY, sk, a)
            if hv > 0 and a > 0:                                             # cyjanowa poświata przy najechaniu
                r = np.hypot(xx - play_n.shape[1] / 2, yy - play_n.shape[0] / 2) / sk
                g = np.clip(1 - np.abs(r - PR) / 14, 0, 1) ** 2 * 0.35 * hv * a
                h2, w2 = g.shape
                k[PY - h2 // 2:PY - h2 // 2 + h2, PX - w2 // 2:PX - w2 // 2 + w2] += \
                    g[..., None] * np.array([1.0, 0.95, 0.35])
        # kursor myszy
        if t >= m0:
            gpos = sciezka_myszy(ease((t - m0) / (m1 - m0)))
            a = ease((t - m0) / 0.12) * (1 - ease((t - pu - 0.04) / 0.2))
            el, sc = (kur_w, 0.9) if wc <= t < pu else (kur, 1.0)
            naloz_xy(k, el, gpos[0] - gx * sc, gpos[1] - gy * sc, a)
        yield np.clip(k * 255, 0, 255).astype(np.uint8)


def klatki_koniec(plan, tlo, pl):
    n1, n2, n3, n4 = plan["nuty"]
    w0, w1 = plan["wyciemnienie"]
    for i in range(int(round(plan["dlugosc"] * FPS))):
        t = i / FPS
        k = kamera(tlo, 1.0 + 0.05 * ease(t / plan["dlugosc"]), 0.45 * ease(t / n1))
        kick = np.exp(-(t - n4) / 0.5) if t >= n4 else 0.0
        a1 = ease((t - n1) / 0.12)
        skor = ease(t / n1)                                              # znaczek wyłania się przed 1. nutą
        sk = (0.96 + 0.04 * ease_back((t - n1) / 0.22) if t >= n1 else 0.9 + 0.06 * ease(t / n1)) * (1 + 0.03 * kick)
        znaki = 4 if t >= n2 else 0
        if t >= n3:
            znaki = len(NAPIS)
        ta = ease((t - (n3 if t >= n3 else n2)) / 0.1)
        el_bazowy = pl.rysuj(skorupa=skor, awatar=a1, znaki=4 if t >= n3 else 0, kursor=0)
        naloz(k, el_bazowy, CX, CY, sk, 1.0)
        if znaki:
            od = 4 if t >= n3 else 0
            el_t = pl.rysuj(skorupa=0, awatar=0, znaki=znaki, od=od, tekst_alfa=1.0,
                            kursor=ease((t - n4) / 0.06) if t >= n4 else 0)
            naloz(k, el_t, CX, CY, sk, ta if t < n4 else 1.0)
        dodaj_blask(k, pl, CX, CY, sk, 0.6 * kick)
        k *= 1 - ease((t - w0) / (w1 - w0))
        yield np.clip(k * 255, 0, 255).astype(np.uint8)


def klatki_filmu(f, ss, t):
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", str(ss), "-t", str(t), "-i", str(f),
                          "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-"], stdout=subprocess.PIPE)
    while True:
        b = p.stdout.read(W * H * 3)
        if len(b) < W * H * 3:
            break
        yield np.frombuffer(b, np.uint8).reshape(H, W, 3)


def zapisz(klatki, audio, wyj):
    wav = str(wyj.with_suffix(".wav"))
    a = np.clip(audio, -1, 1)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f64le", "-ar", str(SR), "-ac", "2", "-i", "-",
                    "-c:a", "pcm_s16le", wav], input=a.astype(np.float64).tobytes(), check=True)
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-i", wav, "-c:v", "h264_amf", "-quality", "quality",
                          "-rc", "cqp", "-qp_i", "16", "-qp_p", "18", "-pix_fmt", "yuv420p",
                          "-c:a", "aac", "-b:a", "256k", "-shortest", str(wyj)], stdin=subprocess.PIPE)
    for k in klatki:
        p.stdin.write(k.tobytes())
    p.stdin.close()
    p.wait()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rola", choices=["start", "koniec"])
    ap.add_argument("tlo")
    ap.add_argument("wyjscie")
    ap.add_argument("--film")
    ap.add_argument("--od", type=float, default=0.0)
    ap.add_argument("--ile", type=float, default=4.4)
    ap.add_argument("--klawisze", default="A")
    ap.add_argument("--nazwa")
    ap.add_argument("--wariant", default="mysz", choices=["mysz", "boom"])
    a = ap.parse_args()
    out = Path(a.wyjscie)
    out.mkdir(parents=True, exist_ok=True)
    global KLAWISZE, WARIANT
    KLAWISZE, WARIANT = a.klawisze, a.wariant
    nazwa = a.nazwa or a.rola
    tlo = cv2.imread(a.tlo).astype(np.float32) / 255.0
    pl = Plakietka()
    plan = plan_start() if a.rola == "start" else plan_koniec()
    (out / f"plan-{nazwa}.json").write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")
    if a.rola == "start":
        dl = plan["dlugosc"] + (a.ile if a.film else 1.5)
        audio = audio_start(plan, dl)
        if a.film:
            wstaw(audio, wczytaj(a.film, a.od, a.ile), plan["ciecie"])
        klatki = (klatki_start_mysz if plan.get("wariant") == "mysz" else klatki_start)(plan, tlo, pl)
        if a.film:
            import itertools
            klatki = itertools.chain(klatki, klatki_filmu(a.film, a.od, a.ile))
    else:
        przed = a.ile if a.film else 0.0
        dl = przed + plan["dlugosc"]
        audio = np.zeros((int(dl * SR), 2))
        if a.film:
            wstaw(audio, wczytaj(a.film, a.od, przed), 0.0)
        wstaw(audio, audio_koniec(plan, plan["dlugosc"]), przed)
        klatki = klatki_koniec(plan, tlo, pl)
        if a.film:
            import itertools
            klatki = itertools.chain(klatki_filmu(a.film, a.od, przed), klatki)
    zapisz(klatki, audio, out / f"{nazwa}-podglad.mp4")
    print("gotowe:", out / f"{nazwa}-podglad.mp4", "plan:", json.dumps({k: plan[k] for k in plan if k not in ("litery",)}))


if __name__ == "__main__":
    main()
