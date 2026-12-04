"""Silnik montażu rozdziału (styl 1, 16:9, 25 kl./s). Wzór: zatwierdzony test-styl-1/montaz.py + kamera 2.5D z Bajkonuru.

Rozdział opisuje lista scen (dict) w rozdz-<r>/sceny_r<r>.py:
  typ: "foto" | "biurko" | "biurko_ab" | "ilustracja" | "cytat"
  tlo, przod (pliki w warstwy/), k_tlo, k_przod, K (opcjonalna mapa: "biurko"), kam (fx, fy, jx, jy, Z1, m)
  postac: {poza, X, Y, skala, od, lustro, wejscie: None|"idzie"|"wychodzi", X0, potem: [(t, poza, lustro)], dymek: (tekst, t)}
  podpis: tekst w prawym dolnym rogu (nigdy w lewym górnym), ziarno: siła
Czas sceny = głos (przycięty) + przerwa; cytat = długość klipu. Cięcia twarde na początku głosu.

Użycie (z katalogu rozdziału): python ../silnik/film.py <r> [--kontrola]
"""
from fonty import sciezka as _font  # czcionki bez ścieżek Windows (render/fonty.py)
import importlib.util
import json
import os
import subprocess
import sys
import wave
from collections import Counter
from functools import lru_cache
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy import ndimage

SIL = Path(__file__).resolve().parent
P_ = SIL.parent                       # 06-produkcja
sys.path.insert(0, os.environ.get("WIDEO_RENDER", str(Path(__file__).resolve().parent)))  # silnik.py, fonty.py
sys.path.insert(0, str(SIL))
import silnik  # noqa: E402
import elementy as E  # noqa: E402
import gpu as G  # noqa: E402  (proces v31: render na GPU, FILM_GPU=1 domyślnie, bez GPU = ścieżka CPU)

W, H = 1920, 1080
silnik.W, silnik.H = W, H
FPS, SR = 25, 48000
FONT = _font("seguisb.ttf")
POZY = P_ / "wspolne" / "pozy"
PRZERWA, PRZED = 0.3, 0.2             # cisza między zdaniami; cięcie obrazu tyle s przed głosem

ROZ = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("-") else "1"
PROLOG = ROZ.lower() == "prolog"
R_ = P_ / ("prolog" if PROLOG else f"rozdz-{ROZ}")
WAR = R_ / "warstwy"
_spec = importlib.util.spec_from_file_location("cfg", R_ / ("sceny_prolog.py" if PROLOG else f"sceny_r{ROZ}.py"))
CFG = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(CFG)
SCENY = CFG.SCENY


# ---------- audio i oś czasu ----------

def wav(p):
    with wave.open(str(p)) as f:
        sr, n, ch = f.getframerate(), f.getnframes(), f.getnchannels()
        x = np.frombuffer(f.readframes(n), np.int16).astype(np.float32) / 32768
    if ch > 1:
        x = x.reshape(-1, ch).mean(1)
    if sr != SR:
        x = np.interp(np.arange(int(len(x) * SR / sr)) * sr / SR, np.arange(len(x)), x).astype(np.float32)
    return x


def przytnij(x, prog_db=-40, zapas=0.04):
    env = np.sqrt(np.maximum(ndimage.uniform_filter1d(x * x, int(SR * 0.02)), 0))
    nad = np.nonzero(env > 10 ** (prog_db / 20))[0]
    a, b = max(nad[0] - int(zapas * SR), 0), min(nad[-1] + int(zapas * SR), len(x))
    return x[a:b]


def jest_klip(s):
    """Scena z dźwiękiem klipu: typ "cytat" (obraz = klip) albo dowolny typ z `klip=True` (obraz pod urywkiem)."""
    return s["typ"] == "cytat" or bool(s.get("klip"))


def zrodlo_klipu(nr):
    """Własny klip rozdziału (poprawione cięcie) ma pierwszeństwo przed klipem z timeline'u."""
    w = R_ / "klipy" / f"{nr}.mp4"
    return w if w.exists() else P_.parent / "05-timeline" / "klipy" / f"{nr}.mp4"


def audio_klipu(nr):
    p = R_ / "klipy" / f"{nr}.wav"
    if not p.exists():
        p.parent.mkdir(exist_ok=True)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(zrodlo_klipu(nr)),
                        "-ac", "1", "-ar", str(SR), str(p)], check=True)
    return wav(p)


def klatki_klipu(nr):
    d = R_ / "klipy" / nr
    if not d.exists():
        d.mkdir(parents=True)
        vf = (f"fps={FPS},split[a][b];[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=30:5,eq=brightness=-0.12[bg];"
              f"[b]scale={W}:{H}:force_original_aspect_ratio=decrease:flags=lanczos[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(zrodlo_klipu(nr)),
                        "-vf", vf, "-q:v", "2", str(d / "%04d.jpg")], check=True)
    return sorted(d.glob("*.jpg"))


@lru_cache(maxsize=32)
def _lista_klatek_cytatu(nr):
    return klatki_klipu(nr)


def przerwy(x, prog_db=-38, min_dl=0.12):
    """Końce pauz w nagraniu (s): tu tniemy obraz między ujęciami jednej sceny."""
    env = np.sqrt(np.maximum(ndimage.uniform_filter1d(x * x, int(SR * 0.02)), 0))
    lab, n = ndimage.label(env < 10 ** (prog_db / 20))
    out = []
    for sl in ndimage.find_objects(lab):
        a, b = sl[0].start, sl[0].stop
        if (b - a) / SR >= min_dl and a > 0 and b < len(x):
            out.append((a + b) / 2 / SR)
    return out


DZIEDZICZONE = ("podpis", "ziarno", "winieta", "napis", "_t0s")
START = getattr(CFG, "START", 0.6)            # v-render: hook zaczyna głosem od razu
FADE_IN = getattr(CFG, "FADE_IN", 0.4)
SLOWA = json.loads((R_ / "glos" / "slowa.json").read_text(encoding="utf-8")) if (R_ / "glos" / "slowa.json").exists() else {}


def norm(w):
    return "".join(c for c in w.lower() if c.isalnum())


def os_czasu():
    """-> (lista ujęć [ujęcie, start obrazu, koniec obrazu, start dźwięku|None, dźwięk|None], koniec).

    Scena może mieć `ujecia`: lista nadpisań (od = ułamek długości głosu, cięcie przesuwa się do najbliższej pauzy
    w zakresie ±0,8 s). Pierwsze ujęcie = sama scena. Postać tylko tam, gdzie ujęcie ją ma (domyślnie w pierwszym).
    """
    t, out = START, []
    for s in SCENY:
        if jest_klip(s):
            x = audio_klipu(s["nr"])
            if s["typ"] == "cytat":
                n_kl = len(_lista_klatek_cytatu(s["nr"]))
                x = x[: int(n_kl / FPS * SR)]
        else:
            x = przytnij(wav(R_ / "glos" / f"{s['nr']}.wav"))
        dl = len(x) / SR
        baza = {k: v for k, v in s.items() if k != "ujecia"}
        baza["_t0s"] = t
        uj = [(0.0, baza)]
        pz = przerwy(x) if not jest_klip(s) else []
        sl = SLOWA.get(s["nr"], [])
        ost = 0
        for u in s.get("ujecia", []):
            if "na" in u:                    # cięcie na słowo (znaczniki słów z glos/slowa.json)
                cel_sl = norm(u["na"])
                traf = [k for k in range(ost, len(sl)) if norm(sl[k][0]).startswith(cel_sl)]
                if not traf:
                    raise SystemExit(f"{s['nr']}: brak słowa {u['na']!r} w {[w for w, *_ in sl]}")
                ost = traf[0]
                tc = max(sl[ost][1] - 0.08 + u.get("przesun", 0.0), 0.05)
            elif "t" in u:                   # sekundy od początku sceny (np. cięcia w klipie)
                tc = u["t"]
            else:
                cel = u["od"] * dl
                blisko = [p for p in pz if abs(p - cel) <= 0.8]
                tc = min(blisko, key=lambda p: abs(p - cel)) if blisko else cel
            nowe = {k: v for k, v in baza.items() if k in DZIEDZICZONE or k == "nr"}
            nowe.update({k: v for k, v in u.items() if k not in ("od", "na", "przesun", "t")})
            nowe.setdefault("typ", baza["typ"])
            uj.append((tc, nowe))
        for j, (tc, u) in enumerate(uj):
            start = t - PRZED if j == 0 else t + tc
            out.append([u, start, None, t if j == 0 else None, x if j == 0 else None, (sl, t)])
        t += dl + s.get("przerwa", PRZERWA) + s.get("po", 0.0)
    for i, o in enumerate(out):
        o[2] = out[i + 1][1] if i + 1 < len(out) else t + 1.2
    if out:
        out[0][1] = 0.0
    for o in out:
        o[0] = rozwiaz(o[0], *o.pop(), o[1])
    return out, out[-1][2]


def czas_slowa(sl, t_glos, spec):
    """Słowo ("słowo" albo "słowo#2") albo sekundy od początku głosu -> czas bezwzględny (s)."""
    if not isinstance(spec, str):
        return t_glos + spec
    cel, _, nr = spec.partition("#")
    traf = [k for k in range(len(sl)) if norm(sl[k][0]).startswith(norm(cel))]
    if len(traf) < int(nr or 1):
        raise SystemExit(f"brak słowa {spec!r} w {[w for w, *_ in sl]}")
    return t_glos + sl[traf[int(nr or 1) - 1]][1] - 0.08


def rozwiaz(u, sl, t_glos, start):
    """v4: czasy warstw podane słowami -> sekundy lokalne ujęcia (pola _na/_do, `sek` w postaci i mapie)."""
    import copy
    u = copy.deepcopy(u)
    lok = lambda spec: czas_slowa(sl, t_glos, spec) - start  # noqa: E731
    for e in u.get("el", []):
        e["_na"] = lok(e["na"])
        if e.get("do") is not None:
            e["_do"] = lok(e["do"])
    p = u.get("postac")
    if p and p.get("na") is not None:
        p["od"] = lok(p["na"])
        if p.get("do_na") is not None:
            p["do"] = lok(p["do_na"])
        p["potem"] = [(lok(a), b, c) for a, b, c in p.get("potem", [])]
        if p.get("dymek"):
            p["dymek"] = (p["dymek"][0], lok(p["dymek"][1]))
        p["sek"] = True
    m = u.get("mapa")
    if m and m.get("sek"):
        m["klatki"] = [(lok(a), *r) for a, *r in m["klatki"]]
        m["piny"] = [(lok(a), *r) for a, *r in m.get("piny", [])]
        m["trasy"] = [(lok(a), lok(b), *r) for a, b, *r in m.get("trasy", [])]
    if u.get("czasy_na"):
        u["czasy"] = [lok(a) for a in u["czasy_na"]]
    if u.get("rysuj_do") is not None:
        u["_rysuj_do"] = lok(u["rysuj_do"])
    return u


OS, KONIEC = os_czasu()


def kredyty_plan():
    """v22 (21.11): podpis źródła = jedna linia w lewym dolnym rogu. Pojawia się 0,4 s po materiale, znika z nim, trwa min. 2 s;
    ten sam materiał w kilku ujęciach = jeden podpis; podpisy nie nakładają się (kolejny czeka na poprzedni)."""
    poz = []
    for u, a, b, *_ in OS:
        tx = bez_ilustracji(u.get("podpis") or "") if u.get("podpis") else ""
        if poz and poz[-1][2] == tx and abs(poz[-1][1] - a) < 0.05:
            poz[-1][1] = b
        else:
            poz.append([a, b, tx])
    out, kon = [], 0.0
    for a, b, tx in poz:
        if not tx:
            continue
        st = max(a + 0.4, kon + 0.05)
        if st > b - 0.3:
            print(f"!! podpis pominięty (materiał {a:.1f}-{b:.1f} s, podpis nie zdąży): {tx}")
            continue
        en = max(b, st + 2.0)
        out.append((st, en, tx))
        kon = en
    return out



# ---------- kamera i sceny ----------

def kamera(h, w, kmax, Dsc, fx=0.5, fy=0.5, jx=0.0, jy=0.0, m=1.08, Z1=0.09, reka=1.0):
    S0 = max(W * m / w, H * m / h)
    vw, vh = W / S0, H / S0
    P0 = [fx * max(w - vw, 0), fy * max(h - vh, 0)]
    f = 0.18 + 0.82 * kmax

    def dopasuj(j, p0, v, size):
        zapas = (size - p0 - v) if j > 0 else p0
        return float(np.sign(j)) * zapas * S0 / f if f * abs(j) / S0 > zapas else j

    jx, jy = dopasuj(jx, P0[0], vw, w), dopasuj(jy, P0[1], vh, h)
    KOT = (P0[0] + vw / 2 + jx / S0 / 2, P0[1] + vh / 2 + jy / S0 / 2)
    return dict(P0=tuple(P0), S0=S0, KOTWICA=KOT, Z0=0.01, Z1=Z1, DX0=-0.18 * jx, DX1=-jx,
                DY0=-0.18 * jy, DY1=-jy, reka=reka, D=Dsc)


def rgb(p):
    return np.asarray(Image.open(p).convert("RGB"), np.float32)


def rgba(p):
    return np.asarray(Image.open(p).convert("RGBA"))


def pionowo(h, w, punkty):
    ys, ks = zip(*punkty)
    k = np.interp(np.arange(h, dtype=np.float32), ys, ks)
    return np.repeat(k[:, None], w, 1).astype(np.float32)


@lru_cache(maxsize=4)
def scena(i, wariant="a"):
    s, t0, t1, *_ = OS[i]
    D = t1 - t0
    kam = dict(s.get("kam", {}))
    if s["typ"] in ("biurko", "biurko_ab"):
        if s["typ"] == "biurko_ab":
            src = {"a": s["tlo"], "b": s["tlo_b"], "m": None}[wariant]
            if wariant == "m":
                m = np.load(s["dziura"]) * 255
                tlo = np.dstack([m, m, m]).astype(np.float32)
            else:
                tlo = rgb(src)
        else:
            tlo = rgb(WAR / s["tlo"])
        h, w = tlo.shape[:2]
        K = pionowo(h, w, [(0, 0.75), (h, 1.2)])
        cfg = dict(tlo=tlo, K=K, warstwy=[], kamera=kamera(h, w, 1.2, D, **{"Z1": 0.08, **kam}), efekty={})
    else:
        tlo = rgb(WAR / s["tlo"])
        h, w = tlo.shape[:2]
        kt = s.get("k_tlo", 0.6)
        K = np.full((h, w), kt, np.float32)
        warstwy, kmax = [], kt
        if s.get("przod"):
            kp = s.get("k_przod", 1.0)
            warstwy.append((silnik.premult(rgba(WAR / s["przod"])), kp))
            kmax = kp
        cfg = dict(tlo=tlo, K=K, warstwy=warstwy, kamera=kamera(h, w, kmax, D, **kam), efekty={})
    return silnik.Scena(cfg)


_GS = {}


def gscena(i):
    """To samo co scena(i), ale na GPU (foto, biurko; bez efektów). Do 4 scen w pamięci GPU na proces."""
    if i in _GS:
        return _GS[i]
    s, t0, t1, *_ = OS[i]
    D = t1 - t0
    kam = dict(s.get("kam", {}))
    tlo = np.asarray(Image.open(WAR / s["tlo"]).convert("RGB"))
    h, w = tlo.shape[:2]
    if s["typ"] == "biurko":
        K = pionowo(h, 1, [(0, 0.75), (h, 1.2)])[:, 0]           # K(y) liniowo od 0,75 do 1,2 (jak w scena())
        ka, kb, kmed = float(K[0]), float((K[-1] - K[0]) / max(h - 1, 1)), float(np.median(K))
        kc = kamera(h, w, 1.2, D, **{"Z1": 0.08, **kam})
        war = []
    else:
        kt = float(np.float32(s.get("k_tlo", 0.6)))
        ka, kb, kmed, war = kt, 0.0, kt, []
        kmax = kt
        if s.get("przod"):
            kp = s.get("k_przod", 1.0)
            war.append((np.asarray(Image.open(WAR / s["przod"]).convert("RGBA")), kp))
            kmax = kp
        kc = kamera(h, w, kmax, D, **kam)
    while len(_GS) >= 4:
        _GS.pop(next(iter(_GS))).zwolnij()
    _GS[i] = G.GScena(kc, tlo, ka, kb, war, kmed)
    return _GS[i]


def ziarno_dane(i, moc):
    """Deterministyczne próbki wejściowe zgodne z ziarno_fx; filtr wykonuje GPU."""
    rng = np.random.default_rng(1000 + i)
    gain = 1 + 0.015 * rng.normal()
    z = rng.normal(0, 1, (H // 2, W // 2)).astype(np.float32)
    return gain, z, moc


# ---------- rysunkowy Jensen ----------

@lru_cache(maxsize=64)
def poza(nazwa, lustro=False):
    im = Image.open(POZY / f"{nazwa}.png").convert("RGBA")
    if lustro:
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
    a = np.asarray(im, np.float32).copy()
    a[..., :3] *= np.array([1.0, 0.975, 0.92])     # ciepły papier (jak w teście)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")


def ease(u):
    u = min(max(u, 0.0), 1.0)
    return 1 - (1 - u) ** 3


def hop(t, t0, dl, wys):
    u = (t - t0) / dl
    return -wys * np.sin(np.pi * u) if 0 <= u <= 1 else 0.0


def stan_postaci(p, t, D):
    """-> (poza, lustro, X, Y, dy, ciecie|None, obrót) albo None. t lokalny w scenie, poklatkowo 12 kl./s."""
    tq = np.floor(t * 12) / 12
    od = p.get("od", 0.3)
    if tq < od:
        return None
    X, Y = p["X"], p["Y"]
    # wyjście (v10: postać tylko na chwilę): od `do` idzie do X_out, potem znika
    sek = p.get("sek", False)
    if p.get("do") is not None:
        t_do = p["do"] * D if p["do"] < 1 and not sek else p["do"]
        if tq >= t_do:
            dl_out = p.get("dl_out", 0.8)
            if tq >= t_do + dl_out:
                return None
            u = (tq - t_do) / dl_out
            x = X + (p.get("X_out", X + 900) - X) * u
            w_lewo = p.get("X_out", X + 900) < X
            return (p.get("poza_idzie", "lata90b_5"), w_lewo, x, Y, -6.0 * abs(np.sin(np.pi * tq * 4)), None, 0.0)
    lustro = p.get("lustro", False)
    nazwa = p["poza"]
    wej = p.get("wejscie")
    if wej == "wychodzi":
        dl = p.get("dl", 0.8)
        epoka = p.get("epoka", nazwa.split("_")[0].rstrip("b"))
        if tq < od + dl:
            h1 = poza(f"{epoka}_1").height * p["skala"]
            return (f"{epoka}_1", False, X, Y, (1 - ease((tq - od) / dl)) * h1, Y, 0.0)
        if tq < od + dl + 0.6:
            return (f"{epoka}_1", False, X, Y, -3.0 * (int(tq * 4) % 2), Y, 0.0)
        t_sw = od + dl + 0.6
    elif wej == "idzie":
        dl = p.get("dl", 1.0)
        if tq < od + dl:
            u = (tq - od) / dl
            x = p["X0"] + (X - p["X0"]) * u
            krok = -6.0 * abs(np.sin(np.pi * tq * 4))
            return (p.get("poza_idzie", "lata90b_5"), p.get("lustro_idzie", False), x, Y, krok, None, 0.0)
        t_sw = od + dl
    else:
        t_sw = od
    for tt, nz, lu in p.get("potem", []):
        tt = tt * D if tt < 1 and not sek else tt
        if tq >= tt:
            nazwa, lustro, t_sw = nz, lu, tt
    dy = hop(tq, t_sw, 0.3, p.get("hop", 26)) if tq < t_sw + 0.3 else -2.0 * (int(tq * 3) % 2)
    rot = 0.0
    if p.get("macha") and t_sw <= tq < t_sw + 1.6:
        rot = 2.5 * (1 if int(tq * 6) % 2 else -1)
    return (nazwa, lustro, X, Y, dy, None, rot)


def cien(out, cx, cy, rx, ry, moc):
    x0c, y0c = max(int(cx - 2 * rx), 0), max(int(cy - 3 * ry), 0)
    x1c, y1c = min(int(cx + 2 * rx), W), min(int(cy + 3 * ry), H)
    if x1c <= x0c or y1c <= y0c:
        return
    yy, xx = np.mgrid[y0c:y1c, x0c:x1c].astype(np.float32)
    d = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2
    if isinstance(out, G.Rek):                  # cień = czarna warstwa z alfą (to samo co mnożenie tła)
        sp = np.zeros((y1c - y0c, x1c - x0c, 4), np.float32)
        sp[..., 3] = moc * np.exp(-d * 1.6) * 255
        out.dodaj(sp, x0c, y0c)
        return
    out[y0c:y1c, x0c:x1c] *= (1 - moc * np.exp(-d * 1.6))[..., None]


def wklej(out, sc, t, k, stan, skala, wklejka=None):
    """Postać w układzie kadru źródłowego (rusza się z kamerą jak warstwa o głębi k). -> (x, y) czubka głowy na ekranie."""
    if stan is None:
        return None
    nr, lu, X, Y, dy, ciecie, rot = stan
    s, tx, ty = sc.kamera(k, t)
    KOT = sc.kam["KOTWICA"]
    im = poza(nr, lu)
    if wklejka is not None and nr == "lata90b_1":
        im = wklejka
    if rot:
        im = im.rotate(rot, resample=Image.BICUBIC, expand=True)
    sw, sh = im.width * skala, im.height * skala
    top = Y + dy - sh
    if ciecie is not None:
        widac = np.clip(ciecie - top, 0, sh)
        if widac < 2:
            return None
        im = im.crop((0, 0, im.width, max(int(widac / skala), 1)))
        sh = widac
    ow, oh = max(int(round(sw * s)), 1), max(int(round(sh * s)), 1)
    qx, qy = (X - sw / 2 - KOT[0]) * s + tx, (top - KOT[1]) * s + ty
    sx_, sy_ = (X - KOT[0]) * s + tx, ((ciecie if ciecie is not None else Y) - KOT[1]) * s + ty
    if ciecie is not None:
        cien(out, sx_, sy_, sw * s * 0.5, 8 * s, 0.5)
    else:
        unies = max(-dy, 0) / 60
        cien(out, sx_, sy_, sw * s * 0.3 * (1 - 0.3 * unies), 7 * s, 0.45 * (1 - 0.6 * unies))
    spr = np.asarray(im.resize((ow, oh), Image.LANCZOS), np.float32)
    x0, y0 = int(round(qx)), int(round(qy))
    xa, ya, xb, yb = max(x0, 0), max(y0, 0), min(x0 + ow, W), min(y0 + oh, H)
    if xb > xa and yb > ya:
        p = spr[ya - y0:yb - y0, xa - x0:xb - x0]
        if isinstance(out, G.Rek):
            out.dodaj(p, xa, ya)
        else:
            a = p[..., 3:4] / 255
            out[ya:yb, xa:xb] = p[..., :3] * a + out[ya:yb, xa:xb] * (1 - a)
    return (qx + ow / 2, qy, ow)


class _Plaska:
    kam = {"KOTWICA": (W / 2, H / 2)}

    def kamera(self, k, t):
        return 1.0, W / 2, H / 2


def wklej_plaski(out, p, tt, D):
    wklej(out, _Plaska(), tt, 1.0, stan_postaci(p, tt, D), p["skala"])


@lru_cache(maxsize=4)
def wklejka_odbitki(plik, skala_cache=0):
    """Poza lata90b_1 (trzyma pustą odbitkę) z prawdziwym zdjęciem w białym prostokącie."""
    im = poza("lata90b_1").copy()
    a = np.asarray(im, np.float32)
    bial = (a[..., :3].min(-1) > 235) & (a[..., 3] > 200)
    lab, n = ndimage.label(bial)
    rozm = ndimage.sum(np.ones_like(lab), lab, range(1, n + 1))
    sl = ndimage.find_objects(lab == 1 + int(np.argmax(rozm)))[0]
    y0, y1, x0, x1 = sl[0].start + 3, sl[0].stop - 3, sl[1].start + 3, sl[1].stop - 3
    f = Image.open(plik).convert("RGB")
    fw, fh = x1 - x0, y1 - y0
    sk = max(fw / f.width, fh / f.height)
    f = f.resize((int(f.width * sk) + 1, int(f.height * sk) + 1), Image.LANCZOS)
    f = f.crop(((f.width - fw) // 2, (f.height - fh) // 2, (f.width - fw) // 2 + fw, (f.height - fh) // 2 + fh))
    im.paste(f, (x0, y0))
    return im


# ---------- napisy, dymki, efekty ----------

@lru_cache(maxsize=32)
def plakietka(tekst, rozm=34, tlo=(246, 238, 222, 225), kol=(28, 36, 66)):
    f = ImageFont.truetype(FONT, rozm)
    tw = int(f.getlength(tekst))
    im = Image.new("RGBA", (tw + 40, rozm + 26), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, tw + 39, rozm + 25], radius=14, fill=tlo)
    d.text((20, 6), tekst, font=f, fill=kol)
    return np.asarray(im, np.float32)


@lru_cache(maxsize=32)
def dymek_img(tekst, w_prawo=True):
    f = ImageFont.truetype(FONT, 44)
    tw = int(f.getlength(tekst))
    bw, bh = tw + 56, 80
    im = Image.new("RGBA", (bw + 8, bh + 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([4, 4, bw + 3, bh + 3], radius=36, fill=(255, 255, 255, 250), outline=(25, 25, 25, 255), width=4)
    xo = 40 if w_prawo else bw - 40
    ogon = [(xo - 14, bh), (xo + 14, bh), (xo - 22 if w_prawo else xo + 22, bh + 34)]
    d.polygon(ogon, fill=(255, 255, 255, 250), outline=(25, 25, 25, 255))
    d.line([ogon[0], ogon[1]], fill=(255, 255, 255, 255), width=6)
    d.text((32, 12), tekst, font=f, fill=(20, 20, 20))
    return np.asarray(im, np.float32)


def nalep(out, et, x, y, alfa=1.0, skala=1.0):
    kesz = skala == 1.0
    if skala != 1.0:
        im = Image.fromarray(et.astype(np.uint8), "RGBA")
        et = np.asarray(im.resize((max(int(im.width * skala), 1), max(int(im.height * skala), 1)), Image.LANCZOS), np.float32)
    h_, w_ = et.shape[:2]
    x, y = int(x), int(y)
    if isinstance(out, G.Rek):
        out.dodaj(et, x, y, alfa, kesz)
        return
    xa, ya, xb, yb = max(x, 0), max(y, 0), min(x + w_, W), min(y + h_, H)
    if xb <= xa or yb <= ya:
        return
    p = et[ya - y:yb - y, xa - x:xb - x]
    a = p[..., 3:4] / 255 * alfa
    out[ya:yb, xa:xb] = p[..., :3] * a + out[ya:yb, xa:xb] * (1 - a)


def bez_ilustracji(tekst):
    """19.11 (decyzja użytkownika): bez plakietki „ilustracja”; „X (ilustracja)” -> „X”, „ilustracja · X” -> „X”."""
    t = tekst.replace(" (ilustracja)", "").strip()
    if t.startswith("ilustracja · "):
        t = t[len("ilustracja · "):]
    return "" if t == "ilustracja" else t


FONT_KREDYT = _font("segoeui.ttf")


@lru_cache(maxsize=64)
def kredyt_img(tekst):
    """22 px, biały ok. 70%, delikatny cień, bez tła (v22)."""
    f = ImageFont.truetype(FONT_KREDYT, 22)
    tw = int(f.getlength(tekst)) + 24
    tx = Image.new("L", (tw, 44), 0)
    ImageDraw.Draw(tx).text((12, 6), tekst, font=f, fill=255)
    sh = np.asarray(tx.filter(ImageFilter.GaussianBlur(2.2)), np.float32) / 255
    im = np.zeros((44, tw, 4), np.float32)
    im[..., 3] = np.clip(sh * 0.75 * 255, 0, 255)                       # cień (czarny)
    a_t = np.asarray(tx, np.float32) / 255 * 0.70
    al = a_t + im[..., 3] / 255 * (1 - a_t)
    im[..., :3] = (255 * a_t / np.maximum(al, 1e-4))[..., None]
    im[..., 3] = al * 255
    return im


def kredyt(out, t):
    for a, b, tx in KREDYTY:
        if a <= t < b:
            u = min((t - a) / 0.25, (b - t) / 0.25, 1.0)
            et = kredyt_img(tx)
            nalep(out, et, int(0.05 * W) - 12, H - int(0.05 * H) - et.shape[0] + 8, max(u, 0.0))
            return


KREDYTY = kredyty_plan()


def napis_teraz(s, t):
    n = s["napis"]
    if isinstance(n, str):
        return n
    rel = t - s.get("_t0s", 0.0)
    cur = n[0][1]
    for a, tx in n:
        if rel >= a:
            cur = tx
    return cur


@lru_cache(maxsize=16)
def _napis_cytatu(tekst, szer=1700):
    """Napis cytatu, łamany na 2 linie, gdy przekracza zadaną szerokość."""
    f = ImageFont.truetype(FONT, 46)
    linie = [tekst]
    if f.getlength(tekst) > szer:
        sl = tekst.split()
        best = min(range(1, len(sl)), key=lambda k: abs(f.getlength(" ".join(sl[:k])) - f.getlength(" ".join(sl[k:]))))
        linie = [" ".join(sl[:best]), " ".join(sl[best:])]
    tw = int(max(f.getlength(l) for l in linie))
    h = 22 + 58 * len(linie)
    im = Image.new("RGBA", (tw + 60, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, tw + 59, h - 1], radius=16, fill=(15, 15, 18, 200))
    for k, l in enumerate(linie):
        d.text((30 + (tw - f.getlength(l)) / 2, 10 + 58 * k), l, font=f, fill=(250, 248, 240))
    return np.asarray(im, np.float32)


_KOLOR_PASA = (15, 15, 18)
_PIKSEL_PASA = np.array([[(*_KOLOR_PASA, 255)]], dtype=np.float32)


def napis_cytatu(out, tekst, pas_od=None, szer=1700):
    if pas_od is not None:
        if isinstance(out, G.Rek):
            y = slice(pas_od, None).indices(H)[0]
            if y < H:
                out.dodaj(_PIKSEL_PASA, 0, y, kesz=True, rozmiar=(W, H - y))
        else:
            out[pas_od:, :, :] = _KOLOR_PASA
    et = _napis_cytatu(tekst, szer)
    nalep(out, et, (W - et.shape[1]) // 2, H - et.shape[0] - 120)


_YY, _XX = np.mgrid[0:H, 0:W].astype(np.float32)
WINIETA = (1 - 0.35 * np.clip((((_XX - W / 2) / (W / 2)) ** 2 + ((_YY - H / 2) / (H / 2)) ** 2 - 0.35) / 1.2, 0, 1))[..., None]


def ziarno_fx(img, i, moc):
    rng = np.random.default_rng(1000 + i)
    img = img * (1 + 0.015 * rng.normal())
    z = ndimage.gaussian_filter(rng.normal(0, 1, (H // 2, W // 2)).astype(np.float32), 0.6)
    return img + moc * np.kron(z, np.ones((2, 2), np.float32))[..., None]


# ---------- plansze, mapy, wykres ----------

FONT_SERIF = _font("georgia.ttf")
FONT_SERIF_B = _font("georgiab.ttf")


@lru_cache(maxsize=1)
def papier():
    rng = np.random.default_rng(7)
    p = np.ones((H, W, 3), np.float32) * np.array([243, 235, 221], np.float32)
    p += ndimage.gaussian_filter(rng.normal(0, 6, (H, W)), 1.2)[..., None]
    p += ndimage.gaussian_filter(rng.normal(0, 10, (H, W)), 40)[..., None]
    return p


@lru_cache(maxsize=64)
def napis_img(tekst, rozm, pogrub, kolor):
    f = ImageFont.truetype(FONT_SERIF_B if pogrub else FONT_SERIF, rozm)
    x0, y0, x1, y1 = f.getbbox(tekst)
    im = Image.new("RGBA", (x1 - x0 + 20, y1 - y0 + 20), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((10 - x0, 10 - y0), tekst, font=f, fill=kolor)
    return np.asarray(im, np.float32)


def linie_planszy(out, s, tt):
    linie = s["plansza"]
    hs = [napis_img(l[0], l[1], l[2] if len(l) > 2 else True, tuple(l[3]) if len(l) > 3 else (40, 34, 30)) for l in linie]
    odst = 24
    calk = sum(h.shape[0] for h in hs) + odst * (len(hs) - 1)
    y = (H - calk) / 2
    krok = s.get("krok", 0.35)
    czasy = s.get("czasy") or [0.1 + k * krok for k in range(len(hs))]
    for k, h in enumerate(hs):
        u = 1.0 if k == 0 and s.get("plansza_od_ciecia") else ease((tt - czasy[k]) / 0.45)
        if u > 0:
            nalep(out, h, (W - h.shape[1]) / 2, y + 30 * (1 - u), u)
        y += h.shape[0] + odst


def zoom_planszy(tt, D):
    return 1 + 0.04 * min(tt / max(D, 0.1), 1)


def plansza(s, tt, D):
    """Plansza na papierze z animowanymi liniami tekstu i powolnym zbliżeniem."""
    out = papier().copy()
    linie_planszy(out, s, tt)
    z = zoom_planszy(tt, D)
    if z > 1.001:
        im = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))
        w2, h2 = W / z, H / z
        out = np.asarray(im.transform((W, H), Image.EXTENT, ((W - w2) / 2, (H - h2) / 2, (W + w2) / 2, (H + h2) / 2),
                                      Image.BICUBIC), np.float32)
    return out


@lru_cache(maxsize=2)
def mapa_obj(klucz):
    import mapa as M
    s = _MAPY[klucz]
    return M.Mapa(s["moz"], s["klatki"], s.get("piny", ()), s.get("trasy", ()), fade=0.35 if s.get("sek") else 0.06)


_MAPY = {}


def mapa_widok(s, tt, D):
    klucz = json.dumps(s["mapa"], sort_keys=True)
    _MAPY[klucz] = s["mapa"]
    u = tt if s["mapa"].get("sek") else min(tt / max(D, 0.1), 1.0)
    return mapa_obj(klucz), u


def mapa_klatka(s, tt, D):
    import mapa as M
    mapa, u = mapa_widok(s, tt, D)
    out, piny, trasy = mapa.klatka(u)
    return M.rysuj_piny(out, piny, trasy)


_GMAPA = None


def plaska_gpu(s, tt, D):
    import mapa as M

    k = G.kontekst()
    if s["typ"] == "plansza":
        linie = G.Rek()
        linie_planszy(linie, s, tt)
        return k.plansza(papier(), linie.pre, zoom_planszy(tt, D))

    global _GMAPA
    mapa, u = mapa_widok(s, tt, D)
    if _GMAPA is None or _GMAPA.mapa is not mapa:
        if _GMAPA is not None:
            _GMAPA.zwolnij()
        _GMAPA = M.GMapa(mapa, k)
    return _GMAPA.rysuj(u)


def wykres(s, tt, D):
    """Schemat sprzedaży: krzywa rośnie, potem staje i spada (bez liczb, podpis „schemat”)."""
    out = papier().copy()
    im = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    x0, y0, x1, y1 = 300, 220, 1620, 860
    d.line([(x0, y1), (x1, y1)], fill=(60, 50, 40), width=5)
    d.line([(x0, y0), (x0, y1)], fill=(60, 50, 40), width=5)
    pk = s["punkty"]                                    # [(x 0..1, y 0..1), ...]
    u = min(tt / max(s["_rysuj_do"] if "_rysuj_do" in s else D * s.get("rysuj", 0.7), 0.1), 1.0)
    n = int(200 * u)
    xs = np.linspace(0, 1, 200)[:max(n, 2)]
    ys = np.interp(xs, [p[0] for p in pk], [p[1] for p in pk])
    pts = [(x0 + 20 + x * (x1 - x0 - 40), y1 - 20 - y * (y1 - y0 - 40)) for x, y in zip(xs, ys)]
    d.line(pts, fill=(178, 34, 34), width=12, joint="curve")
    f = ImageFont.truetype(FONT_SERIF_B, 54)
    d.text((x0 + 10, y0 - 90), s.get("tytul", ""), font=f, fill=(40, 34, 30))
    for x, et in s.get("os_x", []):
        fx = ImageFont.truetype(FONT_SERIF, 40)
        d.text((x0 + 20 + x * (x1 - x0 - 40) - 40, y1 + 20), et, font=fx, fill=(60, 50, 40))
    return np.asarray(im, np.float32)


# ---------- klatka ----------

def ktora(t):
    for i, (s, t0, t1, *_r) in enumerate(OS):
        if t0 <= t < t1:
            return i
    return len(OS) - 1


_GPU_WYLACZONE = []


def klatka(i):
    """Klatka i -> uint8 (H,W,3)."""
    return klatka_z_pomiarem(i)[0]


def klatka_z_pomiarem(i):
    """Klatka oraz (indeks ujęcia, przyczyna CPU, renderer OpenGL)."""
    j = ktora(i / FPS)
    typ = OS[j][0]["typ"]
    if not G.GPU_WL:
        powod = "FILM_GPU wyłączone"
    elif _GPU_WYLACZONE:
        powod = f"GPU wyłączone w workerze: {_GPU_WYLACZONE[0]}"
    elif not G.dostepne():
        powod = G.nazwa()
        _GPU_WYLACZONE.append(powod)
    elif typ not in ("foto", "biurko", "plansza", "mapa", "cytat"):
        powod = f"typ {typ!r} bez ścieżki GPU"
    else:
        try:
            return _klatka(i, True), (j, None, G.nazwa())
        except Exception as e:  # noqa: BLE001
            # Zachowaj dotychczasowe wyłączenie GPU do końca życia workera.
            import traceback
            stos = traceback.extract_tb(e.__traceback__)
            miejsce = " → ".join(f"{Path(f.filename).name}:{f.name}:{f.lineno}" for f in stos[1:])
            powod = f"błąd GPU: {e!r} ({miejsce})"
            _GPU_WYLACZONE.append(powod)
    return _klatka(i, False), (j, powod, None)


class PomiarKlatek:
    """Zlicza klatki wydane przez pulę w kolejności zapisu, w procesie głównym."""

    def __init__(self):
        self.gpu = 0
        self.cpu = 0
        self.renderery = Counter()
        self._seria_cpu = None

    def dodaj(self, i, pomiar):
        j, powod, renderer = pomiar
        seria = self._seria_cpu
        if seria and (powod is None or (j, powod, i - 1) != (seria[0], seria[1], seria[3])):
            self._wypisz_cpu()
            seria = None
        if powod is None:
            self.gpu += 1
            self.renderery[renderer] += 1
        else:
            self.cpu += 1
            self._seria_cpu = (j, powod, seria[2] if seria else i, i)

    def _wypisz_cpu(self):
        if self._seria_cpu is None:
            return
        j, powod, pierwsza, ostatnia = self._seria_cpu
        s = OS[j][0]
        tlo = s.get("tlo") or {"cytat": "klip", "mapa": "kafle i nakładki"}.get(s["typ"], s["typ"])
        warstwy = f"{tlo} + {s['przod']}" if s.get("przod") else tlo
        print(f"RENDER CPU | scena={s['nr']} ujęcie={j + 1} typ={s['typ']} warstwa={warstwy}"
              f" | klatki={pierwsza}–{ostatnia} ({ostatnia - pierwsza + 1}) | {powod}", flush=True)
        self._seria_cpu = None

    def podsumowanie(self, n):
        self._wypisz_cpu()
        nowe = self.gpu + self.cpu
        renderery = ", ".join(f"{r} ({k})" for r, k in self.renderery.items()) or "—"
        udzial = 100 / nowe if nowe else 0
        print(f"RENDER PODSUMOWANIE | GPU={self.gpu} ({self.gpu * udzial:.1f}%)"
              f" CPU={self.cpu} ({self.cpu * udzial:.1f}%) cache={n - nowe} razem={n}"
              f" | OpenGL={renderery}", flush=True)


def _klatka(i, gpu):
    t = i / FPS
    j = ktora(t)
    s, t0, t1, *_ = OS[j]
    tt = t - t0
    D = t1 - t0
    typ = s["typ"]
    plaska = typ in ("plansza", "mapa", "wykres")
    if plaska:
        if gpu:
            baza, out = plaska_gpu(s, tt, D), G.Rek()
        else:
            out = {"plansza": plansza, "mapa": mapa_klatka, "wykres": wykres}[typ](s, tt, D)
        p = s.get("postac")
        if p:
            wklej_plaski(out, p, tt, D)
        if s.get("el"):
            E.rysuj(out, s["el"], tt)
        if s.get("napis"):
            napis_cytatu(out, napis_teraz(s, t))
    elif typ == "cytat":
        kl = _lista_klatek_cytatu(s["nr"])
        plik = kl[min(int((tt + s.get("klip_od", 0.0)) * FPS), len(kl) - 1)]
        if gpu:
            with Image.open(plik) as jpg:
                baza = G.kontekst().klip(jpg.convert("RGB"))
            out = G.Rek()
        else:
            out = rgb(plik)
        if s.get("el"):
            E.rysuj(out, s["el"], tt)
        napis_cytatu(out, napis_teraz(s, t), s.get("napis_pas_od"), s.get("napis_szer", 1700))
    else:
        if gpu:
            out, SC = G.Rek(), gscena(j)
        elif s["typ"] == "biurko_ab":
            p = s["postac"]
            u = ease((tt - p["od"]) / p.get("dl", 0.8)) if tt > p["od"] else 0.0
            if u <= 0:
                out = scena(j, "a").klatka(tt)
            elif u >= 1:
                out = scena(j, "b").klatka(tt)
            else:
                m = scena(j, "m").klatka(tt)[..., :1] / 255 * u
                out = scena(j, "a").klatka(tt) * (1 - m) + scena(j, "b").klatka(tt) * m
            SC = scena(j, "a")
        else:
            out = scena(j).klatka(tt)
            SC = scena(j)
        p = s.get("postac")
        if p:
            k = p.get("k", 1.05)
            st = stan_postaci(p, tt, D)
            wk = wklejka_odbitki(str(p["wklejka"])) if p.get("wklejka") else None
            glowa = wklej(out, SC, tt, k, st, p["skala"], wk)
            if p.get("dymek") and glowa is not None:
                tekst, td = p["dymek"]
                td = td * D if td < 1 and not p.get("sek") else td
                if tt >= td:
                    w_prawo = p.get("dymek_prawo", True)
                    et = dymek_img(tekst, w_prawo)
                    sk = 0.6 + 0.4 * ease((tt - td) / 0.25)
                    x = glowa[0] + (0.15 * glowa[2] if w_prawo else -0.15 * glowa[2] - et.shape[1] * sk)
                    nalep(out, et, x, glowa[1] - et.shape[0] * sk - 6, 1.0, sk)
        if s.get("el"):
            E.rysuj(out, s["el"], tt, lambda k, t_: (*SC.kamera(k, t_), SC.kam["KOTWICA"]))
        if gpu:
            out.faza = "post"
        else:
            if s.get("ziarno", 0):
                out = ziarno_fx(out, i, s["ziarno"])
            if s.get("winieta", True):
                out = out * WINIETA
        if s.get("napis"):
            napis_cytatu(out, napis_teraz(s, t))
    kredyt(out, t)
    if gpu:
        fade = 1.0
        if t < FADE_IN:
            fade = t / FADE_IN
        if t > KONIEC - 1.0:
            fade *= max(0.0, (KONIEC - t) / 1.0)
        if typ == "mapa":
            return G.kontekst().plaska_mapa(baza, out, fade)
        if plaska or typ == "cytat":
            return G.kontekst().plaska(baza, out, fade)
        zi = ziarno_dane(i, s["ziarno"]) if s.get("ziarno", 0) else None
        return SC.klatka(tt, out, zi, s.get("winieta", True), fade)
    if t < FADE_IN:
        out = out * (t / FADE_IN)
    if t > KONIEC - 1.0:
        out = out * max(0.0, (KONIEC - t) / 1.0)
    return np.clip(out, 0, 255).astype(np.uint8)


# ---------- dźwięk ----------

POD_GLOSEM, W_PRZERWIE, POD_CYTATEM = -21.5, -10.0, -26.0   # dB muzyki względem głosu (v10: wyraźnie cicho pod głosem)
POD_GLOSEM = getattr(CFG, "POD_GLOSEM", POD_GLOSEM)       # rozdział może przyciszyć muzykę bardziej (domyślnie jak rozdz. 1)


def wczytaj_audio(p, kanaly=2):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-f", "f32le", "-ac", str(kanaly), "-ar", str(SR), "-"],
                       capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.float32).reshape(-1, kanaly).copy()


def rms_db(x):
    return 10 * np.log10(np.mean(x.astype(np.float64) ** 2) + 1e-12)


def gladz(g, atak=0.25, puszcz=0.6):
    """Wygładzenie krzywej wzmocnienia: szybko w dół (atak), wolniej w górę (puszczenie)."""
    out = np.empty_like(g)
    a_d, a_u = np.exp(-1 / (atak * SR)), np.exp(-1 / (puszcz * SR))
    v = g[0]
    for i0 in range(0, len(g), SR // 100):          # krok 10 ms
        cel = g[i0]
        al = a_d if cel < v else a_u
        v = cel + (v - cel) * al ** (SR // 100)
        out[i0:i0 + SR // 100] = v
    return out


def miks():
    """Głos + cytaty + muzyka z przyciszaniem pod głosem -> audio/miks.wav (-14 LUFS) i raport poziomów."""
    n = int(KONIEC * SR)
    lek = np.zeros(n, np.float32)
    tryb = np.zeros(n, np.int8)          # 0 przerwa, 1 lektorka, 2 cytat
    Lref = [rms_db(x[np.abs(x) > 10 ** (-40 / 20)]) for s, t0, t1, ta, x in OS if x is not None and not jest_klip(s)]
    Lref = float(np.median(Lref)) if Lref else -24.0
    for s, t0, t1, ta, x in OS:
        if x is None:
            continue
        a = int(ta * SR)
        gl = s.get("glosnosc", 1.0)
        if jest_klip(s):     # klipy z archiwów mają różną głośność: do poziomu lektorki (limit +-12 dB)
            akt = x[np.abs(x) > 10 ** (-40 / 20)]
            if len(akt):
                gl *= 10 ** (float(np.clip(Lref + s.get("klip_db", 0.0) - rms_db(akt), -12, 12)) / 20)
        x = x[: n - a] * gl
        lek[a:a + len(x)] += x
        env = np.sqrt(np.maximum(ndimage.uniform_filter1d(x * x, int(SR * 0.05)), 0))
        akt = ndimage.binary_dilation(env > 10 ** (-40 / 20), iterations=int(0.6 * SR))  # v4: dłuższe pauzy, wcześniej w dół
        tryb[a:a + len(x)][akt] = 2 if jest_klip(s) else 1
    Lv = rms_db(lek[tryb == 1])
    pl = sorted((R_ / "audio").glob("muzyka_[0-9]*.wav"))
    kaw = []
    for f in pl:
        m = wczytaj_audio(f)
        kaw.append(m / 10 ** (rms_db(m) / 20))            # każdy fragment do 0 dB RMS
    xf = int(3 * SR)
    muz = kaw[0]
    k = 1
    while len(muz) < n + xf:
        nast = kaw[k % len(kaw)]
        r = np.linspace(0, 1, xf, dtype=np.float32)[:, None]
        muz = np.concatenate([muz[:-xf], muz[-xf:] * (1 - r) + nast[:xf] * r, nast[xf:]])
        k += 1
    muz = muz[:n]
    # v4: wyrównanie głośności samej muzyki (głośne fragmenty utworu nie wychodzą spod głosu)
    moc = ndimage.uniform_filter1d((muz.astype(np.float64) ** 2).mean(1)[::480], 300)    # okno 3 s, krok 10 ms
    kor = np.clip(1 / np.sqrt(moc + 1e-9), 10 ** (-12 / 20), 10 ** (6 / 20)).astype(np.float32)
    muz = muz * np.repeat(kor, 480)[:n, None] if len(kor) * 480 >= n else muz
    # v4: poziom odniesienia = głos danego zdania (ciche zdanie -> ciszej muzyka pod nim), w przerwach średnia
    lok = np.full(n, Lv, np.float32)
    for s, t0, t1, ta, x in OS:
        if x is not None and not jest_klip(s):
            a = int(ta * SR)
            lok[a:a + len(x)] = min(rms_db(x[np.abs(x) > 10 ** (-40 / 20)]), Lv)
    cel = np.where(tryb == 1, POD_GLOSEM + lok, np.where(tryb == 2, POD_CYTATEM + Lv, W_PRZERWIE + Lv)).astype(np.float32)
    g = gladz(10 ** (cel / 20), atak=0.12)
    g *= np.clip(np.arange(n) / (0.5 * SR), 0, 1) * np.clip((n - np.arange(n)) / (2.5 * SR), 0, 1)
    muz = muz * g[:, None]
    mix = lek[:, None] + muz
    # raport: muzyka względem głosu w oknach 10 s (tylko tam, gdzie mówi lektorka)
    print("poziom muzyki pod głosem (dB względem głosu), okna 10 s:")
    wiersz = []
    mowi = (tryb == 1) & (np.sqrt(np.maximum(ndimage.uniform_filter1d(lek * lek, int(SR * 0.05)), 0)) > 10 ** (-40 / 20))
    for w0 in range(0, n, 10 * SR):
        m_ = mowi[w0:w0 + 10 * SR]                     # tylko tam, gdzie lektorka naprawdę mówi
        if m_.sum() > SR:
            wiersz.append(f"{w0 // SR:>4}s:{rms_db(muz[w0:w0 + 10 * SR][m_]) - rms_db(lek[w0:w0 + 10 * SR][m_]):+.1f}")
    print("  " + "  ".join(wiersz))
    p = R_ / "audio" / "miks_surowy.wav"
    with wave.open(str(p), "wb") as f:
        f.setnchannels(2)
        f.setsampwidth(2)
        f.setframerate(SR)
        f.writeframes((np.clip(mix, -1, 1) * 32767).astype(np.int16).tobytes())
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(p), "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True)
    I = float([l for l in r.stderr.splitlines() if l.strip().startswith("I:")][-1].split()[1])
    q = R_ / "audio" / "miks.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(p), "-af", f"volume={-14 - I:.2f}dB,alimiter=limit=0.89:level=false",
                    str(q)], check=True)
    print(f"miks: {I:.1f} LUFS -> -14 (zmiana {-14 - I:+.1f} dB)")
    return q


def kontrola():
    kaf = []
    for i, (s, t0, t1, *_r) in enumerate(OS):
        if len(sys.argv) > 3 and s["nr"] not in sys.argv[3:]:
            continue
        for u in (0.05, 0.5, 0.95):
            t = t0 + u * (t1 - t0)
            try:
                im = Image.fromarray(klatka(int(round(t * FPS))))
            except FileNotFoundError as e:
                print("brak:", s["nr"], e.filename)
                break
            d = ImageDraw.Draw(im)
            d.text((20, H - 70), f"{s['nr']} {t:.1f}s", font=ImageFont.truetype(FONT, 48), fill=(255, 255, 0))
            kaf.append(im.resize((640, 360)))
    for nr0 in range(0, len(kaf), 24):
        cz = kaf[nr0:nr0 + 24]
        ark = Image.new("RGB", (640 * 3, 360 * ((len(cz) + 2) // 3)))
        for j, k in enumerate(cz):
            ark.paste(k, ((j % 3) * 640, (j // 3) * 360))
        ark.save(R_ / "kontrola" / f"klatki_{nr0 // 24 + 1}.jpg", quality=82)
    print("kontrola/klatki_*.jpg")


def plan():
    """v4: zdarzenia (cięcia i wejścia warstw) na osi czasu; ostrzega o przerwie >4 s bez nowej rzeczy
    i o rzeczy, która stoi <2,5 s, zanim zniknie albo przyjdzie cięcie."""
    ev = []
    for s, t0, t1, *_ in OS:
        ev.append((t0, f"{s['nr']} cięcie: {s['typ']}"))
        for e in s.get("el", []):
            ev.append((t0 + e["_na"], f"{s['nr']}   + {e['typ']} {e.get('tekst') or Path(str(e.get('plik', ''))).name}"))
            kon = t0 + e["_do"] if e.get("_do") is not None else t1
            if kon - (t0 + e["_na"]) < 2.5:
                print(f"!! krótko ({kon - t0 - e['_na']:.1f} s): {s['nr']} {e.get('tekst') or e['typ']}")
        p = s.get("postac")
        if p:
            ev.append((t0 + p.get("od", 0.3), f"{s['nr']}   + postać {p['poza']}"))
        m = s.get("mapa")
        if m and m.get("sek"):
            for a, *_r, napis in m.get("piny", []):
                ev.append((t0 + max(a, 0), f"{s['nr']}   + pinezka {napis}"))
        for k, c in enumerate(s.get("czasy", []) if s["typ"] == "plansza" else []):
            ev.append((t0 + c, f"{s['nr']}   + linia planszy {k + 1}"))
        if t1 - t0 < 2.5:
            print(f"!! krótkie ujęcie {s['nr']} {t1 - t0:.1f} s")
    ev.sort()
    for (a, x), (b, _) in zip(ev, ev[1:] + [(KONIEC, "")]):
        print(f"{a:7.2f}  {x}" + (f"   !! {b - a:.1f} s bez nowej rzeczy" if b - a > 4.0 else ""))


TMP = R_ / "tmp_klatki"


def klatka_plik(i):
    """Klatka do pliku (Windows: duże wyniki przez rurę Pool potrafią zawiesić pulę)."""
    fr, pomiar = klatka_z_pomiarem(i)
    (TMP / f"{i}.raw").write_bytes(fr.tobytes())
    return i, pomiar


def kontrola_tempa():
    """Proces v32: render nie startuje, dopóki kontrola tempa (mapy, klipy, osoby) nie przejdzie."""
    kt = SIL.parents[3] / "narzedzia-wideo" / "render" / "kontrola-tempa.py"
    r = subprocess.run([sys.executable, str(kt), str(SIL), ROZ])
    if r.returncode:
        raise SystemExit("KONTROLA TEMPA NIE PRZESZŁA: popraw sceny, render wstrzymany")
    kontrola_warstw()


def kontrola_warstw():
    """Warstwa starsza niż jej obraz źródłowy (np. ilustracja podmieniona po przygotuj.py) = render wstrzymany.
    Dlaczego: 22.11 render testowy Jobsa wziął starą warstwę H14 (długie włosy), choć nowa ilustracja już była."""
    import re
    uzyte = sorted(set(re.findall(r"[\w.\-]+_tlo\.png", json.dumps(SCENY, default=str, ensure_ascii=False))))
    bledy = []
    for nazwa in uzyte:
        tlo, z = R_ / "warstwy" / nazwa, R_ / "warstwy" / nazwa.replace(".png", ".zrodla.json")
        if not tlo.exists():
            continue   # brak pliku zgłosi render
        if not z.exists():
            bledy.append(f"{nazwa}: brak zapisu źródeł (warstwa sprzed kontroli świeżości)")
            continue
        for sciezka, mt in json.loads(z.read_text(encoding="utf-8")):
            q = Path(sciezka)
            if not q.exists():
                bledy.append(f"{tlo.name}: brak źródła {q}")
            elif q.stat().st_mtime > mt + 1 or q.stat().st_mtime > tlo.stat().st_mtime + 1:
                bledy.append(f"{tlo.name}: źródło {q.name} jest nowsze niż warstwa")
    if bledy:
        print(chr(10).join(bledy))
        raise SystemExit("WARSTWY NIEAKTUALNE: uruchom przygotuj.py rozdziału, render wstrzymany")


def main():
    for s, t0, t1, ta, x in OS:
        gl = f"głos {ta:6.2f} ({len(x) / SR:.2f} s)" if x is not None else "  ujęcie"
        print(f"{s['nr']:>4} {s['typ']:<10} obraz {t0:6.2f}-{t1:6.2f}  {gl}")
    print(f"KONIEC {KONIEC:.2f} s = {int(KONIEC // 60)}:{KONIEC % 60:04.1f}", flush=True)
    if "--czasy" in sys.argv:
        return
    if "--plan" in sys.argv:
        plan()
        return
    if "--kontrola" in sys.argv:
        kontrola()
        return
    kontrola_tempa()
    if "--tempo" in sys.argv:
        return
    if "--audio" in sys.argv:
        miks()
        return
    from render_slot import miejsce_renderu
    with miejsce_renderu(R_):
        renderuj_pelny(miks())


def renderuj_pelny(aud):
    print("RENDER TRANSPORT | rgb24 | pełny strumień filmu", flush=True)
    print("GPU:", G.nazwa() if G.GPU_WL and G.dostepne() else "wyłączone/niedostępne, ścieżka CPU", flush=True)
    out = R_ / ("prolog.mp4" if PROLOG else f"rozdz-{ROZ}.mp4")
    n = int(round(KONIEC * FPS))
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-", "-i", str(aud),
           "-map", "0:v", "-map", "1:a", "-c:v", "h264_amf", "-quality", "quality", "-rc", "cqp", "-qp_i", "18", "-qp_p", "20", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "192k", "-ar", str(SR), "-shortest", str(out)]
    pomiar = PomiarKlatek()
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    with Pool(int(__import__("os").environ.get("FILM_PROC", 3 if G.GPU_WL else 6))) as pool:
        TMP.mkdir(exist_ok=True)
        for j, (i_, kl_pomiar) in enumerate(pool.imap(klatka_plik, range(n), chunksize=4)):
            p_ = TMP / f"{i_}.raw"
            ff.stdin.write(p_.read_bytes())
            p_.unlink()
            pomiar.dodaj(i_, kl_pomiar)
            if j % 250 == 0:
                print(f"{j}/{n}", flush=True)
    ff.stdin.close()
    if ff.wait():
        raise SystemExit("ffmpeg: błąd kodowania filmu")
    print(out)
    pomiar.podsumowanie(n)


if __name__ == "__main__":
    main()
