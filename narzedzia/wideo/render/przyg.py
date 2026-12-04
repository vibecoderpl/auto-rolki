"""Przygotowanie warstw 2.5D dla filmu (zdjęcia z 02-research/materialy.json, ilustracje z wspolne/ilustracje).
Użycie w rozdz-*/przygotuj.py:  import przyg as P ;  P.init(R_)  ;  P.foto_plaskie(...), P.foto_z_przodem(...), P.portret(...), P.ilustracja(...)
Wszystko zapisuje warstwy/<nr>_tlo.png (+ <nr>_przod.png) i kontrola/<nr>.jpg.
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

SIL = Path(__file__).resolve().parent
F = SIL.parents[1]                      # film/
sys.path.insert(0, str(SIL))
import w25d  # noqa: E402

MAT = {p["id"]: p for p in json.loads((F / "02-research" / "materialy.json").read_text(encoding="utf-8"))["pozycje"]}
IL = F / "06-produkcja" / "wspolne" / "ilustracje"
W_, KON = None, None
MIN_W = 2112
_ZRODLA = []   # pliki źródłowe bieżącej warstwy (zapis do <nr>_tlo.zrodla.json, kontrola świeżości przed renderem)


def _zrodlo(p):
    p = Path(p)
    _ZRODLA.append([str(p), p.stat().st_mtime])
    return p


def init(rozdz_dir):
    global W_, KON
    R = Path(rozdz_dir)
    W_, KON = R / "warstwy", R / "kontrola"
    for d in (W_, KON):
        d.mkdir(exist_ok=True)


def wczytaj(mid):
    p = _zrodlo(F / MAT[mid]["plik"])
    im = Image.open(p)
    if im.mode in ("RGBA", "LA", "P"):
        im = im.convert("RGBA")
        b = Image.new("RGBA", im.size, (255, 255, 255, 255))
        b.alpha_composite(im)
        im = b
    return im.convert("RGB")


def _kontrola(nr, tlo, przod=None):
    pod = np.asarray(tlo.convert("RGB"), np.float32)
    if przod is not None:
        a = przod[..., 3:4] / 255.0
        pod = np.concatenate([pod, przod[..., :3] * a + np.array([255, 0, 255]) * (1 - a)], 1)
    k = Image.fromarray(pod.astype(np.uint8))
    k.thumbnail((1600, 600))
    k.save(KON / f"{nr}.jpg", quality=85)


def zapisz(nr, tlo, przod=None):
    tlo.save(W_ / f"{nr}_tlo.png")
    (W_ / f"{nr}_tlo.zrodla.json").write_text(json.dumps(_ZRODLA, ensure_ascii=False), encoding="utf-8")
    _ZRODLA.clear()
    if przod is not None:
        Image.fromarray(przod, "RGBA").save(W_ / f"{nr}_przod.png")
    _kontrola(nr, tlo, przod)
    print(nr, tlo.size, "przód" if przod is not None else "", flush=True)


def foto_plaskie(nr, mid, fy=0.5, fx=0.5):
    zapisz(nr, w25d.kadr169(wczytaj(mid), fy, fx, MIN_W))


def foto_z_przodem(nr, mid, fy=0.5, fx=0.5, ile=1, prog=0.5):
    im = w25d.kadr169(wczytaj(mid), fy, fx, MIN_W)
    rgba, obj = w25d.przod(im, prog=prog, ile=ile)
    zapisz(nr, Image.fromarray(w25d.tlo_bez(im, obj).astype(np.uint8)), rgba)


def portret(nr, mid, wys=1.0, fx=0.5, przesun_y=0, cien=True):
    """Zdjęcie o proporcjach innych niż 16:9: ostre zdjęcie (warstwa przodu, wysokość = wys * kadr) na rozmytym, przyciemnionym tle."""
    im = wczytaj(mid)
    Wb, Hb = MIN_W, int(MIN_W * 9 / 16)
    sk = max(Wb / im.width, Hb / im.height)
    bg = im.resize((int(im.width * sk) + 1, int(im.height * sk) + 1), Image.LANCZOS)
    x0, y0 = (bg.width - Wb) // 2, (bg.height - Hb) // 2
    bg = bg.crop((x0, y0, x0 + Wb, y0 + Hb)).filter(ImageFilter.GaussianBlur(38))
    bg = Image.fromarray((np.asarray(bg, np.float32) * 0.55).astype(np.uint8))
    fh = int(Hb * wys)
    fw = int(im.width * fh / im.height)
    if fw > Wb * 0.96:
        fw = int(Wb * 0.96)
        fh = int(im.height * fw / im.width)
    fo = im.resize((fw, fh), Image.LANCZOS)
    a = np.zeros((Hb, Wb, 4), np.uint8)
    ox, oy = int((Wb - fw) * fx), (Hb - fh) // 2 + przesun_y
    ya, yb, xa, xb = max(oy, 0), min(oy + fh, Hb), max(ox, 0), min(ox + fw, Wb)
    a[ya:yb, xa:xb, :3] = np.asarray(fo)[ya - oy:yb - oy, xa - ox:xb - ox]
    a[ya:yb, xa:xb, 3] = 255
    zapisz(nr, bg, a)


def ilustracja(nr, nazwa, kadr=None):
    """Ilustracja Codexa (1672x941) jako tło; powiększona do 2112 px. Bez warstwy przodu (kamera: ruch całości)."""
    im = Image.open(_zrodlo(IL / f"{nazwa}.png")).convert("RGB")
    im = im.resize((MIN_W, int(im.height * MIN_W / im.width)), Image.LANCZOS)
    zapisz(nr, im)
