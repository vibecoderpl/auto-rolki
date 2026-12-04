"""Narzędzia warstw 2.5D (wspólne dla rozdziałów). Oparte na warstwy.py (w tym folderze).

- wczytaj(plik, wycinek)    : oryginał z pliku (+ wycinek [x0,y0,x1,y1] w ułamkach)
- kadr169(img, fy, fx)      : przycięcie do 16:9 (środek wycinka w ułamkach), min. 1920 px szerokości
- przod(img)                : maska obiektu (rembg isnet) -> RGBA z miękką krawędzią (PyMatting)
- tlo_bez(img, alfa)        : tło z dziurą wypełnioną najbliższym pikselem (paralaksa jest mała)
- biurko(foto, wariant)     : odbitka zdjęcia na biurku z testu (kadr 1672x941), zwraca (obraz, meta)
- ilustracja(il, plate)     : postacie z ilustracji Codexa: rejestracja plate, maska z różnicy rozmytych obrazów,
                              tło = ilustracja poza dziurą + plate w dziurze (korekta harmoniczna)
"""
import json
import os
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

F = Path(__file__).resolve().parents[2]          # film/
ROOT = F.parent
sys.path.insert(0, os.environ.get("WIDEO_RENDER", str(Path(__file__).resolve().parent)))  # warstwy.py
from warstwy import korekta_harmoniczna, rejestruj, warp  # noqa: E402

os.environ.setdefault("U2NET_HOME", str(Path.home() / ".rembg" / "models" / "isnet-general-use"))



def wczytaj(plik, wycinek=None):
    im = Image.open(plik).convert("RGBA")
    if im.getextrema()[3][0] < 255:          # przezroczystość (np. logo) -> na biel
        b = Image.new("RGBA", im.size, (255, 255, 255, 255))
        b.alpha_composite(im)
        im = b
    im = im.convert("RGB")
    if wycinek:
        w, h = im.size
        im = im.crop((int(wycinek[0] * w), int(wycinek[1] * h), int(wycinek[2] * w), int(wycinek[3] * h)))
    return im


def kadr169(im, fy=0.5, fx=0.5, min_w=2112):
    w, h = im.size
    if w / h > 16 / 9:
        nw, nh = int(h * 16 / 9), h
    else:
        nw, nh = w, int(w * 9 / 16)
    x0 = int(np.clip(fx * w - nw / 2, 0, w - nw))
    y0 = int(np.clip(fy * h - nh / 2, 0, h - nh))
    im = im.crop((x0, y0, x0 + nw, y0 + nh))
    if nw < min_w:
        im = im.resize((min_w, int(min_w * 9 / 16)), Image.LANCZOS)
    return im


def maska_rembg(im):
    from rembg import new_session, remove
    m = remove(im, session=new_session("isnet-general-use"), only_mask=True)
    return np.asarray(m, np.float64) / 255


def czysc(m, min_frac=0.002, ile=3):
    m = ndimage.binary_closing(m, iterations=3)
    m = ndimage.binary_fill_holes(m)
    m = ndimage.binary_opening(m, iterations=2)
    lab, n = ndimage.label(m)
    if not n:
        return m
    rozm = ndimage.sum(np.ones_like(lab), lab, range(1, n + 1))
    keep = [i + 1 for i in np.argsort(-rozm)[:ile] if rozm[i] >= min_frac * m.size]
    return np.isin(lab, keep)


def matuj(org, obj, pas=6):
    from pymatting import estimate_alpha_cf, estimate_foreground_ml
    H, W = obj.shape
    ys, xs = np.nonzero(obj)
    y0, y1 = max(ys.min() - 30, 0), min(ys.max() + 31, H)
    x0, x1 = max(xs.min() - 30, 0), min(xs.max() + 31, W)
    m = obj[y0:y1, x0:x1]
    tri = np.full(m.shape, 0.5)
    tri[ndimage.binary_erosion(m, iterations=pas)] = 1.0
    tri[~ndimage.binary_dilation(m, iterations=pas)] = 0.0
    img = org[y0:y1, x0:x1] / 255
    alfa = np.clip(estimate_alpha_cf(img, tri), 0, 1)
    fg = estimate_foreground_ml(img, alfa)
    rgba = np.zeros((H, W, 4), np.uint8)
    rgba[y0:y1, x0:x1, :3] = np.clip(fg * 255, 0, 255)
    rgba[y0:y1, x0:x1, 3] = np.clip(alfa * 255, 0, 255)
    return rgba


def przod(im, prog=0.5, min_frac=0.002, ile=2, maska=None):
    org = np.asarray(im, np.float64)
    m = maska if maska is not None else maska_rembg(im)
    obj = czysc(m > prog, min_frac, ile)
    return matuj(org, obj), obj


def wypelnij_brzeg(img, dziura):
    _, (iy, ix) = ndimage.distance_transform_edt(dziura, return_indices=True)
    f = img[iy, ix]
    rozm = np.dstack([ndimage.gaussian_filter(f[..., c], 3) for c in range(3)])
    m = ndimage.gaussian_filter(dziura.astype(float), 2)[..., None]
    return img * (1 - m) + rozm * m


def tlo_bez(im, obj, zapas=14):
    org = np.asarray(im, np.float64)
    return wypelnij_brzeg(org, ndimage.binary_dilation(obj, iterations=zapas))


# ---------- biurko z odbitką (kadr z testu, zatwierdzony) ----------

def biurko(foto, bv=0.045, katalog=None):
    from skimage.transform import ProjectiveTransform, warp as sk_warp
    TEST = Path(katalog) if katalog is not None else ROOT / "test-styl-1"
    desk = np.asarray(Image.open(TEST / "kadry" / "s1_biurko.png").convert("RGB"), np.float64)
    H, W = desk.shape[:2]
    meta = json.loads((TEST / "warstwy" / "s1_meta.json").read_text())
    rogi = np.array(meta["rogi"], np.float64)
    foto = np.asarray(foto, np.float64)
    fh, fw = foto.shape[:2]
    pw, ph = np.linalg.norm(rogi[1] - rogi[0]), np.linalg.norm(rogi[3] - rogi[0])
    # zdjęcie w całości w odbitce (biała ramka), proporcje zachowane
    sk = min(pw * (1 - 2 * 0.03) / fw, ph * (1 - 2 * bv) / fh)
    bu, bvv = (1 - fw * sk / pw) / 2, (1 - fh * sk / ph) / 2

    def pkt(u, v):
        tl, tr, br, bl = rogi
        return (1 - v) * ((1 - u) * tl + u * tr) + v * ((1 - u) * bl + u * br)

    dst = np.array([pkt(bu, bvv), pkt(1 - bu, bvv), pkt(1 - bu, 1 - bvv), pkt(bu, 1 - bvv)])
    srcp = np.array([[0, 0], [fw - 1, 0], [fw - 1, fh - 1], [0, fh - 1]], np.float64)
    tf = ProjectiveTransform()
    tf.estimate(dst, srcp)
    w = np.dstack([sk_warp(foto[..., c] / 255, tf, output_shape=(H, W), order=1, cval=0) for c in range(3)]) * 255
    ins = sk_warp(np.ones((fh, fw)), tf, output_shape=(H, W), order=1, cval=0)[..., None]
    out = desk * (1 - ins) + w * 0.97 * ins
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)), dict(rogi=rogi.tolist(), dst=dst.tolist(), W=W, H=H)


# ---------- ilustracja + plate z Codexa ----------

def ilustracja(il_p, plate_p, sigma=8, prog=10, zapas=12):
    il = np.asarray(Image.open(il_p).convert("RGB"), np.float64)
    raw = np.asarray(Image.open(plate_p).convert("RGB").resize((il.shape[1], il.shape[0]), Image.LANCZOS), np.float64)
    H, W = il.shape[:2]
    ok = np.ones((H, W), bool)
    (s, tx, ty), ncc = rejestruj(raw, ok, il, ok, (1.0, 0.0, 0.0))
    plate = warp(raw, s, tx, ty, (H, W))
    a = ndimage.gaussian_filter(il.mean(-1), sigma)
    b = ndimage.gaussian_filter(plate.mean(-1), sigma)
    roznica = np.abs(a - b)
    obj = czysc(roznica > prog, 0.004, 4)
    # doprecyzowanie: rembg na ilustracji tylko w obrębie (poszerzonej) różnicy
    try:
        rem = maska_rembg(Image.fromarray(il.astype(np.uint8))) > 0.5
        blisko = ndimage.binary_dilation(obj, iterations=25)
        obj2 = czysc((rem & blisko) | ndimage.binary_erosion(obj, iterations=10), 0.004, 4)
        if obj2.sum() > 0.4 * obj.sum():
            obj = obj2
    except Exception as e:  # noqa: BLE001
        print("rembg:", e)
    dziura = ndimage.binary_dilation(obj, iterations=zapas)
    plate_k = korekta_harmoniczna(il, plate, dziura)
    mies = np.maximum(ndimage.gaussian_filter(dziura.astype(float), 6), dziura)[..., None]
    tlo = il * (1 - mies) + plate_k * mies
    rgba = matuj(il, obj)
    print(f"[il] {Path(il_p).name}: s={s:.4f} tx={tx:.1f} ty={ty:.1f} NCC={ncc:.3f} obiekt={obj.mean():.3f}")
    return Image.fromarray(np.clip(tlo, 0, 255).astype(np.uint8)), rgba


def maska_nieba(im, jas=150, tex_max=9.0):
    """Niebo = jasny, gładki obszar połączony z górną krawędzią kadru. Zwraca bool."""
    img = np.asarray(im, np.float64)
    L = img.mean(-1)
    m = ndimage.gaussian_filter(L, 4)
    tex = np.sqrt(np.maximum(ndimage.gaussian_filter(L * L, 4) - m * m, 0))
    kand = (m > jas) & (tex < tex_max) & (img[..., 2] >= img[..., 0] - 15)
    lab, n = ndimage.label(kand)
    gora = set(np.unique(lab[0])) - {0}
    niebo = np.isin(lab, list(gora))
    niebo = ndimage.binary_opening(ndimage.binary_closing(niebo, iterations=4), iterations=2)
    return ndimage.binary_fill_holes(niebo | ~ndimage.binary_fill_holes(~niebo))


def warstwa_bez_nieba(im):
    """-> (tło-niebo rozciągnięte w dół, RGBA wszystkiego poza niebem z miękką krawędzią)."""
    img = np.asarray(im, np.float64)
    niebo = maska_nieba(im)
    a = ndimage.gaussian_filter((~niebo).astype(float), 1.5)
    rgba = np.dstack([img, a * 255]).clip(0, 255).astype(np.uint8)
    tlo = wypelnij_brzeg(img, ndimage.binary_dilation(~niebo, iterations=6))
    return tlo, rgba, niebo.mean()
