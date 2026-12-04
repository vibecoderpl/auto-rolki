"""Warstwy Codexa dopasowane do prawdziwego zdjęcia -> warstwy/alpha/{tlo,auto1,auto2}.png.

- tlo.png (Codex: zdjęcie bez osoby i aut) i auta.png (Codex: same auta na magencie) nie są piksel w piksel
  z oryginałem, więc każdą warstwę rejestruję osobno (skala + przesunięcie, maksimum NCC na górnoprzepustowej
  szarości, tylko na pikselach widocznych w obu obrazach),
- tło = oryginał wszędzie poza dziurami (osoba poszerzona o zapas na paralaksę, auta z cieniem pod nimi);
  w dziurach plate Codexa z lokalną korektą koloru (wygładzona różnica oryginał - plate z pierścienia wokół),
- auta = oryginalne piksele tam, gdzie auto widać, Codex tylko w części schowanej za osobą.
"""
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage, optimize, sparse
from scipy.sparse.linalg import splu

DIR = Path(__file__).parent
W_ = DIR / "warstwy"
OUT = W_ / "alpha"
KONTROLA = DIR / "kontrola"

ZAPAS_OSOBA = 14   # px: dziura po osobie = sylwetka + obwódka jej kolorów w oryginale (dalej jest prawdziwe tło)
PIORO = 8


def szary_hp(rgb: np.ndarray) -> np.ndarray:
    g = rgb[..., :3].astype(np.float64) @ [0.299, 0.587, 0.114]
    return g - ndimage.gaussian_filter(g, 6)


def warp(arr: np.ndarray, s: float, tx: float, ty: float, shape, order=1) -> np.ndarray:
    """Obraz Codexa -> współrzędne oryginału: x_org = s*x + tx."""
    m = np.array([1 / s, 1 / s])
    off = np.array([-ty / s, -tx / s])
    if arr.ndim == 2:
        return ndimage.affine_transform(arr, m, off, output_shape=shape, order=order, mode="nearest")
    return np.dstack([ndimage.affine_transform(arr[..., c], m, off, output_shape=shape, order=order, mode="nearest")
                      for c in range(arr.shape[2])])


def rejestruj(src, src_ok, dst, dst_ok, p0, krok=4):
    """Szuka (s, tx, ty) maksymalizujących NCC na wspólnie ważnych pikselach (w skali 1/krok)."""
    def zmniejsz(a, f):
        return ndimage.zoom(a, 1 / f, order=1)
    a_src, ok_src = zmniejsz(szary_hp(src), krok), zmniejsz(src_ok.astype(float), krok) > 0.99
    a_dst, ok_dst = zmniejsz(szary_hp(dst), krok), zmniejsz(dst_ok.astype(float), krok) > 0.99
    shp = a_dst.shape

    def koszt(p):
        s, tx, ty = p
        w = warp(a_src, s, tx / krok, ty / krok, shp)
        ok = (warp(ok_src.astype(float), s, tx / krok, ty / krok, shp, order=0) > 0.5) & ok_dst
        if ok.sum() < 500:
            return 1.0
        x, y = w[ok], a_dst[ok]
        x, y = x - x.mean(), y - y.mean()
        return -float((x * y).sum() / np.sqrt((x * x).sum() * (y * y).sum() + 1e-9))

    # zgrubnie: siatka przesunięć, potem Nelder-Mead
    best = (koszt(p0), p0)
    s0, tx0, ty0 = p0
    for ds in (-0.02, -0.01, 0, 0.01, 0.02):
        for dx in range(-48, 49, 16):
            for dy in range(-48, 49, 16):
                p = (s0 * (1 + ds), tx0 + dx, ty0 + dy)
                k = koszt(p)
                if k < best[0]:
                    best = (k, p)
    r = optimize.minimize(koszt, best[1], method="Nelder-Mead",
                          options={"xatol": 0.2, "fatol": 1e-5, "initial_simplex":
                                   [best[1], (best[1][0] * 1.004, best[1][1], best[1][2]),
                                    (best[1][0], best[1][1] + 6, best[1][2]), (best[1][0], best[1][1], best[1][2] + 6)]})
    return tuple(r.x), -r.fun


def klucz_magenta(img: np.ndarray):
    a = img[..., :3].astype(np.float32)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    m = np.minimum(r, b) - g
    alfa = 1 - np.clip((m - 55) / (135 - 55), 0, 1)
    alfa = ndimage.minimum_filter(alfa, 3)
    alfa = ndimage.gaussian_filter(alfa, 0.7)
    spill = np.clip(np.minimum(r, b) - g, 0, None)
    a[..., 0] -= spill
    a[..., 2] -= spill
    _, (iy, ix) = ndimage.distance_transform_edt(alfa < 0.5, return_indices=True)
    return np.clip(a[iy, ix], 0, 255), alfa


def korekta_lokalna(org, plate, ok, sigma=30, limit=30):
    """Plate + wygładzona różnica (oryginał - plate) z pikseli `ok`, w głąb dziury przeniesiona z najbliższego
    pewnego miejsca i jeszcze raz wygładzona (bez dzielenia przez ~0 w środku dużych dziur)."""
    w = ndimage.gaussian_filter(ok.astype(np.float64), sigma)
    pewne = w > 0.25
    _, (iy, ix) = ndimage.distance_transform_edt(~pewne, return_indices=True)
    out = plate.astype(np.float64).copy()
    for c in range(3):
        d = ndimage.gaussian_filter((org[..., c] - plate[..., c]) * ok, sigma) / np.maximum(w, 1e-6)
        d = ndimage.gaussian_filter(d[iy, ix], sigma)
        out[..., c] += np.clip(d, -limit, limit)
    return np.clip(out, 0, 255)


def dobierz_rozmycie(org, rgb, ok):
    """Sigma Gaussa, przy której ostre auto Codexa najbardziej przypomina rozmyte (głębia ostrości) auto ze zdjęcia."""
    g_o = org @ [0.299, 0.587, 0.114]
    best = (-2, 0)
    for sig in (0, 1, 1.5, 2, 2.5, 3, 4, 5, 6, 8):
        g = ndimage.gaussian_filter(rgb @ [0.299, 0.587, 0.114], sig) if sig else rgb @ [0.299, 0.587, 0.114]
        x, y = g[ok] - g[ok].mean(), g_o[ok] - g_o[ok].mean()
        ncc = float((x * y).sum() / np.sqrt((x * x).sum() * (y * y).sum() + 1e-9))
        if ncc > best[0]:
            best = (ncc, sig)
    return best[1], best[0]


# Długa ciągła linia na jezdni (od lewego dołu do prawej), punkty orientacyjne w pikselach zdjęcia.
LINIA_X = np.array([0, 570, 1185, 1601])
LINIA_Y = np.array([1713, 1608, 1540, 1450])


def wyrownaj_linie(org, plate, dziura):
    """Codex rysuje linię pod autem/osobą o 5-13 px obok oryginału, co daje schodek na brzegu łaty.
    Przesuwam kolumny plate w pasie wokół linii tak, żeby na obu brzegach dziury trafiała w oryginał
    (przesunięcie liniowo między brzegami, kształt linii z Codexa zostaje)."""
    def grzbiet(img):
        g = ndimage.gaussian_filter(img @ [0.299, 0.587, 0.114], (2, 1))
        g = g - ndimage.uniform_filter1d(g, 61, axis=0)
        ys, sila = np.zeros(img.shape[1]), np.zeros(img.shape[1])
        for x in range(img.shape[1]):
            yg = int(np.interp(x, LINIA_X, LINIA_Y))
            win = g[yg - 45:yg + 46, x]
            k = int(np.argmax(win))
            ys[x], sila[x] = yg - 45 + k, win[k]
        return ys, sila

    W = org.shape[1]
    xs = np.arange(W)
    yo, so = grzbiet(org)
    yc, _ = grzbiet(plate)
    yc = ndimage.median_filter(yc, 31)
    ok = ~ndimage.binary_dilation(dziura, iterations=6)[np.clip(yo.astype(int), 0, org.shape[0] - 1), xs] & (so > 8)
    off = np.where(ok, yo - yc, np.nan)
    # przesunięcie: zmierzone poza dziurą (mediana kroczącą), w dziurze liniowo między brzegami
    znane = np.nonzero(ok)[0]
    off_g = ndimage.median_filter(np.interp(xs, znane, off[znane]), 41)
    off_d = np.interp(xs, znane, off_g[znane])
    yy = np.arange(org.shape[0])[:, None]
    w = np.clip(1 - (np.abs(yy - yc[None]) - 40) / 50, 0, 1)
    src_y = yy - off_d[None] * w
    out = np.dstack([ndimage.map_coordinates(plate[..., c], [src_y, np.broadcast_to(xs, src_y.shape)], order=1,
                                             mode="nearest") for c in range(3)])
    print(f"[linia] przesunięcie w dziurze: {off_d[~ok].min():.1f}..{off_d[~ok].max():.1f} px")
    return out


def korekta_harmoniczna(org, plate, dziura, krok=4):
    """Łata bez szwu (jak healing brush): w dziurze plate + pole korekty, które na brzegu dziury równa się
    (oryginał - plate), a w środku jest harmoniczne (rozwiązanie Laplace'a). Liczone w 1/krok rozdzielczości."""
    H, W = dziura.shape
    h, w = -(-H // krok), -(-W // krok)
    pad = ((0, h * krok - H), (0, w * krok - W))
    d_low = np.pad(dziura, pad, mode="edge").reshape(h, krok, w, krok).any(axis=(1, 3))
    znane = ~d_low
    diff = np.dstack([np.pad(org[..., c] - plate[..., c], pad, mode="edge") for c in range(3)])
    ok = np.pad(~dziura, pad, mode="edge").astype(float)
    sum_d = (diff * ok[..., None]).reshape(h, krok, w, krok, 3).sum(axis=(1, 3))
    sum_w = ok.reshape(h, krok, w, krok).sum(axis=(1, 3))
    d_low_v = sum_d / np.maximum(sum_w, 1)[..., None]
    # wygładzenie wartości brzegowych (szum ziarna i JPEG nie może wejść do łaty)
    wz = ndimage.gaussian_filter(znane.astype(float), 2)
    for c in range(3):
        d_low_v[..., c] = ndimage.gaussian_filter(d_low_v[..., c] * znane, 2) / np.maximum(wz, 1e-6) * znane
    idx = -np.ones((h, w), int)
    nieznane = np.argwhere(d_low)
    idx[d_low] = np.arange(len(nieznane))
    n = len(nieznane)
    rows, cols, vals = [], [], []
    b = np.zeros((n, 3))
    for k, (y, x) in enumerate(nieznane):
        rows.append(k); cols.append(k); vals.append(4.0)
        for yy, xx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
            yy, xx = min(max(yy, 0), h - 1), min(max(xx, 0), w - 1)
            if d_low[yy, xx]:
                rows.append(k); cols.append(idx[yy, xx]); vals.append(-1.0)
            else:
                b[k] += d_low_v[yy, xx]
    lu = splu(sparse.csc_matrix((vals, (rows, cols)), shape=(n, n)))
    pole = d_low_v.copy()
    for c in range(3):
        pole[..., c][d_low] = lu.solve(b[:, c])
    pole = np.dstack([ndimage.zoom(pole[..., c], krok, order=1)[:H, :W] for c in range(3)])
    return np.clip(plate + pole, 0, 255)


def podglad(org, warstwa, alfa, nazwa):
    """50/50 nakładka i różnica - jedyna prawdziwa kontrola dopasowania."""
    mix = (0.5 * org + 0.5 * warstwa)
    mix = np.where(alfa[..., None] > 0.5, mix, org * 0.4)
    diff = np.abs(org - warstwa).mean(-1) * (alfa > 0.5)
    Image.fromarray(mix.astype(np.uint8)).resize((800, 1200)).save(KONTROLA / f"rej_{nazwa}_mix.jpg", quality=85)
    Image.fromarray(np.clip(diff * 3, 0, 255).astype(np.uint8)).resize((800, 1200)).save(
        KONTROLA / f"rej_{nazwa}_diff.jpg", quality=85)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    org = np.asarray(Image.open(DIR / "zrodlo" / "foto_org.jpg").convert("RGB"), np.float64)
    H, W = org.shape[:2]
    osoba = np.asarray(Image.open(OUT / "osoba.png"))[..., 3] / 255.0
    osoba_m = osoba > 0.05

    # --- auta: klucz + rozbicie na dwa obiekty --------------------------------------------------------
    auta_raw = np.asarray(Image.open(W_ / "auta.png").convert("RGB"), np.float64)
    auta_rgb, auta_a = klucz_magenta(auta_raw)
    lab, n = ndimage.label(auta_a > 0.5)
    obj = sorted(((int((lab == i).sum()), i) for i in range(1, n + 1)), reverse=True)[:2]
    obj = sorted(obj, key=lambda o: ndimage.center_of_mass(lab == o[1])[1])  # od lewej: auto1 = czerwone
    print(f"[auta] {n} składowych, biorę {[o[0] for o in obj]}")

    # --- plate: rejestracja na tle bez osoby i bez aut ----------------------------------------------
    tlo_raw = np.asarray(Image.open(W_ / "tlo.png").convert("RGB"), np.float64)
    s0 = W / tlo_raw.shape[1]
    s_aut = W / auta_raw.shape[1]
    auta_wszystkie = warp((auta_a > 0.3).astype(float), s_aut, 0, 0, (H, W), order=0) > 0.5
    ok_dst = ~ndimage.binary_dilation(osoba_m | auta_wszystkie, iterations=40)
    (s, tx, ty), ncc = rejestruj(tlo_raw, np.ones(tlo_raw.shape[:2], bool), org, ok_dst, (s0, 0.0, 0.0))
    print(f"[tlo] s={s:.4f} (nominalnie {s0:.4f}) tx={tx:.1f} ty={ty:.1f} NCC={ncc:.3f}")
    plate = warp(tlo_raw, s, tx, ty, (H, W))
    podglad(org, plate, np.ones((H, W)), "tlo")

    # --- auta: każde rejestrowane osobno na swojej widocznej części ----------------------------------
    nie_osoba = ~ndimage.binary_dilation(osoba_m, iterations=6)
    auta_dziura = np.zeros((H, W), bool)
    for k, (_, i) in enumerate(obj, 1):
        a_i = np.where(lab == i, auta_a, 0)
        (sa, txa, tya), ncc_a = rejestruj(auta_rgb, ndimage.binary_erosion(a_i > 0.9, iterations=4),
                                          org, nie_osoba, (s, tx, ty), krok=2)
        print(f"[auto{k}] s={sa:.4f} tx={txa:.1f} ty={tya:.1f} NCC={ncc_a:.3f}")
        rgb_w = warp(auta_rgb, sa, txa, tya, (H, W))
        a_w = np.clip(warp(a_i, sa, txa, tya, (H, W)), 0, 1)
        podglad(org, rgb_w, a_w, f"auto{k}")
        widac_m = (a_w > 0.95) & nie_osoba
        sig, ncc_s = dobierz_rozmycie(org, rgb_w, ndimage.binary_erosion(widac_m, iterations=6))
        if ncc_s < 0.8 and k > 1:
            sig = sig_pierwsze + 1  # za mało widać, pomiar niepewny: dalsze auto = trochę bardziej rozmyte
        sig_pierwsze = sig if k == 1 else sig_pierwsze
        print(f"[auto{k}] rozmycie jak w zdjęciu: sigma={sig} (NCC {ncc_s:.3f})")
        # sylwetka Codexa jest ciaśniejsza niż rozmyte auto na zdjęciu (koła i dół wychodziły półprzezroczyste):
        # poszerzam ją o 8 px; w widocznej części kolory i tak są z oryginału
        a_w = np.maximum(a_w, ndimage.binary_dilation(a_w > 0.5, iterations=8).astype(float))
        rgb_w = np.where(a_w[..., None] > 0, rgb_w, org)
        if sig:  # rozmycie premultiplied, żeby krawędź nie łapała koloru spoza auta
            pre = ndimage.gaussian_filter(rgb_w * a_w[..., None], (sig, sig, 0))
            a_w = ndimage.gaussian_filter(a_w, sig)
            rgb_w = pre / np.maximum(a_w, 1e-3)[..., None]
        # kolor: oryginał tam, gdzie auto widać (poza osobą), Codex za osobą, miękkie przejście
        widac = ndimage.gaussian_filter(nie_osoba.astype(float), 3)
        rgb_k = korekta_lokalna(org, rgb_w, widac_m, sigma=20)
        rgb = org * widac[..., None] + rgb_k * (1 - widac[..., None])
        ys, xs = np.nonzero(a_w > 0.02)
        y0, y1, x0, x1 = ys.min() - 4, ys.max() + 5, xs.min() - 4, xs.max() + 5
        spr = np.dstack([rgb[y0:y1, x0:x1], a_w[y0:y1, x0:x1] * 255]).astype(np.uint8)
        Image.fromarray(spr, "RGBA").save(OUT / f"auto{k}.png")
        (OUT / f"auto{k}.txt").write_text(f"{x0} {y0}\n")  # pozycja sprite'a w zdjęciu
        # dziura w tle: auto z rozmytą obwódką + pas cienia pod kołami (bez tego na asfalcie zostaje cień-duch)
        d = ndimage.binary_dilation(a_w > 0.05, iterations=22)
        m = a_w > 0.3
        pod = m.copy()
        for dy in range(1, 111):  # 110 px w dół od każdego piksela auta (cień pod autem sięga daleko)
            pod[dy:] |= m[:-dy]
        auta_dziura |= d | pod

    # --- tło: oryginał + łata z plate w dziurach ---------------------------------------------------------
    osoba_dziura = ndimage.binary_dilation(osoba_m, iterations=ZAPAS_OSOBA)
    dziura = osoba_dziura | auta_dziura
    plate = wyrownaj_linie(org, plate, dziura)
    plate_k = korekta_harmoniczna(org, plate, dziura)
    mieszaj = ndimage.gaussian_filter(dziura.astype(float), PIORO)
    mieszaj = np.maximum(mieszaj, dziura)  # w środku dziury zawsze 100% plate
    tlo = org * (1 - mieszaj[..., None]) + plate_k * mieszaj[..., None]
    Image.fromarray(tlo.astype(np.uint8)).save(OUT / "tlo.png")
    Image.fromarray((mieszaj * 255).astype(np.uint8)).save(OUT / "tlo_dziura.png")
    Image.fromarray(tlo.astype(np.uint8)).resize((800, 1200)).save(KONTROLA / "tlo_gotowe.jpg", quality=88)
    print("[tlo] OK")


if __name__ == "__main__":
    main()
